#!/usr/bin/env python3
"""
Use Case 1: RNA Secondary Structure Prediction (MFE - Minimum Free Energy)

This script predicts the secondary structure with minimum free energy for a given RNA sequence.
It uses the ViennaRNA library's basic folding algorithm.

Features:
- Predict MFE secondary structure
- Calculate minimum free energy
- Support for single sequences
- Command-line interface

Example:
    python examples/use_case_1_mfe_prediction.py --sequence "GAGUAGUGGAACCAGGCUAUGUUUGUGACUCGCAGACUAACA"
    python examples/use_case_1_mfe_prediction.py --input examples/data/simple_rna.seq
"""

import RNA
import argparse
import sys
from pathlib import Path


def read_sequence_file(filepath):
    """Read sequence from file. Supports FASTA and plain text formats."""
    try:
        with open(filepath, 'r') as f:
            content = f.read().strip()

        if content.startswith('>'):
            # FASTA: one record per '>' header; a record's sequence may wrap.
            records, current = [], []
            for line in content.split('\n'):
                line = line.strip()
                if not line:
                    continue
                if line.startswith('>'):
                    if current:
                        records.append(''.join(current))
                    current = []
                else:
                    current.append(line)
            if current:
                records.append(''.join(current))
            if len(records) != 1:
                print(f"Error: File '{filepath}' contains {len(records)} FASTA records, "
                      "but a single sequence is required.", file=sys.stderr)
                sys.exit(1)
            sequence = records[0]
        else:
            # Plain text: exactly one sequence per file (a single non-empty line).
            lines = [line.strip() for line in content.split('\n') if line.strip()]
            if len(lines) != 1:
                print(f"Error: File '{filepath}' contains {len(lines)} sequences (one per line), "
                      "but a single sequence is required. Split the file, or wrap a single "
                      "sequence in FASTA (a '>name' header followed by the sequence).",
                      file=sys.stderr)
                sys.exit(1)
            sequence = lines[0]

        return sequence.replace(' ', '').upper()
    except FileNotFoundError:
        print(f"Error: File '{filepath}' not found.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading file '{filepath}': {e}", file=sys.stderr)
        sys.exit(1)


def validate_rna_sequence(sequence):
    """Validate and convert DNA/RNA sequence for ViennaRNA compatibility."""
    if not sequence:
        raise ValueError("Empty sequence provided")

    # Convert DNA to RNA (T -> U)
    sequence = sequence.upper().replace('T', 'U')

    valid_chars = set('ACGURYWSMKBDHVN')  # Include ambiguity codes
    sequence_chars = set(sequence)

    if not sequence_chars.issubset(valid_chars):
        invalid_chars = sequence_chars - valid_chars
        raise ValueError(f"Invalid nucleotides found: {invalid_chars}")

    if len(sequence) == 0:
        raise ValueError("Sequence cannot be empty")

    return sequence  # Return converted sequence


def predict_mfe_structure(sequence):
    """
    Predict minimum free energy structure for an RNA sequence.

    Args:
        sequence (str): RNA sequence

    Returns:
        tuple: (structure, mfe) where structure is dot-bracket notation and mfe is energy in kcal/mol
    """
    sequence = validate_rna_sequence(sequence)

    # Compute minimum free energy (MFE) and corresponding structure
    structure, mfe = RNA.fold(sequence)

    return structure, mfe


def main():
    parser = argparse.ArgumentParser(
        description="Predict RNA secondary structure using minimum free energy (MFE) method",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --sequence "GAGUAGUGGAACCAGGCUAUGUUUGUGACUCGCAGACUAACA"
  %(prog)s --input examples/data/simple_rna.seq --output mfe_result.txt
        """
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--sequence', '-s', type=str,
                       help='RNA sequence to fold')
    group.add_argument('--input', '-i', type=str,
                       help='Input file containing RNA sequence (FASTA or plain text)')

    parser.add_argument('--output', '-o', type=str,
                        help='Output file to save results (default: stdout)')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Enable verbose output')

    args = parser.parse_args()

    # Get sequence
    if args.sequence:
        sequence = args.sequence
        if args.verbose:
            print(f"Processing input sequence: {sequence[:50]}{'...' if len(sequence) > 50 else ''}")
    else:
        if args.verbose:
            print(f"Reading sequence from file: {args.input}")
        sequence = read_sequence_file(args.input)

    try:
        # Predict structure
        structure, mfe = predict_mfe_structure(sequence)

        # Format output
        result = f"Sequence: {sequence}\n"
        result += f"Structure: {structure}\n"
        result += f"MFE: {mfe:.2f} kcal/mol\n"
        result += f"Length: {len(sequence)} nucleotides\n"

        if args.verbose:
            result += f"\nDetailed Information:\n"
            result += f"- Algorithm: Vienna RNA fold (MFE)\n"
            result += f"- Structure notation: Dot-bracket\n"
            result += f"- Energy model: Turner 2004\n"
            result += f"- Temperature: 37°C\n"

        # Output results
        if args.output:
            with open(args.output, 'w') as f:
                f.write(result)
            if args.verbose:
                print(f"Results saved to: {args.output}")
        else:
            print(result)

    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error predicting structure: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()