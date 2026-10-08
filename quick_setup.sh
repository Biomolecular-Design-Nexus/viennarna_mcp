#!/bin/bash
# Quick setup script for ViennaRNA MCP
# RNA secondary structure prediction and analysis toolkit

set -e
cd "$(dirname "$0")"

echo "Setting up ViennaRNA MCP..."

# Create conda/mamba environment with Python 3.12
(command -v mamba >/dev/null 2>&1 && mamba create -p ./env python=3.12 -y) || \
(command -v conda >/dev/null 2>&1 && conda create -p ./env python=3.12 -y) || \
(echo "Warning: Neither mamba nor conda found, creating venv instead" && python3 -m venv ./env)

# Install ViennaRNA from bioconda (requires conda/mamba).
# NOTE: the bioconda viennarna 2.7.x PyPI/Python-3.12 builds link against
# libgsl.so.25 (GSL 2.5/2.6 ABI) while declaring `gsl >=2.7`, which ships
# libgsl.so.27. The solver therefore installs an ABI-incompatible gsl and
# `import RNA` fails with: libgsl.so.25: cannot open shared object file.
# Pinning gsl=2.6 keeps the ABI matched (resolves viennarna 2.6.4).
(command -v mamba >/dev/null 2>&1 && mamba install -c bioconda viennarna 'gsl=2.6' -p ./env -y) || \
(command -v conda >/dev/null 2>&1 && conda install -c bioconda viennarna 'gsl=2.6' -p ./env -y) || \
echo "Warning: ViennaRNA requires conda/mamba with bioconda channel"

# Verify the ABI-sensitive import actually works (fail fast if it does not)
./env/bin/python -c "import RNA; print('ViennaRNA import OK')" || \
  { echo "ERROR: ViennaRNA Python bindings failed to import (libgsl ABI?)"; exit 1; }

# Install Python dependencies
./env/bin/pip install loguru click pandas numpy tqdm

# Install MCP dependencies
./env/bin/pip install --ignore-installed fastmcp

echo "Setup complete for ViennaRNA MCP!"
echo "To activate: conda activate ./env"
