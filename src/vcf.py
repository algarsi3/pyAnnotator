import re
import logging
import subprocess
import tempfile
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Union
from tqdm import tqdm

from .definitions import ANN_VALUES_SEPARATOR, INTERPRETATION_SEPARATOR, SIFT_VALUES_SEPARATOR, VCF_DEFAULT_FIELDS


logger = logging.getLogger(__name__)


class VCFProgressManager:
    """
    Simple progress bar manager for VCF processing operations.
    Manages weighted progress across multiple processing steps.
    """
    
    def __init__(self, total_steps: int = 100, description: str = "Processing VCF", disable: bool = False):
        """
        Initialize the progress manager.
        
        Args:
            total_steps (int): Total progress steps (default 100 for percentage)
            description (str): Description shown in progress bar
            disable (bool): If True, disables the progress bar
        """
        self.total_steps = total_steps
        self.current_progress = 0
        self.disable = disable
        self.pbar = tqdm(total=total_steps, desc=description, disable=disable, leave=False, unit="step")
    
    def update(self, steps: float = 1.0):
        """
        Update progress by specified number of steps.
        
        Args:
            steps (float): Number of steps to advance (can be fractional)
        """
        if not self.disable and self.current_progress < self.total_steps:
            actual_steps = min(steps, self.total_steps - self.current_progress)
            self.current_progress += actual_steps
            self.pbar.update(actual_steps)
    
    def set_description(self, description: str):
        """Update the progress bar description."""
        if not self.disable:
            self.pbar.set_description(description)
    
    def close(self):
        """Close the progress bar."""
        if not self.disable:
            self.pbar.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


def count_vcf_variants(vcf_path: Path) -> int:
    """
    Count the number of variant lines in a VCF file (excluding header lines).
    
    Args:
        vcf_path (Path): Path to the VCF file
        
    Returns:
        int: Number of variant lines
    """
    try:
        # Use bcftools to count variants efficiently
        cmd = ["bcftools", "view", "-H", str(vcf_path), "|", "wc", "-l"]
        result = subprocess.run(" ".join(cmd), shell=True, capture_output=True, text=True, check=True)
        return int(result.stdout.strip())
    except (subprocess.CalledProcessError, ValueError):
        # Fallback to manual counting if bcftools fails
        logger.warning("bcftools count failed, using fallback method")
        count = 0
        with open(vcf_path, 'r') as f:
            for line in f:
                if not line.startswith('#'):
                    count += 1
        return count



