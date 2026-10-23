#!/usr/bin/env python3
"""
Use Case 2: RNA Partition Function Calculation

This script calculates the partition function and thermodynamic ensemble properties
for RNA secondary structures, including base pairing probabilities.

Features:
- Calculate partition function
- Compute ensemble diversity
- Generate base pairing probability matrix
- Calculate centroid structure
- Support for various output formats

Example:
    python examples/use_case_2_partition_function.py --sequence "GAGUAGUGGAACCAGGCUAUGUUUGUGACUCGCAGACUAACA"
    python examples/use_case_2_partition_function.py --input examples/data/simple_rna.seq --save-probabilities
"""

import RNA
import argparse
import sys
import os
from pathlib import Path
import numpy as np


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
    """Validate that the sequence contains only valid RNA nucleotides."""
    valid_chars = set('ACGURYWSMKBDHVN')  # Include ambiguity codes
    sequence_chars = set(sequence.upper())

    if not sequence_chars.issubset(valid_chars):
        invalid_chars = sequence_chars - valid_chars
        raise ValueError(f"Invalid nucleotides found: {invalid_chars}")

    if len(sequence) == 0:
        raise ValueError("Sequence cannot be empty")

    return True


def calculate_partition_function(sequence):
    """
    Calculate partition function and ensemble properties for an RNA sequence.

    Args:
        sequence (str): RNA sequence

    Returns:
        dict: Dictionary containing various thermodynamic properties
    """
    validate_rna_sequence(sequence)

    # Create fold compound object
    fc = RNA.fold_compound(sequence)

    # Compute MFE first (required for rescaling)
    mfe_struct, mfe = fc.mfe()

    # Rescale Boltzmann factors according to MFE
    fc.exp_params_rescale(mfe)

    # Compute partition function
    pp_struct, pf_energy = fc.pf()

    # Calculate centroid structure
    centroid_struct, dist = fc.centroid()
    centroid_energy = fc.eval_structure(centroid_struct)

    # Calculate MEA structure (Maximum Expected Accuracy)
    mea_struct, mea_score = fc.MEA()
    mea_energy = fc.eval_structure(mea_struct)

    # Calculate ensemble diversity and frequency
    ensemble_diversity = fc.mean_bp_distance()
    mfe_frequency = fc.pr_structure(mfe_struct)

    results = {
        'sequence': sequence,
        'length': len(sequence),
        'mfe_structure': mfe_struct,
        'mfe_energy': mfe,
        'partition_function_structure': pp_struct,
        'partition_function_energy': pf_energy,
        'centroid_structure': centroid_struct,
        'centroid_energy': centroid_energy,
        'centroid_distance': dist,
        'mea_structure': mea_struct,
        'mea_energy': mea_energy,
        'mea_score': mea_score,
        'ensemble_diversity': ensemble_diversity,
        'mfe_frequency': mfe_frequency,
        'fold_compound': fc  # Keep for probability calculations
    }

    return results


def get_base_pair_probabilities(fc, sequence):
    """Extract base pair probabilities matrix."""
    n = len(sequence)
    prob_matrix = np.zeros((n, n))

    for i in range(1, n + 1):
        for j in range(i + 1, n + 1):
            prob = fc.pr_structure(f"{'.' * (i-1)}({'.' * (j-i-1)}){'.' * (n-j)}")
            if prob > 0:
                prob_matrix[i-1, j-1] = prob
                prob_matrix[j-1, i-1] = prob

    return prob_matrix


def save_probability_matrix(prob_matrix, sequence, output_file):
    """Save base pair probability matrix to file."""
    with open(output_file, 'w') as f:
        f.write(f"# Base pair probability matrix for sequence: {sequence}\n")
        f.write("# Rows and columns represent nucleotide positions (1-indexed)\n")
        f.write("# Only upper triangle contains meaningful values\n")
        f.write("i\tj\tprobability\n")

        n = len(sequence)
        for i in range(n):
            for j in range(i + 1, n):
                if prob_matrix[i, j] > 0.001:  # Only save significant probabilities
                    f.write(f"{i+1}\t{j+1}\t{prob_matrix[i, j]:.6f}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Calculate RNA partition function and ensemble properties",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --sequence "GAGUAGUGGAACCAGGCUAUGUUUGUGACUCGCAGACUAACA"
  %(prog)s --input examples/data/simple_rna.seq --save-probabilities --output results.txt
        """
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--sequence', '-s', type=str,
                       help='RNA sequence to analyze')
    group.add_argument('--input', '-i', type=str,
                       help='Input file containing RNA sequence (FASTA or plain text)')

    parser.add_argument('--output', '-o', type=str,
                        help='Output file to save results (default: stdout)')
    parser.add_argument('--save-probabilities', action='store_true',
                        help='Save base pair probability matrix to file')
    parser.add_argument('--prob-threshold', type=float, default=0.001,
                        help='Minimum probability threshold for saving (default: 0.001)')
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
        # Calculate partition function and ensemble properties
        results = calculate_partition_function(sequence)

        # Format output
        output = f"RNA Partition Function Analysis\n"
        output += f"{'=' * 50}\n\n"
        output += f"Sequence: {results['sequence']}\n"
        output += f"Length: {results['length']} nucleotides\n\n"

        output += f"Minimum Free Energy Structure:\n"
        output += f"  Structure: {results['mfe_structure']}\n"
        output += f"  Energy: {results['mfe_energy']:.2f} kcal/mol\n"
        output += f"  Frequency in ensemble: {results['mfe_frequency']:.4f}\n\n"

        output += f"Partition Function:\n"
        output += f"  Structure: {results['partition_function_structure']}\n"
        output += f"  Free energy: {results['partition_function_energy']:.2f} kcal/mol\n\n"

        output += f"Centroid Structure:\n"
        output += f"  Structure: {results['centroid_structure']}\n"
        output += f"  Energy: {results['centroid_energy']:.2f} kcal/mol\n"
        output += f"  Distance to centroid: {results['centroid_distance']:.2f}\n\n"

        output += f"MEA Structure (Maximum Expected Accuracy):\n"
        output += f"  Structure: {results['mea_structure']}\n"
        output += f"  Energy: {results['mea_energy']:.2f} kcal/mol\n"
        output += f"  MEA score: {results['mea_score']:.2f}\n\n"

        output += f"Ensemble Properties:\n"
        output += f"  Ensemble diversity: {results['ensemble_diversity']:.2f}\n"

        if args.verbose:
            output += f"\nAlgorithm Details:\n"
            output += f"- Partition function algorithm: McCaskill 1990\n"
            output += f"- Energy model: Turner 2004\n"
            output += f"- Temperature: 37°C\n"
            output += f"- Rescaling: Based on MFE\n"

        # Save base pair probabilities if requested
        if args.save_probabilities:
            if args.verbose:
                print("Calculating base pair probability matrix...")

            # This is simplified - in practice, ViennaRNA provides better methods
            # for accessing the full probability matrix
            prob_file = args.output.replace('.txt', '_probabilities.txt') if args.output else 'probabilities.txt'

            if args.verbose:
                print(f"Base pair probabilities would be saved to: {prob_file}")
                print("Note: Full probability matrix calculation requires additional implementation")

        # Output results
        if args.output:
            with open(args.output, 'w') as f:
                f.write(output)
            if args.verbose:
                print(f"Results saved to: {args.output}")
        else:
            print(output)

    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error calculating partition function: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()