"""
Variant File Selection Utilities

This module provides reusable functions for variant file selection across the CLI.
It handles interactive selection, filtering, and validation of variant files.
"""

import asyncio
import inquirer
from typing import List, Optional
from prisma.models import VariantsFile

from .variant_file import (
    get_all_variant_files,
    get_variant_files_by_assembly,
    get_variant_file_by_name,
)


class VariantFileSelector:
    """Utility class for variant file selection operations."""

    @staticmethod
    async def get_available_variant_files(assembly: Optional[str] = None) -> List[VariantsFile]:
        """
        Get available variant files, optionally filtered by assembly.

        Args:
            assembly: Optional assembly filter (e.g., 'GRCh38.105')

        Returns:
            List of available VariantsFile objects
        """
        if assembly:
            return await get_variant_files_by_assembly(assembly)
        else:
            return await get_all_variant_files()

    @staticmethod
    def format_variant_file_display(variant_file: VariantsFile) -> str:
        """
        Format a variant file for display in selection lists.

        Args:
            variant_file: VariantsFile object to format

        Returns:
            Formatted string for display
        """
        return f"{variant_file.name} \t ({variant_file.assembly})"

    @staticmethod
    def interactive_single_selection(
        variant_files: List[VariantsFile],
        prompt: str = "Select a variant file:",
    ) -> Optional[VariantsFile]:
        """
        Interactive single variant file selection.

        Args:
            variant_files: List of available variant files
            prompt: Selection prompt message

        Returns:
            Selected VariantsFile object, or None if cancelled
        """
        if not variant_files:
            return None

        choices = [
            (VariantFileSelector.format_variant_file_display(vf), vf)
            for vf in variant_files
        ]
        return inquirer.list_input(prompt, choices=choices)

    @staticmethod
    def filter_by_names(variant_files: List[VariantsFile], names: List[str]) -> List[VariantsFile]:
        """
        Filter variant files by their names.

        Args:
            variant_files: List of variant files to filter
            names: List of variant file names to match

        Returns:
            List of matching variant files
        """
        return [vf for vf in variant_files if vf.name in names]

    @staticmethod
    def filter_by_assembly(variant_files: List[VariantsFile], assembly: str) -> List[VariantsFile]:
        """
        Filter variant files by assembly.

        Args:
            variant_files: List of variant files to filter
            assembly: Assembly version to match

        Returns:
            List of matching variant files
        """
        return [vf for vf in variant_files if vf.assembly == assembly]


# Convenience functions for common use cases
async def select_single_variant_file(
    assembly: Optional[str] = None,
    prompt: str = "Select a variant file:",
) -> Optional[VariantsFile]:
    """
    Convenience function for single variant file selection.

    Args:
        assembly: Optional assembly filter
        prompt: Selection prompt

    Returns:
        Selected VariantsFile object or None
    """
    variant_files = await VariantFileSelector.get_available_variant_files(assembly)
    if not variant_files:
        return None
    return VariantFileSelector.interactive_single_selection(variant_files, prompt)


async def resolve_variant_file(
    variant_file_name: Optional[str] = None,
    assembly: Optional[str] = None,
    interactive: bool = False,
) -> Optional[VariantsFile]:
    """
    Resolve a variant file by name or through interactive selection.

    This function implements a smart resolution strategy:
    1. If variant_file_name is provided, try to find it (optionally filtered by assembly)
    2. If not found and interactive=True, allow user to select from available files
    3. If assembly is specified, only show files matching that assembly

    Args:
        variant_file_name: Optional specific variant file name to resolve
        assembly: Optional assembly version to filter by
        interactive: Whether to allow interactive selection if name not found

    Returns:
        Resolved VariantsFile object, or None if not found/cancelled

    Raises:
        ValueError: If variant_file_name is specified but not found
    """
    # Get available variant files
    available_files = await VariantFileSelector.get_available_variant_files(assembly)

    if not available_files:
        return None

    # If a specific name is requested
    if variant_file_name:
        matching_files = VariantFileSelector.filter_by_names(available_files, [variant_file_name])

        if matching_files:
            if len(matching_files) == 1:
                return matching_files[0]
            else:
                # Multiple files with same name, filter by assembly if provided
                if assembly:
                    matching_files = VariantFileSelector.filter_by_assembly(
                        matching_files, assembly
                    )
                    if matching_files:
                        return matching_files[0]

        # If not found and not interactive, raise error
        if not interactive:
            raise ValueError(
                f"Variant file '{variant_file_name}' not found"
                + (f" for assembly {assembly}" if assembly else "")
            )

    # Interactive selection
    if interactive or not variant_file_name:
        return VariantFileSelector.interactive_single_selection(
            available_files, "Select a variant file:"
        )

    return None
