#!/bin/bash

# PyAnnotator Setup Script
# A comprehensive setup script for the PyAnnotator genomic variant annotation tool

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Project configuration
PROJECT_NAME="pyannotator"
PYTHON_VERSION="3.11"
ENV_NAME="pyannotator"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "\n${BLUE}================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}================================${NC}\n"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if conda environment exists
conda_env_exists() {
    conda env list | grep -q "^$1 "
}

# Function to detect OS
detect_os() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        echo "linux"
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        echo "macos"
    elif [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "cygwin" ]]; then
        echo "windows"
    else
        echo "unknown"
    fi
}

# Main setup function
main() {
    print_header "🧬 PyAnnotator Setup Script"
    
    print_status "Starting PyAnnotator setup process..."
    print_status "This script will install and configure PyAnnotator for genomic variant annotation."
    
    # Get current directory and move to project root
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
    cd "$PROJECT_ROOT"
    
    print_status "Script directory: $SCRIPT_DIR"
    print_status "Working directory: $PROJECT_ROOT"
    
    # Step 1: Check system requirements
    check_system_requirements
    
    # Step 2: Setup conda environment
    setup_conda_environment
    
    # Step 3: Install Python dependencies
    install_python_dependencies
    
    # Step 4: Install system dependencies
    install_system_dependencies
    
    # Step 5: Setup Prisma database
    setup_prisma_database
    
    # Step 6: Create directory structure
    create_directory_structure
    
    # Step 7: Final verification
    verify_installation
    
    print_success "✅ PyAnnotator setup completed successfully!"
    print_post_installation_instructions
}

# Check system requirements
check_system_requirements() {
    print_header "🔍 Checking System Requirements"
    
    local os_type=$(detect_os)
    print_status "Detected OS: $os_type"
    
    # Check for conda/miniconda
    if command_exists conda; then
        print_success "✅ Conda found: $(conda --version)"
    else
        print_error "❌ Conda not found. Please install Miniconda or Anaconda first."
        print_status "Download from: https://docs.conda.io/en/latest/miniconda.html"
        exit 1
    fi
    
    # Check for git
    if command_exists git; then
        print_success "✅ Git found: $(git --version)"
    else
        print_warning "⚠️  Git not found. Some features may not work properly."
    fi
    
    # Check for Python
    if command_exists python; then
        print_success "✅ Python found: $(python --version)"
    else
        print_status "Python will be installed via conda environment"
    fi
}

# Setup conda environment
setup_conda_environment() {
    print_header "🐍 Setting up Conda Environment"
    
    # Check if environment already exists
    if conda_env_exists "$ENV_NAME"; then
        print_warning "⚠️  Environment '$ENV_NAME' already exists."
        read -p "Do you want to remove and recreate it? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            print_status "Removing existing environment..."
            conda env remove -n "$ENV_NAME" -y
        else
            print_status "Using existing environment..."
            return 0
        fi
    fi
    
    print_status "Creating conda environment '$ENV_NAME' with Python $PYTHON_VERSION..."
    conda create -n "$ENV_NAME" python="$PYTHON_VERSION" -y
    
    print_success "✅ Conda environment created successfully"
}

# Install Python dependencies
install_python_dependencies() {
    print_header "📦 Installing Python Dependencies"
    
    print_status "Activating conda environment..."
    source "$(conda info --base)/etc/profile.d/conda.sh"
    conda activate "$ENV_NAME"
    
    # Upgrade pip
    print_status "Upgrading pip..."
    pip install --upgrade pip
    
    # Install dependencies from requirements.txt
    if [[ -f "requirements.txt" ]]; then
        print_status "Installing dependencies from requirements.txt..."
        pip install -r requirements.txt
        print_success "✅ Python dependencies installed successfully"
    else
        print_error "❌ requirements.txt not found!"
        exit 1
    fi
    
    # Install additional bioinformatics dependencies via conda
    print_status "Installing bioinformatics dependencies via conda..."
    conda install -c conda-forge -c bioconda bcftools -y
    
    print_success "✅ All Python dependencies installed"
}

# Install system dependencies
install_system_dependencies() {
    print_header "🔧 Installing System Dependencies"
    
    local os_type=$(detect_os)
    
    case $os_type in
        "linux")
            install_linux_dependencies
            ;;
        "macos")
            install_macos_dependencies
            ;;
        "windows")
            install_windows_dependencies
            ;;
        *)
            print_warning "⚠️  Unknown OS. Manual installation of system dependencies may be required."
            ;;
    esac
}

install_linux_dependencies() {
    print_status "Installing Linux system dependencies..."
    
    # Check for package managers and install bcftools if not already installed
    if command_exists apt-get; then
        if ! command_exists bcftools; then
            print_status "Installing bcftools via apt-get..."
            sudo apt-get update
            sudo apt-get install -y bcftools
        fi
    elif command_exists yum; then
        if ! command_exists bcftools; then
            print_status "Installing bcftools via yum..."
            sudo yum install -y bcftools
        fi
    elif command_exists pacman; then
        if ! command_exists bcftools; then
            print_status "Installing bcftools via pacman..."
            sudo pacman -S --noconfirm bcftools
        fi
    else
        print_warning "⚠️  No recognized package manager found. bcftools will be installed via conda."
    fi
    
    print_success "✅ Linux system dependencies installed"
}

