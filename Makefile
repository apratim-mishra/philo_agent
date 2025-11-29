# PhiloAgents Makefile
# Common development commands

.PHONY: install run test lint clean help populate

# Python
PYTHON := python3
PIP := pip

# Directories
PROJECT_ROOT := $(shell pwd)
DATA_DIR := $(PROJECT_ROOT)/data

# =============================================================================
# Setup
# =============================================================================

install:
	@echo "Installing dependencies..."
	$(PIP) install -r requirements.txt
	@echo "Done! Create a .env file with your API keys."

dev-install:
	@echo "Installing dev dependencies..."
	$(PIP) install -r requirements.txt
	$(PIP) install black isort mypy pytest pytest-asyncio
	@echo "Done!"

# =============================================================================
# Run Server
# =============================================================================

run:
	@echo "Starting PhiloAgents server..."
	$(PYTHON) tools/run_server.py

run-dev:
	@echo "Starting PhiloAgents server (dev mode with reload)..."
	$(PYTHON) tools/run_server.py --reload

run-debug:
	@echo "Starting PhiloAgents server (debug mode)..."
	$(PYTHON) -m uvicorn philoagents.application.api:app --reload --host 0.0.0.0 --port 8000

# =============================================================================
# Vector DB
# =============================================================================

populate:
	@echo "Populating vector DB for personality: $(PERSONALITY)"
	$(PYTHON) tools/populate_vectordb.py --personality $(PERSONALITY)

populate-all:
	@echo "Populating vector DB for all personalities..."
	$(PYTHON) tools/populate_vectordb.py --all

populate-philosophers:
	@echo "Populating philosophers..."
	$(PYTHON) tools/populate_vectordb.py --category philosophers

populate-modern:
	@echo "Populating modern personalities..."
	$(PYTHON) tools/populate_vectordb.py --category modern

# =============================================================================
# Testing
# =============================================================================

test:
	@echo "Running tests..."
	$(PYTHON) -m pytest tests/ -v

test-cov:
	@echo "Running tests with coverage..."
	$(PYTHON) -m pytest tests/ -v --cov=philoagents --cov-report=html

# =============================================================================
# Linting & Formatting
# =============================================================================

lint:
	@echo "Running linters..."
	$(PYTHON) -m mypy philoagents/ --ignore-missing-imports
	$(PYTHON) -m black philoagents/ --check
	$(PYTHON) -m isort philoagents/ --check

format:
	@echo "Formatting code..."
	$(PYTHON) -m black philoagents/ tools/
	$(PYTHON) -m isort philoagents/ tools/

# =============================================================================
# Cleanup
# =============================================================================

clean:
	@echo "Cleaning up..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf htmlcov/ .coverage 2>/dev/null || true
	@echo "Done!"

# =============================================================================
# Help
# =============================================================================

help:
	@echo ""
	@echo "╔════════════════════════════════════════════════════════════╗"
	@echo "║                    PhiloAgents Makefile                    ║"
	@echo "╚════════════════════════════════════════════════════════════╝"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Setup:"
	@echo "  install           Install Python dependencies"
	@echo "  dev-install       Install dev dependencies (linting, testing)"
	@echo ""
	@echo "Run:"
	@echo "  run               Start the API server"
	@echo "  run-dev           Start with auto-reload"
	@echo "  run-debug         Start with uvicorn debug mode"
	@echo ""
	@echo "Vector DB:"
	@echo "  populate PERSONALITY=id   Populate for one personality"
	@echo "  populate-all              Populate all personalities"
	@echo "  populate-philosophers     Populate philosopher category"
	@echo "  populate-modern           Populate modern category"
	@echo ""
	@echo "Testing:"
	@echo "  test              Run pytest"
	@echo "  test-cov          Run with coverage"
	@echo ""
	@echo "Code Quality:"
	@echo "  lint              Check code style"
	@echo "  format            Auto-format code"
	@echo ""
	@echo "Other:"
	@echo "  clean             Remove cache files"
	@echo "  help              Show this help"
	@echo ""
