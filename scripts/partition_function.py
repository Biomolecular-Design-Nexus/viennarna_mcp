#!/usr/bin/env python3
"""
Script: partition_function.py
Description: Calculate RNA partition function and ensemble properties

Original Use Case: examples/use_case_2_partition_function.py
Dependencies Removed: os import (inlined path operations)

Usage:
    python scripts/partition_function.py --input <input_file> --output <output_file>

Example:
    python scripts/partition_function.py --input examples/data/simple_rna.seq --save-probabilities
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import sys
from pathlib import Path
from typing import Union, Optional, Dict, Any, Tuple
import json

# Essential scientific packages
import RNA
import numpy as np

# Shared library
from lib.io import read_sequence_file, validate_rna_sequence, save_results
from lib.utils import format_energy

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "algorithm": "partition_function",
    "temperature": 37.0,
    "energy_model": "Turner2004",
    "compute_probabilities": False,
    "save_probabilities": False,
    "gamma": 1.0,
    "verbose": False,
    "precision": 2
}

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_partition_function(
    input_data: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    sequence: Optional[str] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Calculate RNA partition function and ensemble properties.

    Args:
        input_data: Path to input file or sequence string
        output_file: Path to save output (optional)
        sequence: Direct sequence input (alternative to input_data)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - sequence: Input RNA sequence
            - mfe_structure: MFE structure
            - mfe_energy: MFE energy
            - pf_structure: Partition function structure
            - pf_energy: Partition function energy
            - centroid_structure: Centroid structure
            - centroid_energy: Centroid energy
            - centroid_distance: Distance to centroid
            - mea_structure: MEA structure
            - mea_energy: MEA energy
            - mea_score: MEA score
            - ensemble_diversity: Ensemble diversity
            - probabilities: Base pairing probabilities (if computed)
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_partition_function("examples/data/simple_rna.seq")
        >>> print(result['pf_energy'])
        -9.02
    """
    # Setup configuration
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    # Get sequence
    if sequence:
        rna_sequence = validate_rna_sequence(sequence)
    else:
        input_path = Path(input_data)
        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        rna_sequence = read_sequence_file(input_path)
        rna_sequence = validate_rna_sequence(rna_sequence)

    # Set RNA parameters
    if config.get("temperature") != 37.0:
        RNA.cvar.temperature = config["temperature"]

    # Create fold compound object
    fc = RNA.fold_compound(rna_sequence)

    # Calculate MFE structure first
    mfe_structure, mfe_energy = fc.mfe()

    # Rescale Boltzmann factors according to MFE
    fc.exp_params_rescale(mfe_energy)

    # Calculate partition function
    pf_structure, pf_energy = fc.pf()

    # Calculate centroid structure
    centroid_structure, centroid_distance = fc.centroid()
    centroid_energy = fc.eval_structure(centroid_structure)

    # Calculate MEA structure
    gamma = config.get("gamma", 1.0)
    mea_structure, mea_score = fc.MEA(gamma)
    mea_energy = fc.eval_structure(mea_structure)

    # Calculate ensemble diversity
    ensemble_diversity = fc.mean_bp_distance()

    # Get MFE frequency in ensemble
    mfe_frequency = fc.pr_structure(mfe_structure)

    # Get base pairing probabilities if requested
    probabilities = None
    if config.get("compute_probabilities") or config.get("save_probabilities"):
        # ViennaRNA 2.x has no RNA.pr_fold(); the base-pair probability matrix
        # comes from the fold compound. Emit an "i j prob" table (1-based) that
        # save_probabilities_matrix() understands.
        bpp = fc.bpp()
        n = len(rna_sequence)
        prob_lines = []
        for i in range(n):
            row = bpp[i]
            for j in range(i + 1, n):
                prob = row[j]
                if prob > 0:
                    prob_lines.append(f"{i + 1} {j + 1} {prob}")
        probabilities = "\n".join(prob_lines) + ("\n" if prob_lines else "")

    # Prepare results
    result = {
        "sequence": rna_sequence,
        "length": len(rna_sequence),
        "mfe_structure": mfe_structure,
        "mfe_energy": mfe_energy,
        "mfe_frequency": mfe_frequency,
        "pf_structure": pf_structure,
        "pf_energy": pf_energy,
        "centroid_structure": centroid_structure,
        "centroid_energy": centroid_energy,
        "centroid_distance": centroid_distance,
        "mea_structure": mea_structure,
        "mea_energy": mea_energy,
        "mea_score": mea_score,
        "ensemble_diversity": ensemble_diversity,
        "probabilities": probabilities,
        "output_file": None,
        "metadata": {
            "algorithm": config["algorithm"],
            "temperature": config["temperature"],
            "energy_model": config["energy_model"],
            "gamma": gamma
        }
    }

    # Save output if requested
    if output_file:
        output_path = Path(output_file)
        output_text = format_pf_output(result, config)
        save_results(output_text, output_path, config.get("verbose", False))
        result["output_file"] = str(output_path)

        # Save probabilities matrix if requested
        if config.get("save_probabilities") and probabilities:
            prob_file = output_path.with_suffix('.prob.csv')
            save_probabilities_matrix(probabilities, prob_file, len(rna_sequence))
            result["probabilities_file"] = str(prob_file)

    return result


