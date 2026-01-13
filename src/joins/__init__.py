# Import all join classes
import os
import importlib
from pathlib import Path
from .BaseJoin import BaseJoin

def _import_all_join_modules():
    """Dynamically import all Python modules in the joins directory."""
    current_dir = Path(__file__).parent
    
    for file_path in current_dir.glob("*.py"):
        # Skip __init__.py and BaseJoin.py (already imported)
        if file_path.name in ["__init__.py", "BaseJoin.py"]:
            continue
            
        module_name = file_path.stem
        try:
            # Import the module relative to this package
            importlib.import_module(f".{module_name}", package=__name__)
        except ImportError as e:
            print(f"Warning: Could not import {module_name}: {e}")

def _build_join_registry():
    """Build the join registry automatically from BaseJoin subclasses."""
    # First, import all join modules to ensure all subclasses are loaded
    _import_all_join_modules()
    
    registry = {}
    
    # Get all subclasses of BaseJoin
    def get_all_subclasses(cls):
        subclasses = set(cls.__subclasses__())
        for subclass in list(subclasses):
            subclasses.update(get_all_subclasses(subclass))
        return subclasses
    
    # Find concrete (non-abstract) subclasses
    all_subclasses = get_all_subclasses(BaseJoin)
    concrete_subclasses = [
        subclass for subclass in all_subclasses 
        if not getattr(subclass, '__abstractmethods__', None)
    ]
    
    # Build registry using get_join_type() method
    for subclass in concrete_subclasses:
        join_type = subclass.get_join_type().lower()
        registry[join_type] = subclass
    
    return registry

# Automatically build the registry
JOIN_REGISTRY = _build_join_registry()

def get_join_class(join_type: str):
    """Get a join class by its type.
    
    Args:
        join_type: The type of join (case-insensitive)
        
    Returns:
        The join class for the specified type
        
    Raises:
        KeyError: If join type is not found
    """
    join_type_lower = join_type.lower()
    if join_type_lower not in JOIN_REGISTRY:
        available = list(JOIN_REGISTRY.keys())
        raise KeyError(f"Join type '{join_type}' not found. Available: {available}")
    
    return JOIN_REGISTRY[join_type_lower]

def get_available_join_types():
    """Get all available join types.
    
    Returns:
        List of available join type names
    """
    return list(sorted(JOIN_REGISTRY.keys()))
