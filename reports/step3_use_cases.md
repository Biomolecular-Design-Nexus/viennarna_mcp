# Step 3: Use Cases Report

## Scan Information
- **Scan Date**: 2024-12-24
- **Filter Applied**: RNA secondary structure prediction, minimum free energy calculation, partition function calculation, RNA structure comparison, consensus structure prediction
- **Python Version**: 3.12.12
- **Environment Strategy**: Single environment
- **Repository**: ViennaRNA Package 2.7.1

## Use Cases

### UC-001: RNA Secondary Structure Prediction (MFE)
- **Description**: Predict minimum free energy secondary structure for single RNA sequences
- **Script Path**: `examples/use_case_1_mfe_prediction.py`
- **Complexity**: Simple
- **Priority**: High
- **Environment**: `./env`
- **Source**: `repo/ViennaRNA/examples/Python/helloworld_mfe.py`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| sequence | string | RNA sequence | --sequence, -s |
| input_file | file | FASTA/plain text file | --input, -i |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| structure | string | Dot-bracket notation |
| mfe | float | Minimum free energy (kcal/mol) |
| length | int | Sequence length |

**Example Usage:**
```bash
mamba run -p ./env python examples/use_case_1_mfe_prediction.py --sequence "GAGUAGUGGAACCAGGCUAUGUUUGUGACUCGCAGACUAACA"
```

**Example Data**: `examples/data/simple_rna.seq`

---

### UC-002: Partition Function Calculation
- **Description**: Calculate thermodynamic ensemble properties and base pairing probabilities
- **Script Path**: `examples/use_case_2_partition_function.py`
- **Complexity**: Medium
- **Priority**: High
- **Environment**: `./env`
- **Source**: `repo/ViennaRNA/examples/Python/RNAfold_MEA.py`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| sequence | string | RNA sequence | --sequence, -s |
| input_file | file | FASTA/plain text file | --input, -i |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| partition_function | float | Free energy of ensemble |
| centroid_structure | string | Centroid structure |
| mea_structure | string | MEA structure |
| ensemble_diversity | float | Structural diversity metric |

**Example Usage:**
```bash
mamba run -p ./env python examples/use_case_2_partition_function.py --input examples/data/simple_rna.seq --save-probabilities
```

**Example Data**: `examples/data/simple_rna.seq`

---

### UC-003: Suboptimal Structure Generation
- **Description**: Generate all structures within specified energy range of MFE
- **Script Path**: `examples/use_case_3_suboptimal_structures.py`
- **Complexity**: Medium
- **Priority**: Medium
- **Environment**: `./env`
- **Source**: `repo/ViennaRNA/examples/Python/subopt.py`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| sequence | string | RNA sequence | --sequence, -s |
| energy_range | float | Energy range (kcal/mol) | --energy-range, -e |
| max_structures | int | Maximum structures | --max-structures, -m |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| structures | list | Suboptimal structures |
| energies | list | Structure energies |
| statistics | dict | Diversity statistics |

**Example Usage:**
```bash
mamba run -p ./env python examples/use_case_3_suboptimal_structures.py --sequence "GGGGAAAACCCC" --energy-range 5.0 --format table
```

**Example Data**: Short sequences like "GGGGAAAACCCC"

---

### UC-004: Consensus Structure Prediction
- **Description**: Predict consensus secondary structure from multiple sequence alignments
- **Script Path**: `examples/use_case_4_consensus_structure.py`
- **Complexity**: Complex
- **Priority**: High
- **Environment**: `./env`
- **Source**: `repo/ViennaRNA/examples/Python/helloworld_mfe_comparative.py`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| alignment_file | file | Multiple sequence alignment | --alignment, -a |
| sequences | string | Comma-separated sequences | --sequences, -s |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| consensus_sequence | string | Consensus sequence |
| consensus_structure | string | Consensus structure |
| consensus_energy | float | Consensus energy |
| individual_structures | list | Individual predictions |

**Example Usage:**
```bash
mamba run -p ./env python examples/use_case_4_consensus_structure.py --alignment examples/data/demo_alignment.fa --show-individual
```

**Example Data**: `examples/data/demo_alignment.fa`, `examples/data/alignment_fasta.fa`

---

