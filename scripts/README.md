# PyAnnotator Scripts

This directory contains utility scripts for PyAnnotator setup and maintenance.

## Setup Scripts

### `setup.sh` - Conda-based Setup (Recommended)
Comprehensive setup script that uses conda environments for dependency management.

**Features:**
- Creates conda environment with Python 3.9
- Installs all Python dependencies via pip
- Installs bcftools via conda (bioconda channel)
- Sets up Prisma database
- Creates required directory structure
- Comprehensive platform support (Linux, macOS, Windows)
- Detailed error handling and user feedback

**Usage:**
```bash
./scripts/setup.sh
```

### `setup-pip.sh` - pip-based Setup (Lightweight)
Simplified setup script using Python virtual environments.

**Features:**
- Creates Python virtual environment
- Installs Python dependencies via pip
- Attempts to install bcftools via system package managers
- Sets up Prisma database
- Creates required directory structure
- Lightweight alternative to conda setup

**Usage:**
```bash
./scripts/setup-pip.sh
```

## Prerequisites

Both scripts require:
- Python 3.9 or higher
- pip (Python package installer)
- Internet connection for downloading dependencies

Additional requirements:
- **For setup.sh**: Conda or Miniconda installed
- **For setup-pip.sh**: System package manager (apt, yum, brew) for bcftools installation