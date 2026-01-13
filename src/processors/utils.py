"""
Utility functions for the processors module.
"""

from ..config import get_config


def is_processors_enabled() -> bool:
    """
    Check if processors are enabled.
    
    Returns:
        bool: True if processors are enabled, False otherwise
    
    Configuration:
        Checks DISABLE_PROCESSORS environment variable via config.
        Set to 'true' to disable all processors.
    """
    config = get_config()
    # Use config.get() method with boolean default
    return not config.get("DISABLE_PROCESSORS", False)