### UC-005: RNA Structure Comparison
- **Description**: Compare two RNA structures using multiple distance metrics
- **Script Path**: `examples/use_case_5_structure_comparison.py`
- **Complexity**: Medium
- **Priority**: High
- **Environment**: `./env`
- **Source**: Developed from ViennaRNA distance functions

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| struct1 | string | First structure (dot-bracket) | --struct1 |
| struct2 | string | Second structure (dot-bracket) | --struct2 |
| file1, file2 | file | Structure files | --file1, --file2 |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| bp_distance | int | Base pair distance |
| tree_distance | int | Tree edit distance |
| jaccard_similarity | float | Jaccard similarity |
| f1_score | float | F1 score |

**Example Usage:**
```bash
mamba run -p ./env python examples/use_case_5_structure_comparison.py --struct1 "(((...)))" --struct2 "((....))" --show-details
```

**Example Data**: `examples/data/structure1.db`, `examples/data/structure2.db`

---

### UC-006: Boltzmann Sampling
- **Description**: Sample RNA structures from thermodynamic ensemble according to Boltzmann distribution
- **Script Path**: `examples/use_case_6_boltzmann_sampling.py`
- **Complexity**: Complex
- **Priority**: Medium
- **Environment**: `./env`
- **Source**: `repo/ViennaRNA/examples/Python/boltzmann_sampling.py`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| sequence | string | RNA sequence | --sequence, -s |
| num_samples | int | Number of samples | --num-samples, -n |
| method | string | Sampling method | --method, -m |
| non_redundant | bool | Non-redundant sampling | --non-redundant |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| sampled_structures | list | Sampled structures |
| structure_counts | dict | Frequency counts |
| diversity_metrics | dict | Structural diversity |

**Example Usage:**
```bash
mamba run -p ./env python examples/use_case_6_boltzmann_sampling.py --input examples/data/simple_rna.seq --num-samples 100 --show-diversity
```

**Example Data**: `examples/data/simple_rna.seq`

---

## Summary

| Metric | Count |
|--------|-------|
| Total Use Cases Found | 6 |
| Scripts Created | 6 |
| High Priority | 4 |
| Medium Priority | 2 |
| Low Priority | 0 |
| Filter Match | ✅ All match filter criteria |
| Demo Data Copied | ✅ |
| Scripts Tested | ✅ UC-001 verified |

## Filter Compliance

All identified use cases match the specified filter requirements:

✅ **RNA secondary structure prediction** - UC-001 (MFE prediction)
✅ **Minimum free energy calculation** - UC-001 (MFE prediction)
✅ **Partition function calculation** - UC-002 (Partition function)
✅ **RNA structure comparison** - UC-005 (Structure comparison)
✅ **Consensus structure prediction** - UC-004 (Consensus structure)

## Demo Data Index

| Source | Destination | Description |
|--------|-------------|-------------|
| Manual creation | `examples/data/simple_rna.seq` | Simple test RNA sequence (42 nt) |
| Manual creation | `examples/data/demo_alignment.fa` | 3-sequence alignment for consensus testing |
| Manual creation | `examples/data/structure1.db` | Example structure: `(((...)))` |
| Manual creation | `examples/data/structure2.db` | Example structure: `((.....))` |
| `repo/ViennaRNA/tests/data/rnafold.seq` | `examples/data/rnafold.seq` | ViennaRNA test sequence |
| `repo/ViennaRNA/tests/data/rnafold.gquad.fa` | `examples/data/rnafold.gquad.fa` | G-quadruplex sequences |
| `repo/ViennaRNA/tests/data/*.aln` | `examples/data/*.aln` | Multiple alignment formats |
| `repo/ViennaRNA/examples/files/*` | `examples/data/*` | Example alignment files |

## Algorithm Coverage

The extracted use cases comprehensively cover ViennaRNA's core algorithms:

- **Zuker Algorithm** (1981) - MFE prediction
- **McCaskill Algorithm** (1990) - Partition function
- **Wuchty et al.** (1999) - Suboptimal structures
- **RNAalifold** (Hofacker et al. 2002) - Consensus structures
- **Stochastic Backtracking** - Boltzmann sampling
- **Distance Metrics** - Structure comparison

## Technical Implementation

- **Error Handling**: All scripts include comprehensive input validation
- **CLI Interface**: Consistent argparse-based interfaces across all scripts
- **Output Formats**: Multiple output options (text, tables, verbose)
- **File Support**: FASTA, plain text, dot-bracket, alignment formats
- **Documentation**: Extensive help text and examples in each script
- **Modularity**: Each script is standalone and can be run independently