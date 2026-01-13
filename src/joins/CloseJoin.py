

import pandas as pd
import geopandas as gpd

from pathlib import Path
from typing import Union, Dict, Any
from shapely import geometry

from .RangeJoin import RangeJoin

from ..config import config


class CloseJoin(RangeJoin):
    """Join that matches rows based on amplified ranges for 'close' matching.
    
    Extends RangeJoin by amplifying geometries in the position axis to create
    broader matching ranges, useful for finding nearby annotations.
    """

    @staticmethod
    def preprocess_column(series: pd.Series) -> gpd.GeoSeries:
        """Preprocess the column with amplified geometries for close matching.
        
        Reuses RangeJoin's preprocessing to get proper numeric geometries,
        then applies amplification for broader matching ranges.

        Args:
            series: The column to preprocess.

        Returns:
            The preprocessed column as GeoSeries with amplified numeric geometries.
        """
        # First get the standard geometries from RangeJoin
        base_geometries = RangeJoin.raw_to_live_series(series)
        
        # Then amplify each geometry for close matching
        close_distance = config.CLOSE_DISTANCE
        amplified_geometries = base_geometries.apply(CloseJoin.amplify_geometry, amplification_factor=close_distance)

        store_geometries = RangeJoin.live_to_store_series(amplified_geometries)

        return store_geometries

    @staticmethod
    def amplify_geometry(geom: geometry.base.BaseGeometry, amplification_factor: int = 100) -> geometry.base.BaseGeometry:
        """Amplify an existing geometry object in the position axis.
        
        Amplifies geometries to create broader matching ranges:
        - Points become LineStrings (position ± amplification_factor)  
        - LineStrings get extended at both ends
        - Other geometries get buffered
        
        Args:
            geom: Existing Shapely geometry with numeric coordinates
            amplification_factor: Amount to amplify positions (default: 5)
            
        Returns:
            Amplified geometry for broader spatial matching
        """
        if isinstance(geom, geometry.Point):
            # Convert Point to amplified LineString in the y-direction (position axis)
            x, y = geom.x, geom.y
            return geometry.LineString([(x, y - amplification_factor), (x, y + amplification_factor)])
            
        if isinstance(geom, geometry.LineString):
            # Extend LineString at both ends in the y-direction (position axis)
            coords = list(geom.coords)
            if len(coords) >= 2:
                # Extend first and last points in the y-direction
                first_x, first_y = coords[0]
                last_x, last_y = coords[-1]

                new_coords = [(first_x, first_y - amplification_factor), (last_x, last_y + amplification_factor)]
                return geometry.LineString(new_coords)
            else:
                return geom

    @staticmethod
    def get_join_type():
        return "close"
