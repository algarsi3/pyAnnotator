## Guide

This guide provides comprehensive instructions for setting up PyAnnotator, a Python tool for genomic variant annotation and database management.

## 🚀 Quick Setup (Recommended)

### Option 1: Conda-based Setup (Recommended)
For the most robust setup with all dependencies:

```bash
./setup.sh
```

### Option 2: pip-based Setup (Lightweight)
For a simpler setup using virtual environments:

```bash
./setup-pip.sh
```

## 🔧 Manual Installation

If you prefer to install manually or need to customize the installation:

### Step 1: Environment Setup

#### With Conda:
```bash
# Create and activate conda environment
conda create -n pyannotator python=3.11
conda activate pyannotator

# Install bioinformatics dependencies
conda install -c conda-forge -c bioconda bcftools
```

#### With pip:
```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 2: Install Python Dependencies
```bash
# Upgrade pip
pip install --upgrade pip

# Install project dependencies
pip install -r requirements.txt
```

### Step 3: Setup Database
```bash
# Navigate to prisma directory
cd prisma

# Generate Prisma client
python -m prisma generate

# Initialize database
python -m prisma db push

cd ..
```

### Step 4: Create Directory Structure
```bash
# Run Python to create required directories
python -c "from src.utils.utils import setup_dirs; setup_dirs()"
```

### Step 5: Verify Installation
```bash
# Test the CLI
python pyannotator.py --help

# Test database connection
python pyannotator.py list-databases
```
