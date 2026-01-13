

import pandas as pd
import geopandas as gpd

from pathlib import Path
from typing import Union, Dict, Optional, Tuple, Any
from shapely import wkt, geometry

from .BaseJoin import BaseJoin
from ..bio import parse_hgvs_protein
from ..transcripts import get_transcript_mappings
from ..utils.parquet_utils import load_parquet_in_batches_with_filter


class RangeJoin(BaseJoin):
    """Join that matches rows based on a range of values in specified columns.
    
    This class supports three data formats for spatial genomic data:
    
    **RAW Format**: HGVS expressions found in input files and databases
        - Examples: "NP_123456.1:p.Arg123Gln", "NP_789012.1:p.His456_Leu789del"
        - Source: VCF files, annotation databases
        - Use: Input parsing, database queries
    
    **LIVE Format**: Shapely geometries for spatial operations
        - Examples: Point(42, 123), LineString([(42, 123), (42, 456)])
        - Source: Converted from RAW format
        - Use: Spatial joins, geometric operations
    
    **STORE Format**: 2-tuple format for efficient storage in parquet files
        - Examples: ((42, 123), (42, 123)), ((42, 123), (42, 456))
        - Source: Converted from LIVE format
        - Use: Parquet storage, data exchange
        
    Format Conversions:
        - RAW → LIVE: raw_to_live()
        - LIVE → STORE: live_to_store() 
        - STORE → LIVE: store_to_live()
        
    """
    
    # Class-level cache for transcript mappings to avoid repeated DB queries
    _transcript_cache: Dict[str, int] = {}

    @staticmethod
    def join(left: pd.DataFrame, left_column: str, right: Path, right_column: str) -> pd.DataFrame:
        """Perform the join operation between two datasets based on a range.

        Args:
            left: The left dataset.
            right: Path to the right dataset (parquet file).
            left_column: The column from the left dataset to join on.
            right_column: The column from the right dataset to join on.

        Returns:
            The result of the join operation.
        """
        left_df = left.copy()

        # Save original data on join column
        original_right_key_column_data = left_df[left_column].copy()
        
        # Preprocess the left key column to LIVE format first
        left_df[left_column] = RangeJoin.preprocess_column(left_df[left_column])
        
        # Get unique LIVE format geometries from the left dataframe for filtering
        unique_live_geometries = left_df[left_column].unique().tolist()

        # Load filtered data from the parquet file (filtered by transcript IDs)
        right_df = RangeJoin.load_parquet(right, right_column, filter_keys=unique_live_geometries)

        # Preprocess the right key column to LIVE format
        right_df[right_column] = RangeJoin.preprocess_column(right_df[right_column])

        # convert to GeoDataFrame
        left_gdf = gpd.GeoDataFrame(left_df, geometry=left_column)
        right_gdf = gpd.GeoDataFrame(right_df, geometry=right_column)

        # Perform spatial join
        merged_gdf = gpd.sjoin(
            left_gdf,
            right_gdf,
            op='intersects',
            lsuffix='primary',
            rsuffix='secondary'
        )
        
        # Drop the index column from the right GeoDataFrame
        merged_gdf.drop(
            columns=['index_right'],
            inplace=True,
            errors='ignore'
        )

        # restore original join column data
        joined_df = pd.DataFrame(merged_gdf)
        joined_df[left_column] = original_right_key_column_data

        return joined_df


    @staticmethod
    def load_parquet(parquet_path: Path, filter_column: str, filter_keys: list = None) -> pd.DataFrame:
        """Load filtered data from a parquet file, filtering by transcript IDs only.

        This method overrides BaseJoin.load_parquet to support efficient filtering on STORE format
        data by extracting transcript IDs from LIVE format geometries and filtering the parquet
        file to only include rows with matching transcript IDs.

        Args:
            parquet_path: Path to the parquet file.
            filter_column: The column name to filter on (expected to contain STORE format).
            filter_keys: List of LIVE format geometries to extract transcript IDs from.

        Returns:
            A filtered pandas DataFrame containing only rows with matching transcript IDs.
        """
        if filter_keys is None or len(filter_keys) == 0:
            # No filtering needed, load all data
            return load_parquet_in_batches_with_filter(parquet_path)
        
        # Extract unique transcript IDs from LIVE format geometries
        transcript_ids = set()
        for live_geom in filter_keys:
            try:
                if isinstance(live_geom, geometry.Point):
                    transcript_id = int(live_geom.x)
                    transcript_ids.add(transcript_id)
                elif isinstance(live_geom, geometry.LineString):
                    # Get transcript ID from first coordinate (should be same for all coordinates)
                    coords = list(live_geom.coords)
                    if coords:
                        transcript_id = int(coords[0][0])
                        transcript_ids.add(transcript_id)
                # Skip other geometry types
            except (ValueError, AttributeError, IndexError) as e:
                # If extraction fails, skip this geometry
                print(f"Warning: Could not extract transcript ID from geometry {live_geom}: {e}")
                continue
        
        if not transcript_ids:
            # No valid transcript IDs extracted, load all data
            return load_parquet_in_batches_with_filter(parquet_path)
        
        # Create filter function that matches any STORE format tuple with these transcript IDs
        def transcript_filter(store_tuple):
            """Filter function that checks if STORE format tuple has matching transcript ID."""
            try:
                if isinstance(store_tuple, tuple) and len(store_tuple) == 2:
                    # STORE format: ((transcript_id, pos1), (transcript_id, pos2))
                    transcript_id1, _ = store_tuple[0]
                    return transcript_id1 in transcript_ids
                return False
            except (TypeError, ValueError, IndexError):
                return False
            
        
        # Load parquet with transcript-based filtering
        return load_parquet_in_batches_with_filter(
            parquet_path=parquet_path,
            key_column=filter_column,
            filter_func=transcript_filter
        )

    @staticmethod
    def preprocess_column(series: pd.Series) -> gpd.GeoSeries:
        """Preprocess the column to ensure it is in a suitable format for range matching.

        Args:
            series: The column to preprocess.

        Returns:
            The preprocessed column as GeoSeries with numeric geometries.
        """
        live_series = RangeJoin.raw_to_live_series(series)
        store_series = RangeJoin.live_to_store_series(live_series)
        return store_series

    # ============================================================================
    # FORMAT CONVERSION METHODS
    # ============================================================================

    @staticmethod
    def raw_to_live(raw_value: Union[str, tuple]) -> geometry.base.BaseGeometry:
        """Convert RAW format (HGVS expression) to LIVE format (Shapely geometry).
        
        RAW format: HGVS expressions like "NP_123456.1:p.Arg123Gln"
        LIVE format: Shapely Point or LineString objects with numeric coordinates
        
        Example:
            RAW: "NP_123456.1:p.Arg123Gln" → LIVE: Point(42, 123) 
            RAW: "NP_123456.1:p.Arg123_456del" → LIVE: LineString([(42, 123), (42, 456)])
        
        Args:
            raw_value: Single RAW format value (HGVS expression)
            
        Returns:
            Shapely geometry object with numeric coordinates
        """
        # Step 1: Parse HGVS value to structured data
        parsed_data = RangeJoin.parse_hgvs_value(raw_value)

        # Step 2: Map transcript to integer (single value operation)
        if parsed_data.get('transcript'):
            transcript_name = parsed_data['transcript']
            if transcript_name not in RangeJoin._transcript_cache:
                # Get mapping for single transcript
                new_mappings = get_transcript_mappings([transcript_name])
                RangeJoin._transcript_cache.update(new_mappings)

            transcript_id = RangeJoin._transcript_cache.get(transcript_name)
            if transcript_id is not None:
                parsed_data = parsed_data.copy()
                parsed_data['transcript_id'] = transcript_id

        # Step 3: Convert to geometry with numeric coordinates
        return RangeJoin.create_geometry_from_mapped_data(parsed_data)

    @staticmethod
    def live_to_store(geom: geometry.base.BaseGeometry) -> Tuple[Tuple[int, int], Tuple[int, int]]:
        """Convert LIVE format (Shapely geometry) to STORE format (2-tuple).
        
        LIVE format: Shapely Point or LineString with numeric coordinates
        STORE format: ((transcript_id, pos1), (transcript_id, pos2))
        
        Example:
            LIVE: Point(42, 123) → STORE: ((42, 123), (42, 123))
            LIVE: LineString([(42, 123), (42, 456)]) → STORE: ((42, 123), (42, 456))
        
        Args:
            geom: Shapely geometry object with numeric coordinates
            
        Returns:
            2-tuple format: ((transcript_id, pos1), (transcript_id, pos2))
            For Points: same position repeated for consistent format
        """
        if isinstance(geom, geometry.Point):
            # Point: repeat same position for consistent format
            transcript_id = int(geom.x)
            pos = int(geom.y)
            return ((transcript_id, pos), (transcript_id, pos))
            
        elif isinstance(geom, geometry.LineString):
            # LineString: extract start and end coordinates
            coords = list(geom.coords)
            if len(coords) >= 2:
                transcript_id = int(coords[0][0])  # Should be same for both points
                pos1 = int(coords[0][1])
                pos2 = int(coords[1][1])
                return ((transcript_id, pos1), (transcript_id, pos2))
            else:
                # Fallback: treat as point
                transcript_id = int(coords[0][0])
                pos = int(coords[0][1])
                return ((transcript_id, pos), (transcript_id, pos))
                
        else:
            raise ValueError(f"Unsupported geometry type for STORE conversion: {type(geom)}")

    @staticmethod
    def store_to_live(store_tuple: Tuple[Tuple[int, int], Tuple[int, int]]) -> geometry.base.BaseGeometry:
        """Convert STORE format (2-tuple) to LIVE format (Shapely geometry).
        
        STORE format: ((transcript_id, pos1), (transcript_id, pos2))
        LIVE format: Shapely Point or LineString with numeric coordinates
        
        Example:
            STORE: ((42, 123), (42, 123)) → LIVE: Point(42, 123)
            STORE: ((42, 123), (42, 456)) → LIVE: LineString([(42, 123), (42, 456)])
        
        Args:
            store_tuple: 2-tuple format ((transcript_id, pos1), (transcript_id, pos2))
            
        Returns:
            Shapely geometry object (Point if pos1==pos2, LineString otherwise)
        """

        if not (isinstance(store_tuple, tuple) and len(store_tuple) == 2):
            raise ValueError("STORE format must be a 2-tuple: ((transcript_id, pos1), (transcript_id, pos2))")
        
        (transcript_id1, pos1), (transcript_id2, pos2) = store_tuple
        
        # Validate transcript IDs match
        if transcript_id1 != transcript_id2:
            raise ValueError(f"Transcript IDs must match in STORE format: {transcript_id1} != {transcript_id2}")
        
        transcript_id = transcript_id1
        
        if pos1 == pos2:
            # Same position: create Point
            return geometry.Point(transcript_id, pos1)
        else:
            # Different positions: create LineString
            return geometry.LineString([(transcript_id, pos1), (transcript_id, pos2)])

    # ============================================================================
    # BULK CONVERSION UTILITIES
    # ============================================================================

    @staticmethod
    def raw_to_live_series(series: pd.Series) -> gpd.GeoSeries:
        """Convert a Series of RAW format values to LIVE format geometries.
        
        Uses batch transcript mapping for efficiency when processing multiple values.
        
        Args:
            series: Series containing RAW format data (HGVS expressions)
            
        Returns:
            GeoSeries with LIVE format geometries
        """
        # Step 1: Parse HGVS values to structured data
        parsed_data = series.apply(RangeJoin.parse_hgvs_value)
        
        # Step 2: Map transcripts to integers (batch operation for efficiency)
        mapped_data = RangeJoin.map_transcripts_to_integers(parsed_data)
        
        # Step 3: Convert to geometries with numeric coordinates
        return mapped_data.apply(RangeJoin.create_geometry_from_mapped_data)

    @staticmethod
    def live_to_store_series(geoseries: gpd.GeoSeries) -> pd.Series:
        """Convert a GeoSeries of LIVE format geometries to STORE format tuples.
        
        Args:
            geoseries: GeoSeries containing Shapely geometries
            
        Returns:
            Series containing STORE format tuples
        """
        return geoseries.apply(RangeJoin.live_to_store)

    @staticmethod
    def store_to_live_series(series: pd.Series) -> gpd.GeoSeries:
        """Convert a Series of STORE format tuples to LIVE format geometries.
        
        Args:
            series: Series containing STORE format tuples
            
        Returns:
            GeoSeries containing Shapely geometries
        """
        return gpd.GeoSeries(series.apply(RangeJoin.store_to_live))

    # ============================================================================
    # INTERNAL PROCESSING METHODS (for raw_to_live conversion)
    # ============================================================================

    @staticmethod
    def parse_hgvs_value(value: Union[str, tuple]) -> Dict[str, Any]:
        """Internal method: Step 1 of raw_to_live conversion.
        Parse HGVS notation or other input formats to structured data.

        Args:
            value: The input value to parse (HGVS string, tuple, etc.)

        Returns:
            Dictionary with parsed data:
                {
                    'transcript': str,
                    'pos1': int,
                    'pos2': int|None,
                    'original_type': str,
                    'wkt_string': str|None,
                    'geometry': geometry.base.BaseGeometry|None
                }
        """
        if isinstance(value, str):
            hgvs_match = parse_hgvs_protein(value)
            if hgvs_match:
                # Valid HGVS protein notation
                return {
                    'transcript': hgvs_match.get('Sequence'),
                    'pos1': hgvs_match.get('Pos1'),
                    'pos2': hgvs_match.get('Pos2'),
                    'original_type': 'hgvs'
                }
            else:
                # Assume WKT string - return as-is for direct geometry conversion
                return {
                    'transcript': None,
                    'pos1': None,
                    'pos2': None,
                    'original_type': 'wkt',
                    'wkt_string': value
                }
        elif isinstance(value, tuple):
            # Tuple coordinates
            return {
                'transcript': None,
                'pos1': value[0] if len(value) > 0 else None,
                'pos2': value[1] if len(value) > 1 else None,
                'original_type': 'tuple'
            }
        elif isinstance(value, geometry.base.BaseGeometry):
            # Already a geometry object
            return {
                'transcript': None,
                'pos1': None,
                'pos2': None,
                'original_type': 'geometry',
                'geometry': value
            }
        else:
            raise ValueError(f"Unsupported geometry value type: {type(value)}")

    @staticmethod
    def map_transcripts_to_integers(parsed_series: pd.Series) -> pd.Series:
        """Internal method: Step 2 of raw_to_live conversion.
        Map transcript IDs to integer values using the transcript database.
        
        Uses caching to avoid repeated database queries for the same transcripts.

        Args:
            parsed_series: Series of parsed data dictionaries from parse_hgvs_value

        Returns:
            Series with transcript names replaced by integer IDs
        """
        # Extract unique transcript names that need mapping
        transcript_names = set()
        for parsed_data in parsed_series:
            if parsed_data.get('transcript'):
                transcript_names.add(parsed_data['transcript'])
        
        # Filter out already cached transcripts
        uncached_transcripts = [name for name in transcript_names if name not in RangeJoin._transcript_cache]
        
        # Get mappings for uncached transcripts
        if uncached_transcripts:
            new_mappings = get_transcript_mappings(uncached_transcripts)
            RangeJoin._transcript_cache.update(new_mappings)
        
        # Apply mappings to the series
        def map_transcript_in_data(parsed_data):
            if parsed_data.get('transcript'):
                transcript_id = RangeJoin._transcript_cache.get(parsed_data['transcript'])
                if transcript_id is not None:
                    parsed_data = parsed_data.copy()
                    parsed_data['transcript_id'] = transcript_id
            return parsed_data
        
        return parsed_series.apply(map_transcript_in_data)

    @staticmethod
    def create_geometry_from_mapped_data(mapped_data: Dict[str, Any]) -> geometry.base.BaseGeometry:
        """Internal method: Step 3 of raw_to_live conversion.
        Create geometry objects from mapped data with numeric coordinates.

        Args:
            mapped_data: Dictionary with mapped transcript data

        Returns:
            Shapely geometry object with numeric coordinates
        """
        original_type = mapped_data.get('original_type')
        
        if original_type == 'hgvs':
            transcript_id = mapped_data.get('transcript_id')
            pos1 = mapped_data.get('pos1')
            pos2 = mapped_data.get('pos2')
            
            if transcript_id is not None and pos1 is not None:
                if (pos2 is not None) and (pos1 != pos2):
                    # Range: create LineString with numeric coordinates
                    return geometry.LineString([(transcript_id, pos1), (transcript_id, pos2)])
                else:
                    # Single position: create Point with numeric coordinates
                    return geometry.Point(transcript_id, pos1)
            else:
                # Fallback: create a point at origin if mapping failed
                return geometry.Point(0, 0)
                
        elif original_type == 'wkt':
            # Parse WKT string directly
            return wkt.loads(mapped_data['wkt_string'])
            
        elif original_type == 'tuple':
            # Create point from tuple coordinates
            transcript_id = mapped_data.get('transcript_id')
            pos1 = mapped_data.get('pos1')
            pos2 = mapped_data.get('pos2')
            if pos1 is not None:
                if pos2 is not None:
                    return geometry.Point(pos1, pos2)
                else:
                    return geometry.Point(pos1, 0)
            return geometry.Point(0, 0)
            
        elif original_type == 'geometry':
            # Return existing geometry
            return mapped_data['geometry']
            
        else:
            raise ValueError(f"Unknown original_type: {original_type}")

    @classmethod
    def clear_transcript_cache(cls):
        """Clear the transcript cache. Useful for testing or memory management."""
        cls._transcript_cache.clear()

    @staticmethod
    def parse_geometry_value(value: Union[str, tuple]) -> geometry.base.BaseGeometry:
        """DEPRECATED: Use raw_to_live() method instead.
        
        This method is kept for backward compatibility but creates geometries 
        with string coordinates which don't work well with spatial operations.
        The new format conversion methods provide better structure and performance.

        Args:
            value: The geometry value to parse.

        Returns:
            A shapely geometry object.  
        """
        if isinstance(value, str):
            hgvs_match = parse_hgvs_protein(value)
            if hgvs_match:
                # If it's a valid HGVS, parse it as a protein HGVS
                transcript = hgvs_match.get('Sequence', None)
                pos1 = hgvs_match.get('Pos1', None)
                pos2 = hgvs_match.get('Pos2', None)

                if transcript and pos1:
                    if pos2:
                        # If it's a range, create a LineString
                        return geometry.LineString([(transcript, pos1), (transcript, pos2)])
                    else:
                        # If it's a single position, create a Point
                        return geometry.Point((transcript, pos1))
                    
            else:
                # If not a valid HGVS, assume it's a WKT string
                return wkt.loads(value)
        elif isinstance(value, tuple):
            return geometry.Point(value)
        elif isinstance(value, geometry.base.BaseGeometry):
            return value
        else:
            raise ValueError("Unsupported geometry value type")

    @staticmethod
    def get_join_type():
        return "range"
