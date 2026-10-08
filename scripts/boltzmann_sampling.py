#!/usr/bin/env python3
"""
Script: boltzmann_sampling.py
Description: Sample RNA secondary structures from Boltzmann ensemble

Original Use Case: examples/use_case_6_boltzmann_sampling.py
Dependencies Removed: None (already minimal)

Usage:
    python scripts/boltzmann_sampling.py --input <input_file> --num-samples 100

Example:
    python scripts/boltzmann_sampling.py --sequence "GGGAAACCC" --num-samples 50 --show-diversity
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import sys
import math
import random
from pathlib import Path
from collections import Counter
from typing import Union, Optional, Dict, Any, List, Tuple
import json

# Essential scientific packages
import RNA

# Shared library
from lib.io import read_sequence_file, validate_rna_sequence, save_results
from lib.utils import format_energy, parse_base_pairs

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "algorithm": "boltzmann_sampling",
    "temperature": 37.0,
    "energy_model": "Turner2004",
    "num_samples": 100,
    "method": "full",  # or "simple"
    "nonredundant": False,
    "show_diversity": False,
    "top_structures": 10,
    "verbose": False,
    "precision": 2
}

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_boltzmann_sampling(
    input_data: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    sequence: Optional[str] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Sample RNA secondary structures from Boltzmann ensemble.

    Args:
        input_data: Path to input file or sequence string
        output_file: Path to save output (optional)
        sequence: Direct sequence input (alternative to input_data)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - sequence: Input RNA sequence
            - length: Sequence length
            - mfe_structure: MFE structure
            - mfe_energy: MFE energy
            - pf_structure: Partition function structure
            - pf_energy: Partition function energy
            - samples: List of sampled structures with frequencies
            - num_samples: Number of samples requested
            - num_obtained: Number of samples obtained
            - num_unique: Number of unique structures
            - diversity_metrics: Diversity analysis (if requested)
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_boltzmann_sampling("GGGAAACCC", num_samples=50)
        >>> print(result['num_unique'])
        8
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

    # Create fold compound object. Stochastic backtracking (pbacktrack)
    # needs the unique multiloop decomposition enabled (uniq_ML); without it
    # pbacktrack() silently yields no structures.
    md = RNA.md()
    md.uniq_ML = 1
    fc = RNA.fold_compound(rna_sequence, md)

    # Calculate reference structures
    mfe_structure, mfe_energy = fc.mfe()

    # Rescale Boltzmann factors
    fc.exp_params_rescale(mfe_energy)

    # Calculate partition function
    pf_structure, pf_energy = fc.pf()

    # Sample structures
    num_samples = config.get("num_samples", 100)
    method = config.get("method", "full")
    nonredundant = config.get("nonredundant", False)

    if method == "full":
        # Sample full-length structures
        if nonredundant:
            # Non-redundant sampling
            sampled_structures = list(fc.pbacktrack(num_samples))
        else:
            # Standard sampling
            sampled_structures = list(fc.pbacktrack(num_samples))
    else:
        # Simple method - single structure per call
        sampled_structures = []
        for _ in range(num_samples):
            structures = list(fc.pbacktrack(1))
            if structures:
                sampled_structures.extend(structures)

    # A sampling run that yields nothing is a failure, not a success (R17)
    if not sampled_structures:
        raise RuntimeError(
            "Boltzmann sampling produced no structures "
            "(check uniq_ML / partition function state)"
        )

    # Count structure frequencies
    structure_counts = Counter(sampled_structures)

    # Calculate energies for unique structures
    unique_structures = []
    for structure, count in structure_counts.items():
        try:
            energy = RNA.energy_of_struct(rna_sequence, structure)
            frequency = count / len(sampled_structures)
            unique_structures.append({
                "structure": structure,
                "count": count,
                "frequency": frequency,
                "energy": energy
            })
        except Exception:
            # Skip structures that can't have energy calculated
            continue

    # Sort by frequency (most common first)
    unique_structures.sort(key=lambda x: x["count"], reverse=True)

    # Calculate diversity metrics if requested
    diversity_metrics = None
    if config.get("show_diversity", False):
        diversity_metrics = calculate_diversity_metrics(unique_structures, rna_sequence)

    # Prepare results
    result = {
        "sequence": rna_sequence,
        "length": len(rna_sequence),
        "mfe_structure": mfe_structure,
        "mfe_energy": mfe_energy,
        "pf_structure": pf_structure,
        "pf_energy": pf_energy,
        "samples": unique_structures,
        "num_samples": num_samples,
        "num_obtained": len(sampled_structures),
        "num_unique": len(unique_structures),
        "diversity_metrics": diversity_metrics,
        "output_file": None,
        "metadata": {
            "algorithm": config["algorithm"],
            "temperature": config["temperature"],
            "energy_model": config["energy_model"],
            "method": method,
            "nonredundant": nonredundant
        }
    }

    # Save output if requested
    if output_file:
        output_path = Path(output_file)
        output_text = format_sampling_output(result, config)
        save_results(output_text, output_path, config.get("verbose", False))
        result["output_file"] = str(output_path)

    return result


def calculate_diversity_metrics(structures: List[Dict[str, Any]], sequence: str) -> Dict[str, Any]:
    """Calculate diversity metrics for sampled structures."""
    if not structures:
        return {
            "total_possible_pairs": 0,
            "avg_pairs_per_structure": 0.0,
            "structure_entropy": 0.0,
            "diversity_score": 0.0
        }

    # Calculate total possible base pairs
    total_possible_pairs = len(sequence) * (len(sequence) - 1) // 2

    # Calculate average base pairs per structure
    total_pairs = 0
    total_freq = 0
    for struct in structures:
        pairs = parse_base_pairs(struct["structure"])
        total_pairs += len(pairs) * struct["frequency"]
        total_freq += struct["frequency"]

    avg_pairs = total_pairs / total_freq if total_freq > 0 else 0

    # Calculate structure entropy
    entropy = 0.0
    for struct in structures:
        freq = struct["frequency"]
        if freq > 0:
            entropy -= freq * math.log2(freq)

    # Calculate diversity score (ensemble diversity approximation)
    diversity_score = 0.0
    if len(structures) > 1:
        # Use frequency-weighted variance of energies as diversity proxy
        weighted_mean_energy = sum(s["energy"] * s["frequency"] for s in structures)
        variance = sum(s["frequency"] * (s["energy"] - weighted_mean_energy) ** 2 for s in structures)
        diversity_score = math.sqrt(variance)

    return {
        "total_possible_pairs": total_possible_pairs,
        "avg_pairs_per_structure": avg_pairs,
        "structure_entropy": entropy,
        "diversity_score": diversity_score
    }


def format_sampling_output(result: Dict[str, Any], config: Dict[str, Any]) -> str:
    """Format Boltzmann sampling results for output."""
    precision = config.get("precision", 2)
    top_structures = config.get("top_structures", 10)

    output_lines = []
    output_lines.append("RNA Boltzmann Sampling Results")
    output_lines.append("=" * 40)
    output_lines.append("")

    output_lines.append("Input Information:")
    output_lines.append(f"  Sequence: {result['sequence']}")
    output_lines.append(f"  Length: {result['length']} nucleotides")
    output_lines.append("")

    output_lines.append("Reference Structures:")
    output_lines.append(f"  MFE structure: {result['mfe_structure']}")
    output_lines.append(f"  MFE energy: {format_energy(result['mfe_energy'], precision)}")
    output_lines.append(f"  PF structure: {result['pf_structure']}")
    output_lines.append(f"  Partition function: {format_energy(result['pf_energy'], precision)}")
    output_lines.append("")

    output_lines.append("Sampling Results:")
    output_lines.append(f"  Samples requested: {result['num_samples']}")
    output_lines.append(f"  Samples obtained: {result['num_obtained']}")
    output_lines.append(f"  Unique structures: {result['num_unique']}")
    output_lines.append(f"  Method: {result['metadata']['method']}")
    output_lines.append(f"  Non-redundant: {result['metadata']['nonredundant']}")
    output_lines.append("")

    # Show top structures
    output_lines.append(f"Top {min(top_structures, len(result['samples']))} Most Frequent Structures:")
    for i, struct in enumerate(result['samples'][:top_structures], 1):
        output_lines.append(
            f"  {i:2d}. {struct['structure']} "
            f"(count: {struct['count']}, freq: {struct['frequency']:.3f}, "
            f"energy: {format_energy(struct['energy'], precision)})"
        )
    output_lines.append("")

    # Show diversity metrics if available
    if result.get('diversity_metrics'):
        div = result['diversity_metrics']
        output_lines.append("Structural Diversity Analysis:")
        output_lines.append(f"  Total possible base pairs: {div['total_possible_pairs']}")
        output_lines.append(f"  Average base pairs per structure: {div['avg_pairs_per_structure']:.2f}")
        output_lines.append(f"  Structure entropy: {div['structure_entropy']:.4f}")
        output_lines.append(f"  Diversity score: {div['diversity_score']:.4f}")

    return "\n".join(output_lines) + "\n"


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
    parser.add_argument('--num-samples', '-n', type=int, help='Number of samples')
    parser.add_argument('--method', choices=['full', 'simple'], help='Sampling method')
    parser.add_argument('--show-diversity', action='store_true', help='Show diversity analysis')
    parser.add_argument('--top-structures', type=int, help='Number of top structures to show')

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
    if args.num_samples:
        overrides["num_samples"] = args.num_samples
    if args.method:
        overrides["method"] = args.method
    if args.show_diversity:
        overrides["show_diversity"] = True
    if args.top_structures:
        overrides["top_structures"] = args.top_structures

    try:
        # Run sampling
        result = run_boltzmann_sampling(
            input_data=args.input,
            sequence=args.sequence,
            output_file=args.output,
            config=config,
            **overrides
        )

        # Print to stdout if no output file
        if not args.output:
            print(format_sampling_output(result, {**DEFAULT_CONFIG, **(config or {}), **overrides}))

        print(f"✅ Success: {result['num_unique']} unique structures from {result['num_samples']} samples. "
              f"{result.get('output_file', 'Completed')}")
        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()