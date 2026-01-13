"""
Module for managing variant files - loading, processing, and storing them in the database.
"""

import logging
import pandas as pd

from pathlib import Path
from prisma.models import VariantsFile
from typing import Optional

from .utils.prisma.variants_file import VariantsFileCRUD
from .file import get_complete_file_format, load_file_to_dataframe
from .vcf import load_vcf
from .presets import compute_compound_columns_from_presets
from .annotation import annotate_snpeff

logger = logging.getLogger(__name__)


async def register_variant_file(name: str, file_path: Path, assembly: str) -> str:
    """
    Register a variant file in the database.

    Args:
        name (str): Name of the variant file
        file_path (Path): Path to the variant file
        assembly (str): Assembly version

    Returns:
        str: The ID of the registered variant file

    Raises:
        Exception: If database operation fails
    """
    variants_file_crud = VariantsFileCRUD()
    try:
        result = await variants_file_crud.create(
            name=name,
            path=str(file_path),
            assembly=assembly
        )
        logger.info(f"Registered variant file '{name}' at {file_path} with assembly {assembly}")
        return result.id
    finally:
        await variants_file_crud.disconnect()


async def get_all_variant_files() -> list[VariantsFile]:
    """
    Get all registered variant files from the database.

    Returns:
        list: List of all registered variant files

    Raises:
        Exception: If database operation fails
    """
    variants_file_crud = VariantsFileCRUD()
    try:
        variant_files = await variants_file_crud.get_all()
        return variant_files
    finally:
        await variants_file_crud.disconnect()


async def get_variant_files_by_assembly(assembly: str) -> list[VariantsFile]:
    """
    Get all variant files for a specific assembly.

    Args:
        assembly (str): The assembly version

    Returns:
        list: List of variant files for the specified assembly

    Raises:
        Exception: If database operation fails
    """
    variants_file_crud = VariantsFileCRUD()
    try:
        variant_files = await variants_file_crud.get_by_assembly(assembly)
        return variant_files
    finally:
        await variants_file_crud.disconnect()


async def get_variant_file_by_name(name: str) -> list[VariantsFile]:
    """
    Get variant files by name.

    Args:
        name (str): The name of the variant file

    Returns:
        list: List of variant files with the given name

    Raises:
        Exception: If database operation fails
    """
    variants_file_crud = VariantsFileCRUD()
    try:
        variant_files = await variants_file_crud.get_by_name(name)
        return variant_files
    finally:
        await variants_file_crud.disconnect()


async def delete_variant_file(variant_file_id: str) -> VariantsFile:
    """
    Delete a variant file from the database.

    Args:
        variant_file_id (str): The ID of the variant file to delete

    Returns:
        VariantsFile: The deleted variant file

    Raises:
        Exception: If database operation fails
    """
    variants_file_crud = VariantsFileCRUD()
    try:
        result = await variants_file_crud.delete(variant_file_id)
        logger.info(f"Deleted variant file with ID {variant_file_id}")
        return result
    finally:
        await variants_file_crud.disconnect()


def load_and_process_variant_file(
    file_path: Path,
    assembly: str,
    separator: Optional[str] = None,
    enable_streaming: bool = False,
    run_snpeff: bool = True,
) -> pd.DataFrame:
    """
    Load and process a variant file.

    This function:
    1. Reads the file and processes it
    2. Optionally annotates with SnpEff before parsing VCF files
    3. Computes composed columns from presets
    4. Returns the processed dataframe

    Args:
        file_path (Path): Path to the variant file
        assembly (str): Assembly version to use for SnpEff annotation
        separator (str, optional): Separator for CSV/TSV files
        enable_streaming (bool): If True, use streaming mode for SnpEff (only for VCF)
        run_snpeff (bool): If True, run SnpEff before loading VCF files

    Returns:
        pd.DataFrame: The processed variant dataframe

    Raises:
        FileNotFoundError: If the file doesn't exist
        ValueError: If the file format is not supported
    """
    logger.info(f"Loading and processing variant file: {file_path}")

    if not file_path.exists():
        raise FileNotFoundError(f"Variant file does not exist: {file_path}")

    # Check file format to determine processing approach
    file_format = get_complete_file_format(file_path)

    if file_format in [".vcf", ".vcf.gz"]:
        # For VCF files: optionally annotate with SnpEff before loading
        if run_snpeff:
            logger.info("Detected VCF file, annotating with SnpEff...")
            snpeff_output_path = annotate_snpeff(file_path, assembly, streaming=enable_streaming)
            vcf_source = snpeff_output_path
        else:
            logger.info("Detected VCF file, skipping SnpEff annotation as requested.")
            vcf_source = file_path

        df = load_vcf(vcf_source, do_process_ann=True, do_process_lof_nmd=True)
    else:
        # For non-VCF files: load directly with pandas
        logger.info(f"Loading non-VCF file...")
        df = load_file_to_dataframe(file_path, separator=separator, do_process_vcf=False)

    # Apply configured processors
    from .processors import apply_processors, get_variant_file_processors
    
    processors = get_variant_file_processors()
    if processors:
        logger.info(f"Applying {len(processors)} processor(s) to variant file")
        df = apply_processors(df, processors)
    
    # Compute composed columns from presets
    logger.info(f"Computing composed columns from presets...")
    df = compute_compound_columns_from_presets(df)

    logger.info(f"Successfully processed variant file with {len(df)} rows and {len(df.columns)} columns")
    return df


def save_variant_file(
    df: pd.DataFrame,
    output_path: Path,
    file_format: str = ".parquet",
) -> Path:
    """
    Save a processed variant dataframe to disk.

    Args:
        df (pd.DataFrame): The dataframe to save
        output_path (Path): Path to save the file
        file_format (str): File format to save ('parquet', 'csv', 'tsv')

    Returns:
        Path: The path where the file was saved

    Raises:
        ValueError: If file format is not supported
    """
    supported_formats = [".parquet", ".csv", ".tsv"]

    if file_format not in supported_formats:
        raise ValueError(
            f"Unsupported file format '{file_format}'. Supported formats: {supported_formats}"
        )

    # Create parent directories if they don't exist
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if file_format == ".parquet":
        df.to_parquet(output_path, index=False)
    elif file_format == ".csv":
        df.to_csv(output_path, index=False)
    elif file_format == ".tsv":
        df.to_csv(output_path, sep="\t", index=False)

    logger.info(f"Saved variant file to {output_path}")
    return output_path