install_macos_dependencies() {
    print_status "Installing macOS system dependencies..."
    
    # Check for Homebrew
    if command_exists brew; then
        if ! command_exists bcftools; then
            print_status "Installing bcftools via Homebrew..."
            brew install bcftools
        fi
    else
        print_warning "⚠️  Homebrew not found. bcftools will be installed via conda."
    fi
    
    print_success "✅ macOS system dependencies installed"
}

install_windows_dependencies() {
    print_status "Windows detected..."
    print_warning "⚠️  bcftools installation on Windows requires additional setup."
    print_status "bcftools will be installed via conda (recommended for Windows)."
    
    # bcftools will be handled by conda installation above
    print_success "✅ Windows system dependencies configured"
}

# Setup Prisma database
setup_prisma_database() {
    print_header "🗄️  Setting up Prisma Database"
    
    # Ensure conda environment is activated
    source "$(conda info --base)/etc/profile.d/conda.sh"
    conda activate "$ENV_NAME"
    
    # Check if prisma directory exists
    if [[ ! -d "prisma" ]]; then
        print_error "❌ Prisma directory not found!"
        exit 1
    fi
    
    print_status "Generating Prisma client..."
    # cd prisma
    
    # Generate Prisma client
    # python -m prisma generate
    prisma generate
    
    print_status "Setting up database schema..."
    # Create the database file if it doesn't exist
    if [[ ! -f "database.db" ]]; then
        touch database.db
        print_status "Created SQLite database file"
    fi
    
    # Push schema to database
    # python -m prisma db push
    prisma db push
    
    # cd ..
    print_success "✅ Prisma database setup completed"
}

# Create directory structure
create_directory_structure() {
    print_header "📁 Creating Directory Structure"
    
    # Ensure conda environment is activated
    source "$(conda info --base)/etc/profile.d/conda.sh"
    conda activate "$ENV_NAME"
    
    print_status "Creating required directories..."
    
    # Run Python script to create directories
    python -c "
from src.config import config
dirs = config.create_directories()
print('Created directories:')
for name, path in dirs.items():
    print(f'  - {name}: {path}')
"
    
    print_success "✅ Directory structure created"
}

# Verify installation
verify_installation() {
    print_header "🔍 Verifying Installation"
    
    # Ensure conda environment is activated
    source "$(conda info --base)/etc/profile.d/conda.sh"
    conda activate "$ENV_NAME"
    
    # Test Python imports
    print_status "Testing Python imports..."
    python -c "
import sys
print(f'Python version: {sys.version}')

# Test key imports
try:
    import pandas as pd
    print('✅ pandas imported successfully')
except ImportError as e:
    print(f'❌ pandas import failed: {e}')

try:
    import typer
    print('✅ typer imported successfully')
except ImportError as e:
    print(f'❌ typer import failed: {e}')

try:
    import inquirer
    print('✅ inquirer imported successfully')
except ImportError as e:
    print(f'❌ inquirer import failed: {e}')

try:
    from prisma import Prisma
    print('✅ prisma imported successfully')
except ImportError as e:
    print(f'❌ prisma import failed: {e}')

try:
    import pyarrow
    print('✅ pyarrow imported successfully')
except ImportError as e:
    print(f'❌ pyarrow import failed: {e}')
"
    
    # Test bcftools
    print_status "Testing bcftools..."
    if command_exists bcftools; then
        bcftools --version | head -1
        print_success "✅ bcftools is available"
    else
        print_error "❌ bcftools not found in PATH"
    fi
    
    # Test main application
    print_status "Testing main application..."
    if python pyannotator.py --help >/dev/null 2>&1; then
        print_success "✅ PyAnnotator CLI is working"
    else
        print_error "❌ PyAnnotator CLI test failed"
    fi
    
    print_success "✅ Installation verification completed"
}

# Print post-installation instructions
print_post_installation_instructions() {
    print_header "🚀 Getting Started"
    
    echo -e "PyAnnotator has been successfully installed! Here's how to get started:\n"
    
    echo -e "${GREEN}1. Activate the environment:${NC}"
    echo -e "   conda activate $ENV_NAME\n"
    
    echo -e "${GREEN}2. Test the installation:${NC}"
    echo -e "   python pyannotator.py --help\n"
    
    echo -e "${GREEN}3. Load your first database:${NC}"
    echo -e "   python pyannotator.py load-database your_file.csv --name \"My Database\" --assembly GRCh38.105\n"
    
    echo -e "${GREEN}4. List available databases:${NC}"
    echo -e "   python pyannotator.py list-databases\n"
    
    echo -e "${GREEN}5. View detailed documentation:${NC}"
    echo -e "   - Commands: docs/COMMANDS.md"
    echo -e "   - Database: docs/DATABASE.md"
    echo -e "   - README: README.md\n"
    
    echo -e "${YELLOW}Important notes:${NC}"
    echo -e "   - Always activate the conda environment before using PyAnnotator"
    echo -e "   - Supported file formats: VCF, CSV, TSV, Parquet"
    echo -e "   - Supported assemblies: GRCh37.75, GRCh38.105"
    echo -e "   - Data will be stored in: data/"
    echo -e "   - Database files will be stored in: data/databases/\n"
    
    print_success "Happy annotating! 🧬"
}

# Error handling
handle_error() {
    print_error "❌ Setup failed at step: $1"
    print_error "Please check the error messages above and try again."
    exit 1
}

# Trap errors
trap 'handle_error "Unknown step"' ERR

# Run main function
main "$@"
