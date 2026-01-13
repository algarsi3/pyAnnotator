# PyAnnotator Makefile
# Convenience commands for PyAnnotator development and usage

.PHONY: help setup clean test install-deps activate docs run-tests

# Default target
help:
	@echo "PyAnnotator - Genomic Variant Annotation Tool"
	@echo ""
	@echo "Available commands:"
	@echo "  setup          - Run conda-based setup (recommended)"
	@echo "  install-deps   - Install Python dependencies only"
	@echo "  clean          - Clean temporary files and caches"
	@echo "  test           - Run basic functionality tests"
	@echo "  docs           - View documentation"
	@echo "  activate-conda - Show conda activation command"
	@echo ""
	@echo "Usage examples:"
	@echo "  make setup                   # Full conda setup"
	@echo "  make test                    # Test installation"
	@echo ""
	@echo "Direct script usage:"
	@echo "  ./scripts/setup.sh           # Run conda setup directly"
	@echo ""

# Setup commands
setup:
	@echo "🧬 Running conda-based setup..."
	./scripts/setup.sh

# Install dependencies only (assumes environment is activated)
install-deps:
	@echo "📦 Installing Python dependencies..."
	pip install --upgrade pip
	pip install -r requirements.txt

# Clean temporary files
clean:
	@echo "🧹 Cleaning temporary files..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name ".coverage" -delete 2>/dev/null || true
	@echo "✅ Cleaned temporary files"

# Test installation
test:
	@echo "🔍 Testing PyAnnotator installation..."
	@echo "Checking Python imports..."
	@python -c "import pandas, typer, inquirer, prisma, pyarrow; print('✅ All imports successful')" || echo "❌ Import test failed"
	@echo "Checking bcftools..."
	@which bcftools >/dev/null && echo "✅ bcftools found" || echo "⚠️  bcftools not found"
	@echo "Checking CLI..."
	@python pyannotator.py --help >/dev/null 2>&1 && echo "✅ CLI working" || echo "❌ CLI test failed"
	@echo "Checking database..."
	@python pyannotator.py list-databases >/dev/null 2>&1 && echo "✅ Database accessible" || echo "❌ Database test failed"

# Documentation
docs:
	@echo "📚 PyAnnotator Documentation:"
	@echo ""
	@echo "Setup Guide:      docs/SETUP.md"
	@echo "Commands:         docs/COMMANDS.md" 
	@echo "Database:         docs/DATABASE.md"
	@echo "Main README:      README.md"
	@echo ""
	@echo "Quick start:"
	@echo "  1. Run: make setup (or ./scripts/setup.sh)"
	@echo "  2. Activate environment (see activate-conda)"
	@echo "  3. Load database: python pyannotator.py load-database your_file.csv"

# Environment activation helpers
activate-conda:
	@echo "To activate conda environment, run:"
	@echo "  conda activate pyannotator"

# Development commands
dev-install:
	@echo "🔧 Installing development dependencies..."
	pip install -e .
	pip install pytest pytest-cov black flake8 mypy

format:
	@echo "🎨 Formatting code with black..."
	black src/ pyannotator.py

lint:
	@echo "🔍 Linting code with flake8..."
	flake8 src/ pyannotator.py --max-line-length=120

type-check:
	@echo "🔍 Type checking with mypy..."
	mypy src/ pyannotator.py --ignore-missing-imports

run-tests:
	@echo "🧪 Running pytest..."
	pytest tests/ -v

# Database management
db-reset:
	@echo "🗄️  Resetting database..."
	@echo "⚠️  This will delete all database sources!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		python pyannotator.py delete-all-databases; \
	else \
		echo "Cancelled"; \
	fi

db-status:
	@echo "🗄️  Database status:"
	@python pyannotator.py list-databases

# Information commands
version:
	@echo "PyAnnotator Version Information:"
	@python --version
	@pip show pandas typer inquirer prisma 2>/dev/null | grep -E "Name|Version" || echo "Some packages not installed"

system-info:
	@echo "System Information:"
	@echo "OS: $$(uname -s) $$(uname -r)"
	@echo "Python: $$(python --version)"
	@echo "Conda: $$(conda --version 2>/dev/null || echo 'Not installed')"
	@echo "bcftools: $$(bcftools --version 2>/dev/null | head -1 || echo 'Not installed')"
	@echo "Working directory: $$(pwd)"
