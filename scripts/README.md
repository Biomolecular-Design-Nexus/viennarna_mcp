# ViennaRNA MCP Scripts

Clean, self-contained scripts extracted from use cases for MCP tool wrapping.

## Design Principles

1. **Minimal Dependencies**: Only essential packages imported
2. **Self-Contained**: Functions inlined where possible
3. **Configurable**: Parameters in config files, not hardcoded
4. **MCP-Ready**: Each script has a main function ready for MCP wrapping

## Scripts

| Script | Description | Repo Dependent | Config |
|--------|-------------|----------------|--------|
| `mfe_prediction.py` | Predict MFE structure | No | `configs/mfe_prediction_config.json` |
| `partition_function.py` | Calculate partition function | No | `configs/partition_function_config.json` |
| `suboptimal_structures.py` | Generate suboptimal structures | No | `configs/suboptimal_structures_config.json` |
| `consensus_structure.py` | Predict consensus structure | No | `configs/consensus_structure_config.json` |
| `structure_comparison.py` | Compare RNA structures | No | `configs/structure_comparison_config.json` |
| `boltzmann_sampling.py` | Sample Boltzmann ensemble | No | `configs/boltzmann_sampling_config.json` |

## Usage

```bash
# Activate environment
mamba activate ./env  # or: conda activate ./env

# Set Python path for shared library
export PYTHONPATH=./scripts:$PYTHONPATH

# Run a script
python scripts/mfe_prediction.py --sequence "GGGAAACCC" --output results/output.txt

# With one of the shipped configs (or your own JSON with the same flat keys)
python scripts/mfe_prediction.py \
  --input examples/data/simple_rna.seq \
  --config configs/mfe_prediction_config.json
```

## Example Commands

```bash
# MFE Structure Prediction
python scripts/mfe_prediction.py --sequence "GAGUAGUGGAACCAGGCUAUGUUUGUGACUCGCAGACUAACA"

# Partition Function Analysis
python scripts/partition_function.py --sequence "GGGAAACCC"

# Suboptimal Structures
python scripts/suboptimal_structures.py --sequence "GGGGAAAACCCC" --energy-range 5.0

# Consensus Structure from Alignment
python scripts/consensus_structure.py --alignment examples/data/demo_alignment.fa

# Structure Comparison
python scripts/structure_comparison.py --structs "((.....)).." ".((...))..." --show-details

# Boltzmann Sampling
python scripts/boltzmann_sampling.py --sequence "GGGAAACCC" --num-samples 50
```

## Shared Library

Common functions are in `scripts/lib/`:
- `io.py`: File loading/saving, sequence validation
- `utils.py`: Structure parsing, formatting utilities

## For MCP Wrapping (Step 6)

Each script exports a main function that can be wrapped. Put the `scripts/`
directory on `sys.path` first (this is exactly what `src/server.py` does) and
import the module by its own name. The scripts use `from lib.io import ...`, so
`from scripts.mfe_prediction import ...` fails with
`ModuleNotFoundError: No module named 'lib'`:

```python
import sys
from pathlib import Path

MCP_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MCP_ROOT / "scripts"))

from mfe_prediction import run_mfe_prediction

# In MCP tool:
@mcp.tool()
def predict_mfe_structure(sequence: str, output_file: str = None):
    # note: the sequence goes in `sequence=`, not `input_data=` (that one is a
    # file path) -- see BUG-F
    return run_mfe_prediction(input_data=None, sequence=sequence,
                              output_file=output_file)
```

## Configuration Files

All scripts support JSON configuration files in `../configs/`:
- External parameter configuration
- No hardcoded values in scripts
- Easy customization for different use cases

## Dependencies

**Essential Only:**
- `RNA` (ViennaRNA Python package)
- `numpy` (for partition function)
- Standard library: `argparse`, `sys`, `pathlib`, `json`, `math`, `collections`

**No Repository Dependencies**: All scripts are completely self-contained.

## Testing Status

✅ **Working**: all six scripts — mfe_prediction, partition_function,
suboptimal_structures, consensus_structure, structure_comparison,
boltzmann_sampling

> `boltzmann_sampling` used to return 0 structures and was marked
> "⚠️ Partial (needs ViennaRNA API adjustment)". That was BUG-J: the fold
> compound did not enable `uniq_ML`, without which stochastic backtracking
> yields nothing. Fixed and verified (`5 unique structures from 30 samples`).

See `../reports/step5_scripts.md` for detailed testing results and usage examples.