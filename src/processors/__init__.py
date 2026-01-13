from .BaseProcessor import BaseProcessor
from .ChromosomePrefixRemover import ChromosomePrefixRemover
from .workflow import apply_processors
from .utils import is_processors_enabled
from .presets import (
    get_variant_file_processors,
    get_database_processors,
    get_annotation_processors,
    get_processors_for_stage,
    PRESETS,
)

__all__ = [
    'BaseProcessor',
    'apply_processors',
    'is_processors_enabled',
    'get_variant_file_processors',
    'get_database_processors',
    'get_annotation_processors',
    'get_processors_for_stage',
    'PRESETS',
    ### Added for easier imports
    'ChromosomePrefixRemover',
    
]