### Main VCF loading function
def load_vcf(
            vcf_path: Path,
            info_fields_to_load: list[str] = None,
            save_tsv_path : Path = None,
            do_process_ann : bool = False,
            do_process_lof_nmd : bool = False,
            do_process_sift : bool = False,
            do_process_all : bool = False,
            show_progress: bool = True
        ) -> pd.DataFrame:
    '''
    Load a VCF file into a DataFrame

    Args:
        vcf_path (Path): vcf to load
        vcf_fields_to_load (list[str], optional): vcf fields to load in the dataframe. Defaults to None.
        info_fields_to_load (list[str], optional): vcf INFO fields to load in the dataframe. Defaults to None.
        save_tsv_path (Path, optional): Save path if needed for the intermediate .tsv file created during conversion. Defaults to None.
        do_process_ann (bool, optional): Process ANN annotation fields. Defaults to False.
        do_process_lof_nmd (bool, optional): Process LOF and NMD annotation fields. Defaults to False.
        do_process_sift (bool, optional): Unwraps the SIFT annotated fields into the dataframe. Defaults to False.
        do_process_all (bool, optional): Performs every processing. Defaults to False.
        show_progress (bool, optional): Show progress bar during processing. Defaults to True.

    Raises:
        FileNotFoundError: Not file found exception

    Returns:
        pd.DataFrame: vcf loaded as Dataframe
    '''
    
    # Define step weights (total should be 100)
    STEP_WEIGHTS = {
        'validation': 1,
        'header_info': 2,
        'vcf_to_tsv': 72,  # Most time-consuming
        'read_tsv': 10,
        'process_ann': 5,
        'process_lof_nmd': 3,
        'process_sift': 5,
        'finalize': 2
    }
    
    with VCFProgressManager(total_steps=100, description="Loading VCF", disable=not show_progress) as progress:
        
        # Step 1: Validation
        progress.set_description("Validating input")
        if isinstance(vcf_path, str):
            logger.warning(f'Path {vcf_path} is a string, converting to Path object')
            vcf_path = Path(vcf_path)

        if not vcf_path.exists():
            raise FileNotFoundError(f'File {vcf_path} does not exist')
        
        if save_tsv_path is not None:
            if isinstance(save_tsv_path, str):
                logger.warning(f'Path {save_tsv_path} is a string, converting to Path object')
                save_tsv_path = Path(save_tsv_path)
            elif isinstance(save_tsv_path, Path) and not save_tsv_path.is_absolute():
                logger.warning(f'Path {save_tsv_path} is relative, appending to input file parent dir')
                save_tsv_path = vcf_path.parent / save_tsv_path
        else:
            save_tsv_path = Path(tempfile.mkdtemp()) / vcf_path.with_suffix('.tsv').name
        
        progress.update(STEP_WEIGHTS['validation'])
        
        # Step 2: Get VCF header info
        progress.set_description("Reading VCF header")
        header_info = get_vcf_header_info(vcf_path)
        
        # If NO info fields was defined to be extracted, extract every INFO field
        if info_fields_to_load is None:
            info_fields_to_load = header_info.keys()
        
        progress.update(STEP_WEIGHTS['header_info'])
        
        # Step 3: VCF to TSV conversion (most time-consuming)
        progress.set_description("Converting VCF to TSV")
        vcf_to_tsv(input_path=vcf_path, output_path=save_tsv_path, 
                   vcf_fields_to_extract=VCF_DEFAULT_FIELDS,
                   info_fields_to_extract=info_fields_to_load,
                   progress_manager=progress,
                   progress_weight=STEP_WEIGHTS['vcf_to_tsv'])

        # Step 4: Read TSV file
        progress.set_description("Reading TSV file")
        vcf_df = pd.read_csv(save_tsv_path, sep='\t')
        progress.update(STEP_WEIGHTS['read_tsv'])

        # Step 5: Process the ANN field
        if do_process_ann or do_process_all and 'ANN' in vcf_df.columns:
            progress.set_description("Processing ANN field")
            logger.info('Processing ANN field')
            vcf_df = process_ann_field(vcf_df)
        progress.update(STEP_WEIGHTS['process_ann'])
        
        # Step 6: Process the LOF and NMD fields
        if do_process_lof_nmd or do_process_all and ('LOF' in vcf_df.columns or 'NMD' in vcf_df.columns):
            progress.set_description("Processing LOF and NMD fields")
            logger.info('Processing LOF and NMD fields')
            vcf_df = process_lof_nmd_field(vcf_df)
        progress.update(STEP_WEIGHTS['process_lof_nmd'])

        # Step 7: Process the SIFT fields
        if do_process_sift or do_process_all:
            progress.set_description("Processing SIFT fields")
            logger.info('Processing SIFT fields')
            vcf_df = process_sift_fields(vcf_df, header_info)
        progress.update(STEP_WEIGHTS['process_sift'])

        # Step 8: Finalize
        progress.set_description("Finalizing")
        rename_vcf_columns(vcf_df)
        progress.update(STEP_WEIGHTS['finalize'])

        return vcf_df

### VCF to TSV conversion