def format_pf_output(result: Dict[str, Any], config: Dict[str, Any]) -> str:
    """Format partition function results for output."""
    precision = config.get("precision", 2)

    output_lines = []
    output_lines.append("RNA Partition Function Analysis")
    output_lines.append("=" * 50)
    output_lines.append("")
    output_lines.append(f"Sequence: {result['sequence']}")
    output_lines.append(f"Length: {result['length']} nucleotides")
    output_lines.append("")

    output_lines.append("Minimum Free Energy Structure:")
    output_lines.append(f"  Structure: {result['mfe_structure']}")
    output_lines.append(f"  Energy: {format_energy(result['mfe_energy'], precision)}")
    output_lines.append(f"  Frequency in ensemble: {result['mfe_frequency']:.4f}")
    output_lines.append("")

    output_lines.append("Partition Function:")
    output_lines.append(f"  Structure: {result['pf_structure']}")
    output_lines.append(f"  Free energy: {format_energy(result['pf_energy'], precision)}")
    output_lines.append("")

    output_lines.append("Centroid Structure:")
    output_lines.append(f"  Structure: {result['centroid_structure']}")
    output_lines.append(f"  Energy: {format_energy(result['centroid_energy'], precision)}")
    output_lines.append(f"  Distance to centroid: {result['centroid_distance']:.2f}")
    output_lines.append("")

    output_lines.append("MEA Structure (Maximum Expected Accuracy):")
    output_lines.append(f"  Structure: {result['mea_structure']}")
    output_lines.append(f"  Energy: {format_energy(result['mea_energy'], precision)}")
    output_lines.append(f"  MEA score: {result['mea_score']:.2f}")
    output_lines.append("")

    output_lines.append("Ensemble Properties:")
    output_lines.append(f"  Ensemble diversity: {result['ensemble_diversity']:.2f}")

    return "\n".join(output_lines) + "\n"


def save_probabilities_matrix(probabilities: str, filepath: Path, length: int) -> None:
    """Save base pairing probabilities as CSV matrix."""
    # Parse probabilities string and create matrix
    prob_matrix = np.zeros((length, length))

    # Parse probabilities format: "i j prob"
    for line in probabilities.split('\n'):
        line = line.strip()
        if line and not line.startswith('%'):
            parts = line.split()
            if len(parts) >= 3:
                try:
                    i, j, prob = int(parts[0])-1, int(parts[1])-1, float(parts[2])
                    if 0 <= i < length and 0 <= j < length:
                        prob_matrix[i][j] = prob
                except (ValueError, IndexError):
                    continue

    # Save as CSV
    np.savetxt(filepath, prob_matrix, delimiter=',', fmt='%.6f')


# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--input', '-i', help='Input file containing RNA sequence')
    group.add_argument('--sequence', '-s', help='RNA sequence string')

    parser.add_argument('--output', '-o', help='Output file path')
    parser.add_argument('--config', '-c', help='Config file (JSON)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    parser.add_argument('--temperature', '-t', type=float, help='Temperature (°C)')
    parser.add_argument('--gamma', '-g', type=float, help='Gamma parameter for MEA')
    parser.add_argument('--save-probabilities', action='store_true',
                       help='Save base pairing probabilities matrix')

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
    if args.gamma:
        overrides["gamma"] = args.gamma
    if args.save_probabilities:
        overrides["save_probabilities"] = True

    try:
        # Run analysis
        result = run_partition_function(
            input_data=args.input,
            sequence=args.sequence,
            output_file=args.output,
            config=config,
            **overrides
        )

        # Print to stdout if no output file
        if not args.output:
            print(format_pf_output(result, {**DEFAULT_CONFIG, **(config or {}), **overrides}))

        print(f"✅ Success: {result.get('output_file', 'Completed')}")
        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()