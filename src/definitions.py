"""
This module defines constants used throughout the annotation application.
"""

from enum import Enum

from .config import get_config
from src import config

config = get_config()

# Directory setup
LOCAL_DIRS = config.create_directories()

# ============================================================================
# FILE FORMAT CONSTANTS
# ============================================================================

# File format separators (configurable via environment variables)
CSV_SEPARATOR = config.DEFAULT_CSV_SEPARATOR
TSV_SEPARATOR = config.DEFAULT_TSV_SEPARATOR

# Database join column separator (static constant)
JOIN_COLUMN_SEPARATOR = ","

# UI display separators for CLI choices
SEPARATOR_CHOICES = [
    ("comma (,)", CSV_SEPARATOR),
    ("semicolon (;)", ";"),
    (r"tab (\t)", TSV_SEPARATOR),
]

# ============================================================================
# VCF PROCESSING CONSTANTS
# ============================================================================

# VCF field separators (static constants)
SIFT_VALUES_SEPARATOR = "$"
INTERPRETATION_SEPARATOR = ","
ANN_VALUES_SEPARATOR = "|"
COMPOUND_COLUMN_SEPARATOR = "-"

# Default VCF fields
VCF_DEFAULT_FIELDS = ['CHROM', 'POS', 'REF', 'ALT']

# Attribute data types for VCF processing
ATTRIBUTE_DTYPES = {
    'chrom' : str, # int
    'pos' : int,
    'ref' : str,
    'alt' : str
}

COLUMN_NAME_SEPARATOR = "@"

# ============================================================================
# PROCESSING CONFIGURATION (configurable via environment variables)
# ============================================================================

# Transcript bulk operation constants
TRANSCRIPT_BULK_CHUNK_SIZE = config.TRANSCRIPT_BULK_CHUNK_SIZE
TRANSCRIPT_BULK_THRESHOLD = config.TRANSCRIPT_BULK_THRESHOLD

# Arrow processing batch size
ARROW_BATCH_SIZE = config.ARROW_BATCH_SIZE
VCF_ARROW_BATCH_SIZE = config.VCF_ARROW_BATCH_SIZE

# ============================================================================
# ENUMS AND TYPES
# ============================================================================

class ExtendedEnum(Enum):
    """Extended Enum class with additional utility methods."""
    
    @classmethod
    def list(cls):
        """Return a list of all enum values."""
        return list(map(lambda c: c.value, cls))

class DelphiAssembly(ExtendedEnum):
    """Supported genome assembly versions."""
    GRCh37 = "GRCh37.75"
    GRCh38 = "GRCh38.105"
    # OTHER = None
    # NoneAssembly = None

# class DelphiJoinType(ExtendedEnum):
#     EXACT = "exact"
#     # RANGE = "range"
#     # CLOSE = "close"

# Dynamic join type enum creation based on available join implementations
from .joins import get_available_join_types
JOIN_TYPE_DICT = {join_type.upper(): join_type.lower() for join_type in get_available_join_types()}

DelphiJoinType = ExtendedEnum('DelphiJoinType', JOIN_TYPE_DICT)