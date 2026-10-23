#!/usr/bin/env python3
"""
Script: suboptimal_structures.py
Description: Generate suboptimal RNA secondary structures

Original Use Case: examples/use_case_3_suboptimal_structures.py
Dependencies Removed: None (already minimal)

Usage:
    python scripts/suboptimal_structures.py --input <input_file> --output <output_file>

Example:
    python scripts/suboptimal_structures.py --sequence "GGGGAAAACCCC" --energy-range 5.0 --format table
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import sys
from pathlib import Path
from typing import Union, Optional, Dict, Any, List, Tuple
import json

# Essential scientific packages
import RNA

# Shared library
from lib.io import read_sequence_file, validate_rna_sequence, save_results
from lib.utils import format_energy

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "algorithm": "suboptimal",
    "temperature": 37.0,
    "energy_model": "Turner2004",
    "energy_range": 5.0,
    "max_structures": 1000,
    "output_format": "table",  # or "detailed"
    "sorted": True,
    "verbose": False,
    "precision": 2
}

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_suboptimal_structures(
    input_data: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    sequence: Optional[str] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Generate suboptimal RNA secondary structures.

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
            - structures: List of suboptimal structures with energies
            - energy_range: Energy range used
            - num_structures: Number of structures found
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_suboptimal_structures("GGGGAAAACCCC", energy_range=5.0)
        >>> print(len(result['structures']))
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

    # Calculate MFE structure first
    mfe_structure, mfe_energy = RNA.fold(rna_sequence)

    # Generate suboptimal structures
    energy_range = config.get("energy_range", 5.0)
    max_structures = config.get("max_structures", 1000)

    # Create fold compound for suboptimal structure generation
    fc = RNA.fold_compound(rna_sequence)

    # Set up suboptimal structure collection
    structures = []

    def add_structure(structure, energy, data):
        """Callback function to collect suboptimal structures."""
        if len(structures) < max_structures and structure:
            delta_energy = energy - mfe_energy
            structures.append({
                "id": len(structures) + 1,
                "structure": structure,
                "energy": energy,
                "delta_energy": delta_energy
            })

    # Generate suboptimal structures using callback
    energy_range_dacal = int(energy_range * 100)  # Convert to dacal (centisimal)
    fc.subopt_cb(energy_range_dacal, add_structure, None)

    # Sort by energy if requested
    if config.get("sorted", True):
        structures.sort(key=lambda x: x["energy"])
        # Reassign IDs after sorting
        for i, struct in enumerate(structures):
            struct["id"] = i + 1

    # Prepare results
    result = {
        "sequence": rna_sequence,
        "length": len(rna_sequence),
        "mfe_structure": mfe_structure,
        "mfe_energy": mfe_energy,
        "structures": structures,
        "energy_range": energy_range,
        "num_structures": len(structures),
        "output_file": None,
        "metadata": {
            "algorithm": config["algorithm"],
            "temperature": config["temperature"],
            "energy_model": config["energy_model"],
            "max_structures": max_structures
        }
    }

    # Save output if requested
    if output_file:
        output_path = Path(output_file)
        output_text = format_subopt_output(result, config)
        save_results(output_text, output_path, config.get("verbose", False))
        result["output_file"] = str(output_path)

    return result


def format_subopt_output(result: Dict[str, Any], config: Dict[str, Any]) -> str:
    """Format suboptimal structures results for output."""
    output_format = config.get("output_format", "table")
    precision = config.get("precision", 2)

    output_lines = []

    if output_format == "detailed":
        output_lines.append("RNA Suboptimal Structures Analysis")
        output_lines.append("=" * 50)
        output_lines.append("")
        output_lines.append(f"Input Sequence: {result['sequence']}")
        output_lines.append(f"Length: {result['length']} nucleotides")
        output_lines.append(f"Energy Range: {result['energy_range']:.1f} kcal/mol")
        output_lines.append("")
        output_lines.append(f"MFE Structure:")
        output_lines.append(f"  Structure: {result['mfe_structure']}")
        output_lines.append(f"  Energy: {format_energy(result['mfe_energy'], precision)}")
        output_lines.append("")
        output_lines.append(f"Found {result['num_structures']} suboptimal structures:")
        output_lines.append("")

    # Table header
    if output_format == "table":
        output_lines.append("ID\tStructure\tEnergy(kcal/mol)\tDelta_E")
    else:
        output_lines.append("Suboptimal Structures:")

    # Structure entries
    for struct in result["structures"]:
        if output_format == "table":
            output_lines.append(
                f"{struct['id']}\t{struct['structure']}\t"
                f"{struct['energy']:.{precision}f}\t{struct['delta_energy']:.{precision}f}"
            )
        else:
            output_lines.append(
                f"  {struct['id']:2d}. {struct['structure']} "
                f"({format_energy(struct['energy'], precision)}, "
                f"ΔE = {struct['delta_energy']:.{precision}f})"
            )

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
    parser.add_argument('--energy-range', '-e', type=float, help='Energy range above MFE')
    parser.add_argument('--max-structures', '-m', type=int, help='Maximum number of structures')
    parser.add_argument('--format', choices=['table', 'detailed'], help='Output format')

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
    if args.energy_range:
        overrides["energy_range"] = args.energy_range
    if args.max_structures:
        overrides["max_structures"] = args.max_structures
    if args.format:
        overrides["output_format"] = args.format

    try:
        # Run analysis
        result = run_suboptimal_structures(
            input_data=args.input,
            sequence=args.sequence,
            output_file=args.output,
            config=config,
            **overrides
        )

        # Print to stdout if no output file
        if not args.output:
            print(format_subopt_output(result, {**DEFAULT_CONFIG, **(config or {}), **overrides}))

        print(f"✅ Success: Found {result['num_structures']} structures. "
              f"{result.get('output_file', 'Completed')}")
        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()