#!/bin/bash
# Quick setup script for ViennaRNA MCP
# RNA secondary structure prediction and analysis toolkit

set -e
cd "$(dirname "$0")"

echo "Setting up ViennaRNA MCP..."

# Create conda/mamba environment with Python 3.12
(command -v mamba >/dev/null 2>&1 && mamba env create -p ./env python=3.12 -y) || \
(command -v conda >/dev/null 2>&1 && conda env create -p ./env python=3.12 -y) || \
(echo "Warning: Neither mamba nor conda found, creating venv instead" && python3 -m venv ./env)

# Install ViennaRNA from bioconda (requires conda/mamba)
(command -v mamba >/dev/null 2>&1 && mamba install -c bioconda viennarna -p ./env -y) || \
(command -v conda >/dev/null 2>&1 && conda install -c bioconda viennarna -p ./env -y) || \
echo "Warning: ViennaRNA requires conda/mamba with bioconda channel"

# Install Python dependencies
./env/bin/pip install loguru click pandas numpy tqdm

# Install MCP dependencies
./env/bin/pip install --ignore-installed fastmcp

echo "Setup complete for ViennaRNA MCP!"
echo "To activate: conda activate ./env"
