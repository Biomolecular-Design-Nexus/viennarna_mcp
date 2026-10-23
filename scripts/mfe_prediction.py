#!/usr/bin/env python3
"""
Script: mfe_prediction.py
Description: Predict RNA secondary structure using Minimum Free Energy (MFE)

Original Use Case: examples/use_case_1_mfe_prediction.py
Dependencies Removed: None (already minimal)

Usage:
    python scripts/mfe_prediction.py --input <input_file> --output <output_file>

Example:
    python scripts/mfe_prediction.py --input examples/data/simple_rna.seq --output results/mfe_output.txt
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import sys
from pathlib import Path
from typing import Union, Optional, Dict, Any, Tuple, List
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
    "algorithm": "mfe",
    "temperature": 37.0,
    "energy_model": "Turner2004",
    "verbose": False,
    "precision": 2
}

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_mfe_prediction(
    input_data: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    sequence: Optional[str] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Predict minimum free energy structure for RNA sequence.

    Args:
        input_data: Path to input file or sequence string
        output_file: Path to save output (optional)
        sequence: Direct sequence input (alternative to input_data)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - sequence: Input RNA sequence
            - structure: Predicted structure in dot-bracket notation
            - mfe: Minimum free energy (kcal/mol)
            - length: Sequence length
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_mfe_prediction("examples/data/simple_rna.seq")
        >>> print(result['mfe'])
        -8.80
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

    # Set RNA parameters if needed
    if config.get("temperature") != 37.0:
        RNA.cvar.temperature = config["temperature"]

    # Predict MFE structure
    structure, mfe = RNA.fold(rna_sequence)

    # Prepare results
    result = {
        "sequence": rna_sequence,
        "structure": structure,
        "mfe": mfe,
        "length": len(rna_sequence),
        "output_file": None,
        "metadata": {
            "algorithm": config["algorithm"],
            "temperature": config["temperature"],
            "energy_model": config["energy_model"]
        }
    }

    # Save output if requested
    if output_file:
        output_path = Path(output_file)
        output_text = format_mfe_output(result, config)
        save_results(output_text, output_path, config.get("verbose", False))
        result["output_file"] = str(output_path)

    return result


def run_batch_mfe_prediction(
    sequences: List[str],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """Predict MFE structures for several sequences in a single call.

    Used by the MCP ``submit_batch_mfe_prediction`` tool, which invokes this
    script with ``--sequences`` (comma-separated).
    """
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    results = [
        run_mfe_prediction(input_data=None, sequence=seq, config=config)
        for seq in sequences
    ]

    output_text = "\n".join(format_mfe_output(r, config) for r in results)
    saved = None
    if output_file:
        save_results(output_text, Path(output_file), config.get("verbose", False))
        saved = str(output_file)

    return {
        "count": len(results),
        "sequences": [r["sequence"] for r in results],
        "results": results,
        "output_file": saved,
        "metadata": {
            "algorithm": config["algorithm"],
            "temperature": config["temperature"],
            "energy_model": config["energy_model"],
        },
    }


def format_mfe_output(result: Dict[str, Any], config: Dict[str, Any]) -> str:
    """Format MFE prediction results for output."""
    output_lines = []
    output_lines.append(f"Sequence: {result['sequence']}")
    output_lines.append(f"Structure: {result['structure']}")
    output_lines.append(f"MFE: {format_energy(result['mfe'], config.get('precision', 2))}")
    output_lines.append(f"Length: {result['length']} nucleotides")

    if config.get("verbose", False):
        output_lines.append("")
        output_lines.append("Detailed Information:")
        output_lines.append(f"- Algorithm: Vienna RNA fold (MFE)")
        output_lines.append(f"- Structure notation: Dot-bracket")
        output_lines.append(f"- Energy model: {result['metadata']['energy_model']}")
        output_lines.append(f"- Temperature: {result['metadata']['temperature']}°C")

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
    group.add_argument('--sequences', help='Comma-separated RNA sequences (batch mode)')

    parser.add_argument('--output', '-o', help='Output file path')
    parser.add_argument('--config', '-c', help='Config file (JSON)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    parser.add_argument('--temperature', '-t', type=float, help='Temperature (°C)')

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

    try:
        if args.sequences:
            # Batch mode
            seqs = [s.strip() for s in args.sequences.split(',') if s.strip()]
            if not seqs:
                print("❌ Error: --sequences was empty", file=sys.stderr)
                sys.exit(1)
            result = run_batch_mfe_prediction(
                sequences=seqs,
                output_file=args.output,
                config=config,
                **overrides
            )
            if not args.output:
                for r in result["results"]:
                    print(format_mfe_output(r, {**DEFAULT_CONFIG, **(config or {}), **overrides}))
            print(f"✅ Success: {result.get('output_file') or 'Completed'} "
                  f"({result['count']} sequences)")
            return result

        # Run prediction
        result = run_mfe_prediction(
            input_data=args.input,
            sequence=args.sequence,
            output_file=args.output,
            config=config,
            **overrides
        )

        # Print to stdout if no output file
        if not args.output:
            print(format_mfe_output(result, {**DEFAULT_CONFIG, **(config or {}), **overrides}))

        print(f"✅ Success: {result.get('output_file', 'Completed')}")
        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()