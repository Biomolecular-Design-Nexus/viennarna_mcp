# ViennaRNA MCP Examples

This directory contains example scripts and demo data for the ViennaRNA MCP tool.

## Use Case Scripts

| Script | Description | Example Command |
|--------|-------------|-----------------|
| `use_case_1_mfe_prediction.py` | RNA secondary structure prediction (MFE) | `python use_case_1_mfe_prediction.py --sequence "GAGUAGUGGAACCAGGCUAUGUUUGUGACUCGCAGACUAACA"` |
| `use_case_2_partition_function.py` | Partition function calculation | `python use_case_2_partition_function.py --input data/simple_rna.seq` |
| `use_case_3_suboptimal_structures.py` | Suboptimal structure generation | `python use_case_3_suboptimal_structures.py --sequence "GGGGAAAACCCC" --energy-range 5.0` |
| `use_case_4_consensus_structure.py` | Consensus structure prediction | `python use_case_4_consensus_structure.py --alignment data/demo_alignment.fa` |
| `use_case_5_structure_comparison.py` | Structure comparison and distance metrics | `python use_case_5_structure_comparison.py --file1 data/structure1.db --file2 data/structure2.db` |
| `use_case_6_boltzmann_sampling.py` | Boltzmann sampling of structures | `python use_case_6_boltzmann_sampling.py --input data/simple_rna.seq --num-samples 50` |

## Demo Data Files

### RNA Sequences
- `simple_rna.seq` - Simple RNA sequence for basic testing
- `rnafold.seq` - ViennaRNA test data: **3 sequences** (100/500/1000 nt), one per line.
  Single-sequence tools reject it -- use `simple_rna.seq` for those.
- `rnafold.gquad.fa` - G-quadruplex forming sequences: **multi-record FASTA** (20 records).
- `rnacofold.small.seq` - Small sequences for cofold testing: **50 sequences** (151 nt each).

> `read_sequence_file()` accepts exactly one sequence per file: a single FASTA
> record (its sequence may wrap over several lines) or a single plain-text line.
> Multi-sequence files raise `ValueError` instead of being silently concatenated.

### RNA Alignments
- `demo_alignment.fa` - Simple 3-sequence alignment (FASTA format)
- `alignment_fasta.fa` - Multi-sequence alignment (FASTA format)
- `alignment_clustal.aln` - Clustal alignment format
- `alignment_stockholm.stk` - Stockholm alignment format
- `alignment_maf.maf` - MAF alignment format
- `adam10_5utr.aln`, `bcl-2_5utr.aln`, `ebag9_5utr.aln` - UTR alignments

### RNA Structures
- `structure1.db` - Example structure in dot-bracket notation: `((....))`
- `structure2.db` - Example structure in dot-bracket notation: `((....))`

## Quick Start Examples

### 1. Basic MFE Prediction
```bash
python use_case_1_mfe_prediction.py --sequence "GAGUAGUGGAACCAGGCUAUGUUUGUGACUCGCAGACUAACA"
```

### 2. Partition Function Analysis
```bash
python use_case_2_partition_function.py --input data/simple_rna.seq --verbose
```

### 3. Suboptimal Structures
```bash
python use_case_3_suboptimal_structures.py --sequence "GGGGAAAACCCC" --energy-range 3.0 --format table
```

### 4. Consensus Structure from Alignment
```bash
python use_case_4_consensus_structure.py --alignment data/demo_alignment.fa --show-individual
```

### 5. Structure Comparison
```bash
python use_case_5_structure_comparison.py --struct1 "(((..)))" --struct2 "((....))" --show-details
```

### 6. Boltzmann Sampling
```bash
python use_case_6_boltzmann_sampling.py --input data/simple_rna.seq --num-samples 100 --show-diversity
```

## Features Covered

Our use cases cover all the main ViennaRNA features matching the MCP filter:

✅ **RNA secondary structure prediction** - Use Case 1 (MFE prediction)
✅ **Minimum free energy calculation** - Use Case 1 (MFE prediction)
✅ **Partition function calculation** - Use Case 2 (Partition function)
✅ **RNA structure comparison** - Use Case 5 (Structure comparison)
✅ **Consensus structure prediction** - Use Case 4 (Consensus structure)

Additional features:
- Suboptimal structure enumeration (Use Case 3)
- Boltzmann sampling from thermodynamic ensemble (Use Case 6)

## Environment Requirements

All scripts require:
- Python 3.12+
- ViennaRNA 2.6.4+
- Standard library modules: argparse, sys, pathlib, collections, etc.

Run scripts in the MCP conda environment:
```bash
mamba activate ./env
python examples/use_case_1_mfe_prediction.py --help
```