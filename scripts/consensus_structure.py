#!/usr/bin/env python3
"""
Script: consensus_structure.py
Description: Predict consensus RNA secondary structure from alignment

Original Use Case: examples/use_case_4_consensus_structure.py
Dependencies Removed: None (already minimal)

Usage:
    python scripts/consensus_structure.py --alignment <alignment_file> --output <output_file>

Example:
    python scripts/consensus_structure.py --alignment examples/data/demo_alignment.fa --show-individual
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import sys
import re
from pathlib import Path
from typing import Union, Optional, Dict, Any, List
import json

# Essential scientific packages
import RNA

# Shared library
from lib.io import save_results
from lib.utils import format_energy

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "algorithm": "alifold",
    "temperature": 37.0,
    "energy_model": "Turner2004",
    "cv_factor": 1.0,
    "nc_factor": 1.0,
    "show_individual": False,
    "verbose": False,
    "precision": 2
}

# ==============================================================================
# Inlined Functions (from use case)
# ==============================================================================
def read_alignment_file(filepath: Path) -> List[Dict[str, str]]:
    """Read multiple sequence alignment from FASTA file."""
    if not filepath.exists():
        raise FileNotFoundError(f"Alignment file not found: {filepath}")

    sequences = []
    current_seq = None
    current_name = None

    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith('>'):
                if current_seq is not None:
                    sequences.append({
                        'name': current_name or f'Sequence_{len(sequences)+1}',
                        'gapped': current_seq,
                        'clean': current_seq.replace('-', '').replace('.', '').upper()
                    })
                current_name = line[1:].split()[0]  # First word after >
                current_seq = ""
            elif line:
                current_seq += line.upper()

    # Add the last sequence
    if current_seq is not None:
        sequences.append({
            'name': current_name or f'Sequence_{len(sequences)+1}',
            'gapped': current_seq,
            'clean': current_seq.replace('-', '').replace('.', '').upper()
        })

    if not sequences:
        raise ValueError("No sequences found in alignment file")

    return sequences


def validate_alignment(sequences: List[Dict[str, str]]) -> None:
    """Validate that alignment is proper."""
    if len(sequences) < 2:
        raise ValueError("Alignment must contain at least 2 sequences")

    # Check that all gapped sequences have same length
    first_length = len(sequences[0]['gapped'])
    for i, seq in enumerate(sequences[1:], 1):
        if len(seq['gapped']) != first_length:
            raise ValueError(f"Sequence {i+1} has different length than first sequence")

    # Validate nucleotide content
    valid_chars = set('ACGTURYWSMKBDHVN-.')
    for i, seq in enumerate(sequences):
        seq_chars = set(seq['gapped'])
        if not seq_chars.issubset(valid_chars):
            invalid = seq_chars - valid_chars
            raise ValueError(f"Sequence {i+1} contains invalid characters: {invalid}")


def create_consensus_sequence(sequences: List[Dict[str, str]]) -> str:
    """Create consensus sequence from alignment."""
    alignment_length = len(sequences[0]['gapped'])
    consensus = []

    for pos in range(alignment_length):
        nucleotides = []
        for seq in sequences:
            nuc = seq['gapped'][pos]
            if nuc not in '-.' and nuc in 'ACGTU':
                nucleotides.append(nuc)

        if nucleotides:
            # Simple majority rule
            from collections import Counter
            most_common = Counter(nucleotides).most_common(1)[0][0]
            consensus.append(most_common)
        else:
            consensus.append('-')

    return ''.join(consensus)


# ==============================================================================
# Core Function
# ==============================================================================
def run_consensus_structure(
    alignment_file: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Predict consensus RNA secondary structure from alignment.

    Args:
        alignment_file: Path to alignment file (FASTA format)
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - alignment_file: Input alignment file
            - num_sequences: Number of sequences in alignment
            - alignment_length: Length of alignment
            - consensus_sequence: Consensus sequence
            - consensus_structure: Consensus structure
            - consensus_energy: Consensus energy
            - individual_results: Individual predictions (if requested)
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata
    """
    # Setup configuration
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    # Read and validate alignment
    alignment_path = Path(alignment_file)
    sequences = read_alignment_file(alignment_path)
    validate_alignment(sequences)

    # Set RNA parameters
    if config.get("temperature") != 37.0:
        RNA.cvar.temperature = config["temperature"]

    # Create alignment string for alifold
    alignment_strings = [seq['gapped'] for seq in sequences]

    # Predict consensus structure using alifold
    consensus_structure, consensus_energy = RNA.alifold(alignment_strings)

    # Create consensus sequence
    consensus_sequence = create_consensus_sequence(sequences)

    # Prepare results
    result = {
        "alignment_file": str(alignment_path),
        "num_sequences": len(sequences),
        "alignment_length": len(sequences[0]['gapped']),
        "sequences": sequences,
        "consensus_sequence": consensus_sequence,
        "consensus_structure": consensus_structure,
        "consensus_energy": consensus_energy,
        "individual_results": None,
        "output_file": None,
        "metadata": {
            "algorithm": config["algorithm"],
            "temperature": config["temperature"],
            "energy_model": config["energy_model"]
        }
    }

    # Calculate individual structures if requested
    if config.get("show_individual", False):
        individual_results = []
        for seq in sequences:
            if seq['clean']:  # Skip empty sequences
                # Convert DNA to RNA for folding
                clean_seq = seq['clean'].replace('T', 'U')
                structure, energy = RNA.fold(clean_seq)
                individual_results.append({
                    "name": seq['name'],
                    "gapped": seq['gapped'],
                    "clean": clean_seq,
                    "structure": structure,
                    "energy": energy
                })
        result["individual_results"] = individual_results

    # Save output if requested
    if output_file:
        output_path = Path(output_file)
        output_text = format_consensus_output(result, config)
        save_results(output_text, output_path, config.get("verbose", False))
        result["output_file"] = str(output_path)

    return result


