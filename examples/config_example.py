#!/usr/bin/env python3
"""
Example script demonstrating the PyAnnotator configuration system.

This shows how easy it is to use configuration throughout your application
without having to call load_dotenv() or manage environment variables manually.
"""

import sys
from pathlib import Path
# Add the src directory to the path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import config

def main():
    print("🚀 PyAnnotator Configuration Example")
    print("=" * 50)
    
    # Configuration is automatically loaded when imported
    # No need to call load_dotenv() or manage environment variables manually
    
    # Access configuration values directly
    print(f"Database URL: {config.DATABASE_URL}")
    print(f"Environment: {config.ENVIRONMENT}")
    print(f"Debug Mode: {config.DEBUG}")
    print(f"Log Level: {config.LOG_LEVEL}")
    print(f"Max Workers: {config.MAX_WORKERS}")
    print(f"Chunk Size: {config.CHUNK_SIZE}")
    
    # Path configuration
    print(f"\nProject Paths:")
    print(f"  Root: {config.PROJECT_ROOT}")
    print(f"  Data: {config.DATA_DIR}")
    print(f"  Databases: {config.DATABASES_DIR}")
    
    # Conditional behavior based on configuration
    if config.DEBUG:
        print("\n🐛 Debug mode is enabled - additional logging available")
    
    if config.SNPEFF_PATH:
        print(f"\n🧬 SnpEff configured at: {config.SNPEFF_PATH}")
    else:
        print("\n⚠️  SnpEff not configured")
    
    # Create directories if needed
    print("\n📁 Creating directories...")
    created_dirs = config.create_directories()
    for name, path in created_dirs.items():
        print(f"  ✅ {name}: {path}")
    
    # Validate configuration
    print("\n🔍 Validating configuration...")
    errors = config.validate_paths()
    if errors:
        print("❌ Issues found:")
        for error in errors:
            print(f"  - {error}")
    else:
        print("✅ Configuration is valid")
    
    # Dynamic configuration access
    print(f"\n🔧 Dynamic config access:")
    print(f"  Custom setting: {config.get('CUSTOM_SETTING', 'default_value')}")
    print(f"  Numeric setting: {config.get('NUMERIC_SETTING', 42)}")
    print(f"  Boolean setting: {config.get('BOOLEAN_SETTING', True)}")
    
    # Full configuration summary
    print("\n" + "=" * 50)
    config.print_config()

if __name__ == "__main__":
    main()
