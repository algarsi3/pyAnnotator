"""
PyAnnotator Configuration Management

This module provides centralized configuration management for the PyAnnotator project.
It automatically loads environment variables from .env files and provides easy access
to configuration values with proper type conversion and default values.

Usage:
    from src.config import config
    
    # Access configuration values
    database_url = config.DATABASE_URL
    snpeff_path = config.SNPEFF_PATH
    
    # Check if running in development mode
    if config.DEBUG:
        print("Debug mode enabled")
"""

import os
import logging
from pathlib import Path
from typing import Optional, Union
from dotenv import load_dotenv

# Set up logger for this module
logger = logging.getLogger(__name__)


class Config:
    """
    Centralized configuration class that manages all environment variables
    and configuration settings for PyAnnotator.
    """
    
    def __init__(self):
        """Initialize configuration by loading environment variables."""
        self._load_environment()
        self._setup_paths()
    
    def _load_environment(self):
        """Load environment variables from .env file if it exists."""
        # Get the project root directory (parent of src)
        project_root = Path(__file__).parent.parent
        env_file = project_root / '.env'
        
        # Load .env file if it exists
        if env_file.exists():
            load_dotenv(env_file)
            logger.info(f"Loaded environment from: {env_file}")
        else:
            logger.debug(f"No .env file found at: {env_file}")
            logger.debug("Copy .env.example to .env and configure as needed")
    
    def _setup_paths(self):
        """Setup and validate important paths."""
        self.PROJECT_ROOT = Path(__file__).parent.parent
        self.DATA_DIR = self.PROJECT_ROOT / "data"
        self.DATABASES_DIR = self.DATA_DIR / "databases"
        self.VARIANT_FILES_DIR = self.DATA_DIR / "variant_files"
        self.ANNOTATION_FILES_DIR = self.DATA_DIR / "annotation_files"
        self.PRISMA_DIR = self.PROJECT_ROOT / "prisma"
    
    # Database Configuration
    @property
    def DATABASE_URL(self) -> str:
        """Get database URL with default fallback."""
        return os.getenv("DATABASE_URL", "file:database.db")
    
    @property
    def PRISMA_SCHEMA_PATH(self) -> str:
        """Get Prisma schema path."""
        default_path = str(self.PRISMA_DIR / "schema.prisma")
        return os.getenv("PRISMA_SCHEMA_PATH", default_path)
    
    @property
    def PRISMA_CLIENT_PATH(self) -> str:
        """Get Prisma client path."""
        return os.getenv("PRISMA_CLIENT_PATH", str(self.PRISMA_DIR))
    
    # SnpEff Configuration
    @property
    def SNPEFF_PATH(self) -> Optional[str]:
        """Get SnpEff executable path."""
        path = os.getenv("SNPEFF_PATH")
        if not path:
            path = str(self.PROJECT_ROOT / "snpeff" / "snpEff.jar")
        if not Path(path).exists():
            logger.warning(f"SnpEff path does not exist: {path}")
        return path
    
    @property
    def SNPEFF_MAX_MEM(self) -> int:
        """
        Get maximum memory allocation for SnpEff in GB.
        
        Returns:
            int: Memory in GB, default is 8GB.
        """
        return int(os.getenv("SNPEFF_MAX_MEM", 8))
    
    @property
    def CLOSE_DISTANCE(self) -> float:
        """
        Get the close distance threshold for spatial joins.
        
        Returns:
            float: Close distance for spatial joins, default is 200.0.
        """
        return float(os.getenv("CLOSE_DISTANCE", 200.0))
    
    # Processing Configuration
    @property
    def TRANSCRIPT_BULK_CHUNK_SIZE(self) -> int:
        """Get chunk size for transcript bulk operations."""
        return int(os.getenv("TRANSCRIPT_BULK_CHUNK_SIZE", 1000))
    
    @property
    def TRANSCRIPT_BULK_THRESHOLD(self) -> int:
        """Get threshold for transcript bulk operations."""
        return int(os.getenv("TRANSCRIPT_BULK_THRESHOLD", 1000))
    
    @property
    def ARROW_BATCH_SIZE(self) -> int:
        """Get batch size for Arrow operations."""
        return int(os.getenv("ARROW_BATCH_SIZE", 1000))
    
    @property
    def VCF_ARROW_BATCH_SIZE(self) -> int:
        """
        Get batch size for VCF Arrow streaming operations in MB.
        
        Returns:
            int: Batch size in MB, default is 1000MB.
        """
        return int(os.getenv("VCF_ARROW_BATCH_SIZE", 1000))

    @property
    def VCF_DEFAULT_FIELDS(self) -> list[str]:
        """Get default VCF fields for processing."""
        from . import definitions
        default_fields = definitions.VCF_DEFAULT_FIELDS.copy()
        return default_fields

    # File Format Configuration
    @property
    def DEFAULT_CSV_SEPARATOR(self) -> str:
        """Get default CSV separator."""
        return os.getenv("DEFAULT_CSV_SEPARATOR", ",")
    
    @property
    def DEFAULT_TSV_SEPARATOR(self) -> str:
        """Get default TSV separator."""
        return os.getenv("DEFAULT_TSV_SEPARATOR", "\t")
    
    
    # Utility Methods
    def get(self, key: str, default: Union[str, int, bool, None] = None) -> Union[str, int, bool, None]:
        """
        Get environment variable with optional type conversion.
        
        Args:
            key: Environment variable name
            default: Default value if not found
            
        Returns:
            Environment variable value or default
        """
        value = os.getenv(key, default)
        
        # Type conversion based on default value type
        if isinstance(default, bool):
            return str(value).lower() in ("true", "1", "yes", "on")
        elif isinstance(default, int):
            try:
                return int(value)
            except (ValueError, TypeError):
                return default
        
        return value
    
    def set(self, key: str, value: Union[str, int, bool]) -> None:
        """
        Set environment variable.
        
        Args:
            key: Environment variable name
            value: Value to set
        """
        os.environ[key] = str(value)
    
    def is_configured(self) -> bool:
        """Check if basic configuration is present."""
        required_vars = ["DATABASE_URL"]
        return all(os.getenv(var) for var in required_vars)
    
    def create_directories(self) -> dict[str, Path]:
        """
        Create necessary directories if they don't exist.
        
        Returns:
            Dictionary of created directories
        """
        directories = {
            "data": self.DATA_DIR,
            "databases": self.DATABASES_DIR,
            "variant_files": self.VARIANT_FILES_DIR,
            "annotation_files": self.ANNOTATION_FILES_DIR
        }
        
        for name, path in directories.items():
            path.mkdir(parents=True, exist_ok=True)
        
        return directories


# Global configuration instance
config = Config()

# Convenience functions for backward compatibility
def load_config() -> Config:
    """
    Load and return configuration instance.
    
    Returns:
        Config instance
    """
    return config

def get_config() -> Config:
    """
    Get current configuration instance.
    
    Returns:
        Config instance
    """
    return config
