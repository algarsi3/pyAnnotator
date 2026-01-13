"""
Processor configuration and presets.

This module defines which processors should be applied at different stages
of the annotation pipeline.
"""

from typing import List

from .BaseProcessor import BaseProcessor
from .ChromosomePrefixRemover import ChromosomePrefixRemover
from .utils import is_processors_enabled


# Processor presets for common use cases
PRESETS = {
    "minimal": {
        "variant_file": [ChromosomePrefixRemover()],
        "database": [ChromosomePrefixRemover()],
        "annotation": [],
    },
    "standard": {
        "variant_file": [
            ChromosomePrefixRemover(),
            # Add standard processors
        ],
        "database": [
            ChromosomePrefixRemover(),
        ],
        "annotation": [],
    },
    "none": {
        "variant_file": [],
        "database": [],
        "annotation": [],
    },
}



def get_processors_for_stage(stage: str, preset: str = "minimal") -> List[BaseProcessor]:
    """
    Get processors for a specific stage using a preset.
    
    Args:
        stage: One of 'variant_file', 'database', 'annotation'
        preset: Preset name ('minimal', 'standard', 'none')
    
    Returns:
        List of processor instances
    """

    if not is_processors_enabled():
        return []

    if preset not in PRESETS:
        raise ValueError(f"Unknown preset: {preset}. Available: {list(PRESETS.keys())}")
    
    if stage not in PRESETS[preset]:
        raise ValueError(f"Unknown stage: {stage}. Available: {list(PRESETS[preset].keys())}")
    
    return PRESETS[preset][stage]


# Convenience functions for each stage
def get_variant_file_processors(preset: str = "minimal") -> List[BaseProcessor]:
    """
    Get processors to apply when loading variant files.
    
    This is called once per variant file during indexing.
    Processors here standardize the variant data before storage.
    
    Args:
        preset: Preset name ('minimal', 'standard', 'none')
    
    Returns:
        List of processor instances to apply
    """
    return get_processors_for_stage("variant_file", preset=preset)


def get_database_processors(preset: str = "minimal") -> List[BaseProcessor]:
    """
    Get processors to apply when loading database sources.
    
    This is called once per database during registration.
    Processors here standardize the database data before storage.
    
    Args:
        preset: Preset name ('minimal', 'standard', 'none')
    
    Returns:
        List of processor instances to apply
    """
    return get_processors_for_stage("database", preset=preset)


def get_annotation_processors(preset: str = "minimal") -> List[BaseProcessor]:
    """
    Get processors to apply during annotation (after joins).
    
    This is called on every annotation run.
    Processors here format the final output.
    
    Args:
        preset: Preset name ('minimal', 'standard', 'none')
    
    Returns:
        List of processor instances to apply
    """
    return get_processors_for_stage("annotation", preset=preset)