def vcf_to_tsv(input_path: Path, output_path: Path,
               vcf_fields_to_extract : list = VCF_DEFAULT_FIELDS, 
               info_fields_to_extract: list=None,
               progress_manager: VCFProgressManager = None,
               progress_weight: int = 70) -> None:
    '''
    Reads a VCF file using bcftools and converts it to TSV format.

    Args:
        input_path (Path): input file to read (vcf)
        output_path (Path): output path (csv tabulated file)
        vcf_fields_to_extract (list, optional): Fields to retrieve from the VCF. Defaults to VCF_DEFAULT_FIELDS.
        info_fields_to_extract (list, optional): Genomic fields to retrieve from the VCF. Defaults to None.
        filter_value (str, optional): Filter value for bcftools. Defaults to None.
        progress_manager (VCFProgressManager, optional): Progress manager instance. Defaults to None.
        progress_weight (int, optional): Weight of this step in overall progress. Defaults to 70.

    Returns:
        None
    '''

    vcf_fields_to_extract_formatted = "\t".join([f"%{field}" for field in vcf_fields_to_extract])
    # Append the genomic fields if exists (INFO fields)
    if info_fields_to_extract:
        info_format = "\t".join([f"%INFO/{field}" for field in info_fields_to_extract])
        vcf_format = f"{vcf_fields_to_extract_formatted}\t{info_format}\n"
    else:
        vcf_format = f"{vcf_fields_to_extract_formatted}\n"

    # Builds and appends the header to the output file
    header = vcf_fields_to_extract
    if info_fields_to_extract:
        header += info_fields_to_extract
        
    with open(output_path, "w") as tsv_file:
        tsv_file.write("\t".join(header) + "\n")
    
    # builds bcftools command    
    cmd_query = ["bcftools", "query", "-f", vcf_format, str(input_path)]
    
    logger.info(f'Executing command: {cmd_query}')
    
    # Get total number of variants for progress tracking
    total_variants = None
    if progress_manager is not None:
        try:
            total_variants = count_vcf_variants(input_path)
            logger.debug(f"VCF file has {total_variants} variants")
        except Exception as e:
            logger.warning(f"Could not count variants for progress tracking: {e}")
    
    # Execute the bcftools query command with consistent processing
    with open(output_path, 'a') as output_file:
        # Always run bcftools with line-by-line processing
        process = subprocess.Popen(cmd_query, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        lines_processed = 0
        last_progress_update = 0.0
        
        # Only calculate update interval if we have progress tracking
        if progress_manager is not None and total_variants is not None and total_variants > 0:
            progress_update_interval = max(1, total_variants // 100)  # Update progress at most 100 times
        else:
            progress_update_interval = float('inf')  # Never update progress
        
        try:
            for line in process.stdout:
                output_file.write(line)
                lines_processed += 1
                
                # Update progress periodically to avoid overhead (only if progress tracking is enabled)
                if lines_processed % progress_update_interval == 0:
                    # Calculate current progress percentage (0.0 to 1.0)
                    progress_percentage = lines_processed / total_variants
                    # Convert to progress steps for this operation
                    current_progress_steps = progress_percentage * progress_weight
                    # Only update the difference since last update
                    steps_to_update = round(current_progress_steps - last_progress_update, 2)
                    if steps_to_update > 0:
                        progress_manager.update(steps_to_update)
                        last_progress_update = current_progress_steps
            
            # Ensure we complete the progress for this step (only if progress tracking is enabled)
            if progress_manager is not None:
                remaining_steps = progress_weight - last_progress_update
                if remaining_steps > 0:
                    progress_manager.update(remaining_steps)
            
            process.wait()
            if process.returncode != 0:
                stderr_output = process.stderr.read()
                raise subprocess.CalledProcessError(process.returncode, cmd_query, stderr_output)
                
        except Exception as e:
            process.terminate()
            process.wait()
            raise e



### VCF header info extraction
def get_vcf_header_info(vcf_path: Path) -> Dict[str, str]:
    '''
    Retrieves the vcf header data as lists with the field names and its descriptors 

    Args:
        vcf_path (Path): VCF to read

    Returns:
        list[str, str]: list with the keys and the values of found in the comments of the read VCF (including the annotated fields names and its descriptions)
    '''
    header_info = {}
    # regex to search for the header needed information
    
    cmd = ["bcftools", "view", "-h", str(vcf_path)]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        for line in result.stdout.splitlines():
            if line.startswith("##INFO"):
                line_info = parse_header_line(line)
                if line_info:
                    header_info.update(line_info)
            elif not line.startswith("##"):
                break
    except subprocess.CalledProcessError as e:
        print(f"Error running bcftools: {e.stderr}")

    return header_info

def parse_header_line(header_line: str) -> Dict[str, str]:
    '''
    Parses a header line of a VCF file to extract its description (containing the field format)

    Args:
        header_line (str): string containing one 
    '''
    info_re = re.compile(r'##INFO=<ID=(?P<id>[^,]+),.*Description="(?P<desc>[^"]+)">')

    match = info_re.search(header_line)

    if match:
        match_id = match.group('id')
        match_desc = match.group('desc')
        return {match_id: match_desc}
    else:
        return None

### ANN field processing

def process_ann_field(in_df: pd.DataFrame, separator = ANN_VALUES_SEPARATOR) -> pd.DataFrame:
    '''
    Process annotation field (ANN) extracting the fields of interest 
    and falttening into independant fields

    Args:
        in_df (pd.DataFrame): Dataframe to process

    Returns:
        pd.DataFrame: Dataframe processed with the interest fields flatten 
    '''
    ann_columns = ["ALT", "Annotation", "Impact", "Gene Name", "Gene Id", "Feature type", "Feature ID", "Transcript biotype", 
               "Rank/Total", "HGVS.c", "HGVS.p", "cDNA_position", "CDS_position", "Protein position", "Distance to feature", "Errors"]

    if 'ANN' not in in_df.columns:
        logger.warning("No 'ANN' column found in the DataFrame. Returning original DataFrame.")
        return in_df

    ann_series = in_df['ANN'].apply(keep_first_interpretation)

    ann_splitted = ann_series.str.split(separator, expand=True)
    ann_splitted.columns = ann_columns
    ann_splitted.replace(to_replace = np.nan, value = None, inplace=True)

    ann_df = ann_splitted.apply(ann_processing, axis=1)

    processed_df = pd.concat(
            [
                in_df.drop('ANN', axis=1),
                ann_df
            ]
            , axis=1
        )
    
    return processed_df

def keep_first_interpretation(ann_value: str, interpretation_separator : str = INTERPRETATION_SEPARATOR) -> str:
    # Splits the annotated values (multiple annotations by record)
    #! keep only the first annotation (temporal)
    if isinstance(ann_value, str):
        snpeff_matches = ann_value.split(interpretation_separator)
        ann_value = snpeff_matches[0]
    
    return ann_value

def ann_processing(ann_row: pd.Series) -> pd.Series:
    '''
    Process ANN field by row falttening the fields of interest and building HGVS Expressions when needed

    Args:
        row (pd.Series): DataFrame row to process

    Returns:
        pd.Series: Row processed
    '''
    #? ANN field default description
    # Functional annotations: 'Allele | Annotation | Annotation_Impact | Gene_Name | Gene_ID | Feature_Type | Feature_ID | Transcript_BioType | Rank | HGVS.c | HGVS.p | cDNA.pos / cDNA.length | CDS.pos / CDS.length | AA.pos / AA.length | Distance | ERRORS / WARNINGS / INFO' ">

    hgvs_c = ann_row.get('HGVS.c', None)
    hgvs_p = ann_row.get('HGVS.p', None)

    if ann_row['Feature ID'] is not None:
        if hgvs_c is not None:
            hgvs_c = str(ann_row['Feature ID']) + ':' + hgvs_c
        if hgvs_p is not None:
            hgvs_p = str(ann_row['Feature ID']) + ':' + hgvs_p
    
    #? New columns list
    # ["Gene.official_symbol@SnpEff", "Transcript.name@SnpEff", "HGVSExpression@SnpEff", "ImpactPrediction.impact@SnpEff", "ImpactPrediction.description@SnpEff", "Variant.alt@SnpEff"]

    # Returns the dictionary mapped as a series
    return pd.Series({
        "Gene.official_symbol@SnpEff": ann_row.get("Gene Name", None),
        "Transcript.name@SnpEff": ann_row.get("Feature ID", None),
        "HGVSExpression_C@SnpEff": hgvs_c,
        "HGVSExpression_P@SnpEff": hgvs_p,
        "ImpactPrediction.impact@SnpEff": ann_row.get("Impact", None),
        "ImpactPrediction.description@SnpEff": ann_row.get("Annotation", None),
        "Variant.alt@SnpEff": ann_row.get("ALT", None),
    })

### LOF and NMD field processing

def process_lof_nmd_field(in_df: pd.DataFrame) -> pd.DataFrame: 
    '''
    Process DataFrame to remove not necessary data from LOF and NMD fields

    Args:
        in_df (pd.DataFrame): DataFrame to process

    Returns:
        pd.DataFrame: Processed DataFrame
    '''
    if 'LOF' in in_df.columns:
        in_df['LOF'] = in_df['LOF'].apply(keep_first_interpretation).apply(lof_nmd_splitting)

    if 'NMD' in in_df.columns:
        in_df['NMD'] = in_df['NMD'].apply(keep_first_interpretation).apply(lof_nmd_splitting)
    
    return in_df

def lof_nmd_splitting(value: Union[str, None]) -> str:
    '''
    Split LOF and NMD fields into separate columns

    Args:
        value (Union[str, None]): Value to split. Format is '(A|B|C|D)'

    Returns:
        pd.Series: Series with the splitted values
    '''
    if value is None:
        return None
    elif isinstance(value, str):
        value = value.replace('(', '').replace(')', '')
        value_list = value.split('|')
        # must have 4 elements
        if len(value_list) == 4:
            return value_list[-1]
        else:
            logger.debug(f'Value {value} does not have 4 fields')
            # raise ValueError(f'Value {value} does not have 4 fields')
            return value
    elif (value is None) or (value == np.nan) or isinstance(value, float):
        return None
    else:
        raise TypeError(f'Value of type {type(value)} not supported')

### SIFT field processing

def process_sift_fields(in_df: pd.DataFrame, header_info : Dict[str, str] = None, drop_processed_columns : bool = True) -> pd.DataFrame:
    '''
    Processes snpSift annotated fields for each of the primary annotation databases used, to faltten the info in the dataframe

    Args:
        in_df (pd.DataFrame): Dataframe to process
        header_info (Dict[str, str]): Header information to process
        separator (str): Separator to split the fields
    Returns:
        pd.DataFrame: Dataframe with the sift fields processed
    '''
    sift_header_info = {name: desc for name, desc in header_info.items() if 'INFO' in name}
    sift_ann_df = pd.DataFrame()

    for info_key, info_desc in sift_header_info.items():
        # Process SIFT column
        field_df = sift_split_fn(in_df[info_key], info_desc)
        # Add the new columns to the dataframe
        sift_ann_df = pd.concat([sift_ann_df, field_df], axis=1)
        # Drop processed columns
        if drop_processed_columns:
            in_df.drop(info_key, axis=1, inplace=True)
    
    result_df = pd.concat(
        [in_df, sift_ann_df],
        axis=1,
    )

    return result_df

def sift_split_fn(sift_field_series: pd.Series, fielt_desc : str, separator : str = SIFT_VALUES_SEPARATOR) -> pd.DataFrame:
    '''
    Process an annotated VCF DataFrame to flatten the primary annotated databases values as dataframe rows
    Args:
        in_df (pd.DataFrame): Series of the field to parse
        field_name (str): field containing the nested fields to flatten
        new_cols (List[str]): columns mapping to flatten at

    Returns:
        pd.DataFrame: DataFrame processed with the flattened rows
    '''

    # get column values from the description
    sift_columns = fielt_desc.split(separator)
    
    # select sift DB column
    sift_field_series = sift_field_series.apply(keep_first_interpretation)
    
    sift_processed_df = sift_field_series.str.split(separator, expand=True)
    sift_processed_df.columns = sift_columns

    return sift_processed_df

### Column renaming

def rename_vcf_columns(vcf_df : pd.DataFrame):
    # .GT column renaming
    gt_col = [col for col in vcf_df.columns if '.GT' in col]
    if len(gt_col) == 1:
        vcf_df = vcf_df.rename(columns={gt_col[0]: 'GT'}, inplace=True)
    elif len(gt_col) != 1:
        logger.debug(f"There are {len(gt_col)} columns containing '.GT' field")

    # other columns renaming

def rename_columns_with_mapping(in_df: pd.DataFrame, column_mapping: dict) -> pd.DataFrame:
    '''
    Rename df column according to a mapping dict

    Args:
        in_df (pd.DataFrame): DataFrame to modify
        column_mapping (dict): Mapping dictionary for renaming columns

    Returns:
        pd.DataFrame: DataFrame with the columns renamed
    '''
    for original, new in column_mapping.items():
        # Look in the dataframe for the columns to be renamed according to the dict
        format_cols = [col for col in in_df.columns if original in col]
        if format_cols:
            in_df = in_df.rename(columns={format_cols[0]: new}) # rename columns
    return in_df