def format_consensus_output(result: Dict[str, Any], config: Dict[str, Any]) -> str:
    """Format consensus structure results for output."""
    precision = config.get("precision", 2)

    output_lines = []
    output_lines.append("Consensus RNA Secondary Structure Prediction")
    output_lines.append("=" * 50)
    output_lines.append("")

    output_lines.append("Alignment Information:")
    output_lines.append(f"  Number of sequences: {result['num_sequences']}")
    output_lines.append(f"  Alignment length: {result['alignment_length']}")
    output_lines.append("")

    output_lines.append("Consensus Results:")
    output_lines.append(f"  Consensus sequence: {result['consensus_sequence']}")
    output_lines.append(f"  Consensus structure: {result['consensus_structure']}")
    output_lines.append(f"  Consensus energy: {format_energy(result['consensus_energy'], precision)}")
    output_lines.append("")

    if config.get("show_individual", False) and result.get("individual_results"):
        output_lines.append("Individual Structure Predictions:")
        for i, indiv in enumerate(result["individual_results"], 1):
            output_lines.append(f"  Sequence {i}:")
            output_lines.append(f"    Gapped: {indiv['gapped']}")
            output_lines.append(f"    Clean:  {indiv['clean']}")
            output_lines.append(f"    Structure: {indiv['structure']}")
            output_lines.append(f"    Energy: {format_energy(indiv['energy'], precision)}")
            output_lines.append("")

    return "\n".join(output_lines)


# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument('--alignment', '-a', required=True,
                       help='Input alignment file (FASTA format)')
    parser.add_argument('--output', '-o', help='Output file path')
    parser.add_argument('--config', '-c', help='Config file (JSON)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    parser.add_argument('--temperature', '-t', type=float, help='Temperature (°C)')
    parser.add_argument('--show-individual', action='store_true',
                       help='Show individual structure predictions')

    args = parser.parse_args()

    # Load config if provided
    config = None
    if args.config:
        with open(args.config) as f:
            config = json.load(f)

    # Override config with CLI args
    overrides = {}
    if args.verbose:
        overrides["verbose"] = True
    if args.temperature:
        overrides["temperature"] = args.temperature
    if args.show_individual:
        overrides["show_individual"] = True

    try:
        # Run analysis
        result = run_consensus_structure(
            alignment_file=args.alignment,
            output_file=args.output,
            config=config,
            **overrides
        )

        # Print to stdout if no output file
        if not args.output:
            print(format_consensus_output(result, {**DEFAULT_CONFIG, **(config or {}), **overrides}))

        print(f"✅ Success: Consensus from {result['num_sequences']} sequences. "
              f"{result.get('output_file', 'Completed')}")
        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()