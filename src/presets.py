


import logging

PRESET_COLUMNS_GROUPS = {
    'ChromosomicPosition [chrom-pos-ref-alt]': ['CHROM', 'POS', 'REF', 'ALT'],
    'ChromosomicPosition [chrom-pos]': ['CHROM', 'POS'],
    # 'Other [gene-impact]': ['GENE', 'IMPACT'],
}

logger = logging.getLogger(__name__)


def get_compatible_presets(available_columns):
    """
    Check which presets are compatible with the available columns.
    
    Args:
        available_columns (list): List of column names available in the file
        
    Returns:
        list: List of compatible preset names
    """
    compatible_presets = []
    for preset_name, preset_columns in PRESET_COLUMNS_GROUPS.items():
        if all(col in available_columns for col in preset_columns):
            compatible_presets.append(preset_name)
    return compatible_presets


def get_preset_columns(preset_name):
    """
    Get the columns for a specific preset.
    
    Args:
        preset_name (str): Name of the preset
        
    Returns:
        list: List of column names for the preset, or None if preset doesn't exist
    """
    return PRESET_COLUMNS_GROUPS.get(preset_name)


def compute_compound_columns_from_presets(df) -> 'pd.DataFrame':
    """
    Check for compatible presets with the dataframe and compute composed columns.
    Removes the original columns that were used to create the composed column.
    
    This function uses the general DataFrame operations from operations.py
    but adds preset-specific logic for column selection.
    
    Args:
        df (pd.DataFrame): The dataframe to process
        
    Returns:
        pd.DataFrame: The processed dataframe with composed columns
    """
    from .operations import compute_compound_column
    
    # Make a copy to avoid modifying the original
    processed_df = df.copy()
    
    # Get available columns from the dataframe
    available_columns = processed_df.columns.tolist()
    
    # Check for compatible presets
    compatible_presets = get_compatible_presets(available_columns)
    
    if not compatible_presets:
        return processed_df
    
    logger.info(f"✨ Found {len(compatible_presets)} compatible preset(s), creating composed columns...")
    
    # Keep track of all columns to drop at the end
    columns_to_drop = set()
    
    # Process each compatible preset
    for preset_name in compatible_presets:
        preset_columns = get_preset_columns(preset_name)
        
        # Check if all required columns are present
        if all(col in processed_df.columns for col in preset_columns):
            # Use the existing operation to create the compound column
            # The compound column already has the correct name from compute_compound_column_name
            compound_column = compute_compound_column(processed_df, preset_columns, compound_separator='-')
            
            # Add the compound column using its computed name
            processed_df[compound_column.name] = compound_column
            
            # Mark these columns for removal at the end
            columns_to_drop.update(preset_columns)
            
            logger.info("Created '%s' from %s", compound_column.name, preset_columns)
    
    # Remove all used columns at the end to handle overlapping presets
    if columns_to_drop:
        # Only drop columns that still exist (some might have been used by multiple presets)
        columns_to_drop = columns_to_drop.intersection(processed_df.columns)
        processed_df = processed_df.drop(columns=list(columns_to_drop))
        logger.info("Removed original columns: %s", list(columns_to_drop))
    
    return processed_df