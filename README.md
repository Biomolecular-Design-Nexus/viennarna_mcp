# ViennaRNA MCP

**RNA secondary structure prediction and thermodynamic analysis with ViennaRNA via Docker**

An MCP (Model Context Protocol) server for RNA secondary structure prediction and analysis using the ViennaRNA Package 2.7.1. It offers fast synchronous tools plus background jobs for larger inputs:
- Minimum free energy (MFE) secondary structure prediction
- Partition function, ensemble free energy, and base-pairing probabilities
- Suboptimal structures within an energy range
- Consensus structure prediction from multiple sequence alignments
- Structure comparison with distance metrics
- Boltzmann ensemble sampling
- Background and batch job submission with tracking

## Quick Start with Docker

### Approach 1: Pull Pre-built Image from GitHub
```bash
docker pull ghcr.io/macromnex/viennarna_mcp:latest
claude mcp add viennarna -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` ghcr.io/macromnex/viennarna_mcp:latest
```

### Approach 2: Build Docker Image Locally
```bash
git clone https://github.com/MacromNex/viennarna_mcp.git
cd viennarna_mcp
docker build -t viennarna_mcp:latest .
claude mcp add viennarna -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` viennarna_mcp:latest
```

**Note:** Run from your project directory; `` `pwd` `` is mounted so the server can read your inputs and write outputs.
Use absolute paths under that directory for input and output files.

**Requirements:**
- Docker
- Claude Code installed

**About the Docker Flags:**
- `-i` — Interactive mode for Claude Code
- `--rm` — Automatically remove container after exit
- `` --user `id -u`:`id -g` `` — Runs the container as your current user, so output files are owned by you (not root)
- `-v` — Mounts your project directory so the container can access your data

---

## Verify Installation

After adding the MCP server, you can verify it's working:

```bash
# List registered MCP servers
claude mcp list

# You should see 'viennarna' in the output
```

In Claude Code, you can now use all 17 ViennaRNA tools:
- `predict_mfe_structure` — Predict secondary structure by minimum free energy
- `calculate_partition_function` — Calculate the partition function and ensemble properties
- `generate_suboptimal_structures` — Generate suboptimal secondary structures
- `predict_consensus_structure` — Predict a consensus structure from a multiple sequence alignment
- `compare_rna_structures` — Compare two secondary structures using distance metrics
- `sample_boltzmann_ensemble` — Sample structures from the Boltzmann ensemble
- `submit_mfe_prediction` — Submit MFE structure prediction as a background job
- `submit_partition_function` — Submit partition function calculation as a background job
- `submit_suboptimal_structures` — Submit suboptimal structure generation as a background job
- `submit_consensus_structure` — Submit consensus structure prediction as a background job
- `submit_boltzmann_sampling` — Submit Boltzmann ensemble sampling as a background job
- `submit_batch_mfe_prediction` — Submit batch MFE prediction for multiple sequences
- `get_job_status` — Get the status of a submitted job
- `get_job_result` — Get the results of a completed job
- `get_job_log` — Get log output from a running or completed job
- `cancel_job` — Cancel a running job
- `list_jobs` — List all submitted jobs

---

## Next Steps

- **Detailed documentation**: See [detail.md](detail.md) for comprehensive guides on:
  - Local conda environment setup (alternative to Docker)
  - Standalone scripts for each analysis
  - Full tool reference and example prompts
  - Demo data (sequences, alignments, structures) and configuration files
  - Performance guidelines and development

---

## Usage Examples

Once registered, you can use the ViennaRNA tools directly in Claude Code. Here are some common workflows:

### Example 1: MFE Structure Prediction

```
I have an RNA sequence in /path/to/rna.seq. Use predict_mfe_structure with input_file set to that path at 37 °C, save the result to /path/to/results/mfe.txt, and report the dot-bracket structure and MFE in kcal/mol.
```

### Example 2: Ensemble Analysis

```
For the sequence file /path/to/rna.fa, use calculate_partition_function (input_file) to get the ensemble free energy and the frequency of the MFE structure, then use generate_suboptimal_structures with energy_range 3.0 to list the alternative structures.
```

### Example 3: Consensus Structure and Comparison

```
Use predict_consensus_structure on the alignment /path/to/alignment.aln and save it to /path/to/results/consensus.txt. Then compare two structures with compare_rna_structures using file1 /path/to/structure1.db and file2 /path/to/structure2.db, and report the base-pair distance.
```

---

## Troubleshooting

**Docker not found?**
```bash
docker --version  # Install Docker if missing
```

**Claude Code not found?**
```bash
# Install Claude Code
npm install -g @anthropic-ai/claude-code
```

**"Input file not found: <your sequence>"?**
- Known limitation: passing a raw sequence via the `sequence` argument is treated as a file path. Write the sequence to a file under your mounted directory and pass it as `input_file`.

**`submit_*` job fails with "unrecognized arguments: False"?**
- Known limitation: `submit_partition_function`, `submit_consensus_structure`, and `submit_boltzmann_sampling` always pass their boolean options as `--flag False`/`--flag True`, which the scripts reject. Use the matching synchronous tools instead (`submit_mfe_prediction` is not affected).

**`get_job_result` says "No output file found"?**
- When `output_dir` is given to a `submit_*` tool, the job still writes its file there, but `get_job_result` only looks in the job directory. Read the output from your `output_dir` directly.

---

## License

Based on the [ViennaRNA Package](https://github.com/ViennaRNA/ViennaRNA) — free for research, educational, and commercial use under its own license (no redistribution for a fee; credit the authors). See its `COPYING` file for details.
