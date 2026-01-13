"""
Database Selection Utilities

This module provides reusable functions for database selection across the CLI.
It handles interactive selection, filtering, and validation of annotation databases.
"""

import asyncio
import inquirer
from typing import List, Optional, Union, Any
from prisma.models import Source

from .database import get_all_sources, get_source_by_assembly


class DatabaseSelector:
    """Utility class for database selection operations."""
    
    @staticmethod
    async def get_available_sources(assembly: Optional[str] = None) -> List[Source]:
        """
        Get available database sources, optionally filtered by assembly.
        
        Args:
            assembly: Optional assembly filter (e.g., 'GRCh38.105')
            
        Returns:
            List of available Source objects
        """
        if assembly:
            return await get_source_by_assembly(assembly)
        else:
            return await get_all_sources()
    
    @staticmethod
    def format_source_display(source: Source) -> str:
        """
        Format a source for display in selection lists.
        
        Args:
            source: Source object to format
            
        Returns:
            Formatted string for display
        """
        return f"{source.name} ({source.assembly}) - {source.join_type} join - Column: {source.join_column}"
    
    @staticmethod
    def interactive_single_selection(
        sources: List[Source], 
        prompt: str = "Select a database:"
    ) -> Optional[Source]:
        """
        Interactive single database selection.
        
        Args:
            sources: List of available sources
            prompt: Selection prompt message
            
        Returns:
            Selected Source object, or None if cancelled
        """
        if not sources:
            return None
            
        choices = [(DatabaseSelector.format_source_display(source), source) for source in sources]
        return inquirer.list_input(prompt, choices=choices)
    
    @staticmethod
    def interactive_multi_selection(
        sources: List[Source], 
        prompt: str = "Select databases (use space to select/deselect):"
    ) -> List[Source]:
        """
        Interactive multiple database selection.
        
        Args:
            sources: List of available sources
            prompt: Selection prompt message
            
        Returns:
            List of selected Source objects
        """
        if not sources:
            return []
            
        choices = [(DatabaseSelector.format_source_display(source), source) for source in sources]
        return inquirer.checkbox(prompt, choices=choices)
    
    @staticmethod
    def filter_by_names(sources: List[Source], names: List[str]) -> List[Source]:
        """
        Filter sources by their names.
        
        Args:
            sources: List of sources to filter
            names: List of database names to match
            
        Returns:
            List of matching sources
        """
        return [source for source in sources if source.name in names]
    
    @staticmethod
    def filter_by_assembly(sources: List[Source], assembly: str) -> List[Source]:
        """
        Filter sources by assembly.
        
        Args:
            sources: List of sources to filter
            assembly: Assembly version to match
            
        Returns:
            List of matching sources
        """
        return [source for source in sources if source.assembly == assembly]


# Convenience functions for common use cases
async def select_single_database(
    assembly: Optional[str] = None,
    prompt: str = "Select a database:"
) -> Optional[Source]:
    """
    Convenience function for single database selection.
    
    Args:
        assembly: Optional assembly filter
        prompt: Selection prompt
        
    Returns:
        Selected Source object or None
    """
    sources = await DatabaseSelector.get_available_sources(assembly)
    if not sources:
        return None
    return DatabaseSelector.interactive_single_selection(sources, prompt)


async def select_multiple_databases(
    assembly: Optional[str] = None,
    prompt: str = "Select databases (use space to select/deselect):"
) -> List[Source]:
    """
    Convenience function for multiple database selection.
    
    Args:
        assembly: Optional assembly filter
        prompt: Selection prompt
        
    Returns:
        List of selected Source objects
    """
    sources = await DatabaseSelector.get_available_sources(assembly)
    if not sources:
        return []
    return DatabaseSelector.interactive_multi_selection(sources, prompt)


async def resolve_databases(
    database_names: Optional[List[str]] = None,
    assembly: Optional[str] = None,
    interactive: bool = True
) -> List[Source]:
    """
    Resolve database selection from names or interactive selection.
    
    This function provides a unified way to handle database selection:
    - If database_names provided: filter and return matching databases
    - If no database_names and interactive=True: prompt user for selection
    - If no database_names and interactive=False: return all available databases
    
    Args:
        database_names: Optional list of database names to filter by
        assembly: Optional assembly filter
        interactive: Whether to prompt for interactive selection
        
    Returns:
        List of resolved Source objects
    """
    # Get available sources
    sources = await DatabaseSelector.get_available_sources(assembly)
    
    if not sources:
        return []
    
    # If specific database names provided, filter by them
    if database_names:
        return DatabaseSelector.filter_by_names(sources, database_names)
    
    # If interactive mode, prompt user for selection
    if interactive:
        return DatabaseSelector.interactive_multi_selection(
            sources, 
            "Select databases (use space to select/deselect):"
        )
    
    # Otherwise, return all available sources
    return sources
