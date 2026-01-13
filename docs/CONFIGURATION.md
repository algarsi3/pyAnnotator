# PyAnnotator Configuration Management

PyAnnotator uses a centralized configuration system that automatically loads environment variables from `.env` files and provides easy access to configuration values.

## Quick Start

### 1. Setup Environment File
```bash
# Copy the example environment file
cp .env.example .env

# Or use the CLI command
python pyannotator.py config --setup-env
```

### 2. Edit Configuration
Edit the `.env` file with your specific settings:
```bash
# Database Configuration
DATABASE_URL="file:database.db"

# SnpEff Configuration
SNPEFF_PATH="/path/to/snpEff/snpEff.jar"
```

### 3. Use in Your Code
```python
from src.config import config

# Configuration is automatically loaded - no need for load_dotenv()!
print(f"Database: {config.DATABASE_URL}")
print(f"SnpEff: {config.SNPEFF_PATH}")

# Create directories
config.create_directories()
```

## CLI Commands

```bash
# Create necessary directories
python pyannotator.py config --create-dirs

# Setup .env file from example
python pyannotator.py config --setup-env
```

## Available Configuration Options

### Database Settings
- `DATABASE_URL`: SQLite database file path (default: "file:database.db")
- `PRISMA_SCHEMA_PATH`: Path to Prisma schema file (default: ./prisma/schema.prisma)
- `PRISMA_CLIENT_PATH`: Path to Prisma client directory (default: ./prisma)

### External Tools
- `SNPEFF_PATH`: Path to SnpEff executable

## Benefits

### Before (Manual Environment Management)
```python
# Every file that needs environment variables
import os
from dotenv import load_dotenv

load_dotenv()  # Remember to call this everywhere!
database_url = os.getenv("DATABASE_URL", "file:database.db")
```

### After (Centralized Configuration)
```python
# Simple import - configuration automatically loaded
from src.config import config

# Type-safe access with intelligent defaults
database_url = config.DATABASE_URL
```

## Advanced Usage

### Dynamic Configuration
```python
# Get configuration with custom defaults
custom_value = config.get("CUSTOM_SETTING", "default")

# Set configuration at runtime
config.set("RUNTIME_SETTING", "value")
```

### Path Management
```python
# Access pre-configured paths
data_path = config.DATA_DIR
databases_path = config.DATABASES_DIR
project_root = config.PROJECT_ROOT

# Create all necessary directories
created_dirs = config.create_directories()
```

### Validation
```python
# Check if basic configuration is present
if not config.is_configured():
    print("Missing required configuration")
```
