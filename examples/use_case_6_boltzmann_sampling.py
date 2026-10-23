#!/usr/bin/env python3
"""
Use Case 6: Boltzmann Sampling of RNA Structures

This script performs Boltzmann sampling to generate RNA structures according to
their thermodynamic probabilities. Useful for exploring the structure ensemble.

Features:
- Boltzmann sampling from equilibrium ensemble
- Multiple sampling methods (full-length, sub-structures)
- Non-redundant sampling
- Statistics on sampled structures

Example:
    python examples/use_case_6_boltzmann_sampling.py --sequence "UGGGAAUAGUCUCUUCCGAGUCUCGCGGGCGACGGGCGAUCUUCGAAAGUGGAAUCCGUACUUAUACCGCCUGUGCGGACUACUAUCCUGACCACAUAGU"
    python examples/use_case_6_boltzmann_sampling.py --input examples/data/simple_rna.seq --num-samples 100
"""

import RNA
import argparse
import sys
import math
from pathlib import Path
from collections import Counter
import random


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


class StructureCollector:
    """Collector class for sampled structures."""

    def __init__(self):
        self.structures = []

    def store_structure(self, structure, data):
        """Callback function to store sampled structures."""
        if structure:
            self.structures.append(structure)


def boltzmann_sampling(sequence, num_samples=100, method='full', sub_length=None, non_redundant=False):
    """
    Perform Boltzmann sampling of RNA structures.

    Args:
        sequence (str): RNA sequence
        num_samples (int): Number of structures to sample
        method (str): Sampling method ('full', 'sub', 'callback')
        sub_length (int): Length for sub-structure sampling
        non_redundant (bool): Use non-redundant sampling

    Returns:
        dict: Results including sampled structures and statistics
    """
    validate_rna_sequence(sequence)

    # Create model details with unique ML decomposition
    md = RNA.md()
    md.uniq_ML = 1

    # Create fold compound
    fc = RNA.fold_compound(sequence, md)

    # Compute MFE for rescaling
    mfe_struct, mfe = fc.mfe()

    # Rescale Boltzmann factors
    fc.exp_params_rescale(mfe)

    # Compute partition function to fill DP matrices
    pf_struct, pf = fc.pf()

    sampled_structures = []

    if method == 'full':
        # Sample full-length structures
        if non_redundant:
            # Non-redundant sampling
            structures = fc.pbacktrack(num_samples, RNA.PBACKTRACK_NON_REDUNDANT)
        else:
            # Standard sampling
            structures = fc.pbacktrack(num_samples)

        sampled_structures = list(structures)

    elif method == 'sub' and sub_length:
        # Sample sub-structures
        if non_redundant:
            structures = fc.pbacktrack5(num_samples, sub_length, RNA.PBACKTRACK_NON_REDUNDANT)
        else:
            structures = fc.pbacktrack5(num_samples, sub_length)

        sampled_structures = list(structures)

    elif method == 'callback':
        # Use callback mode
        collector = StructureCollector()
        if non_redundant:
            fc.pbacktrack(num_samples, collector.store_structure, collector, RNA.PBACKTRACK_NON_REDUNDANT)
        else:
            fc.pbacktrack(num_samples, collector.store_structure, collector)

        sampled_structures = collector.structures

    # Calculate statistics
    structure_counts = Counter(sampled_structures)
    unique_structures = len(structure_counts)
    most_common = structure_counts.most_common(10)

    # Calculate energies for top structures
    top_structures_with_energies = []
    for struct, count in most_common:
        energy = fc.eval_structure(struct)
        frequency = count / len(sampled_structures)
        top_structures_with_energies.append({
            'structure': struct,
            'count': count,
            'frequency': frequency,
            'energy': energy
        })

    results = {
        'sequence': sequence,
        'length': len(sequence),
        'mfe_structure': mfe_struct,
        'mfe_energy': mfe,
        'pf_structure': pf_struct,
        'partition_function': pf,
        'num_samples_requested': num_samples,
        'num_samples_obtained': len(sampled_structures),
        'unique_structures': unique_structures,
        'method': method,
        'non_redundant': non_redundant,
        'sub_length': sub_length,
        'sampled_structures': sampled_structures,
        'structure_counts': dict(structure_counts),
        'top_structures': top_structures_with_energies
    }

    return results


def analyze_structural_diversity(sampled_structures, sequence):
    """Analyze diversity metrics of sampled structures."""
    if not sampled_structures:
        return {}

    # Calculate base pair diversities
    all_base_pairs = set()
    structure_base_pairs = []

    for struct in sampled_structures:
        bp_set = set()
        stack = []
        for i, char in enumerate(struct):
            if char == '(':
                stack.append(i)
            elif char == ')' and stack:
                j = stack.pop()
                bp_set.add((j, i))

        structure_base_pairs.append(bp_set)
        all_base_pairs.update(bp_set)

    # Calculate diversity metrics
    total_possible_pairs = len(all_base_pairs)

    if total_possible_pairs == 0:
        return {'diversity_score': 0.0, 'average_bp_count': 0.0}

    # Average base pairs per structure
    avg_bp_count = sum(len(bp_set) for bp_set in structure_base_pairs) / len(structure_base_pairs)

    # Diversity score (entropy-based)
    pair_frequencies = {}
    for bp_set in structure_base_pairs:
        for bp in all_base_pairs:
            pair_frequencies[bp] = pair_frequencies.get(bp, 0) + (1 if bp in bp_set else 0)

    # Normalize frequencies
    n_structures = len(structure_base_pairs)
    diversity_score = 0.0
    for bp, count in pair_frequencies.items():
        if count > 0:
            p = count / n_structures
            diversity_score += -p * math.log2(p) if p > 0 else 0

    diversity_metrics = {
        'total_possible_pairs': total_possible_pairs,
        'average_bp_count': avg_bp_count,
        'diversity_score': diversity_score,
        'structure_entropy': len(set(sampled_structures)) / len(sampled_structures)
    }

    return diversity_metrics


def main():
    parser = argparse.ArgumentParser(
        description="Perform Boltzmann sampling of RNA secondary structures",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --sequence "UGGGAAUAGUCUCUUCCGAGUCUCGCGGGCGACGGGCGAUCUUCGAAAGUGGAAUCCGUACUUAUACCGCCUGUGCGGACUACUAUCCUGACCACAUAGU"
  %(prog)s --input examples/data/simple_rna.seq --num-samples 100 --method sub --sub-length 30
  %(prog)s --sequence "GAGUAGUGGAACCAGGCUAUGUUUGUGACUCGCAGACUAACA" --non-redundant --show-diversity

Sampling Methods:
  - full: Sample full-length structures (default)
  - sub: Sample sub-structures of specified length
  - callback: Use callback-based sampling (for large datasets)
        """
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--sequence', '-s', type=str,
                       help='RNA sequence for Boltzmann sampling')
    group.add_argument('--input', '-i', type=str,
                       help='Input file containing RNA sequence')

    parser.add_argument('--num-samples', '-n', type=int, default=100,
                        help='Number of structures to sample (default: 100)')
    parser.add_argument('--method', '-m', choices=['full', 'sub', 'callback'],
                        default='full', help='Sampling method (default: full)')
    parser.add_argument('--sub-length', type=int,
                        help='Sub-structure length (required for sub method)')
    parser.add_argument('--non-redundant', action='store_true',
                        help='Use non-redundant sampling')
    parser.add_argument('--output', '-o', type=str,
                        help='Output file to save results (default: stdout)')
    parser.add_argument('--show-diversity', action='store_true',
                        help='Show structural diversity analysis')
    parser.add_argument('--show-top', type=int, default=10,
                        help='Number of top structures to show (default: 10)')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Enable verbose output')

    args = parser.parse_args()

    # Validate arguments
    if args.method == 'sub' and not args.sub_length:
        parser.error("--sub-length is required when using 'sub' method")

    try:
        # Get sequence
        if args.sequence:
            sequence = args.sequence
            if args.verbose:
                print(f"Processing input sequence: {sequence[:50]}{'...' if len(sequence) > 50 else ''}")
        else:
            if args.verbose:
                print(f"Reading sequence from file: {args.input}")
            sequence = read_sequence_file(args.input)

        if args.verbose:
            print(f"Performing Boltzmann sampling with {args.num_samples} samples...")

        # Perform Boltzmann sampling
        results = boltzmann_sampling(
            sequence,
            num_samples=args.num_samples,
            method=args.method,
            sub_length=args.sub_length,
            non_redundant=args.non_redundant
        )

        # Format output
        output = []
        output.append("RNA Boltzmann Sampling Results")
        output.append("=" * 40)
        output.append("")

        output.append("Input Information:")
        output.append(f"  Sequence: {results['sequence']}")
        output.append(f"  Length: {results['length']} nucleotides")
        output.append("")

        output.append("Reference Structures:")
        output.append(f"  MFE structure: {results['mfe_structure']}")
        output.append(f"  MFE energy: {results['mfe_energy']:.2f} kcal/mol")
        output.append(f"  PF structure: {results['pf_structure']}")
        output.append(f"  Partition function: {results['partition_function']:.2f} kcal/mol")
        output.append("")

        output.append("Sampling Results:")
        output.append(f"  Samples requested: {results['num_samples_requested']}")
        output.append(f"  Samples obtained: {results['num_samples_obtained']}")
        output.append(f"  Unique structures: {results['unique_structures']}")
        output.append(f"  Method: {results['method']}")
        output.append(f"  Non-redundant: {results['non_redundant']}")
        if results['sub_length']:
            output.append(f"  Sub-structure length: {results['sub_length']}")
        output.append("")

        output.append(f"Top {min(args.show_top, len(results['top_structures']))} Most Frequent Structures:")
        for i, struct_info in enumerate(results['top_structures'][:args.show_top]):
            output.append(f"  {i+1:2d}. {struct_info['structure']} "
                         f"(count: {struct_info['count']}, "
                         f"freq: {struct_info['frequency']:.3f}, "
                         f"energy: {struct_info['energy']:.2f} kcal/mol)")
        output.append("")

        if args.show_diversity:
            diversity = analyze_structural_diversity(results['sampled_structures'], sequence)
            output.append("Structural Diversity Analysis:")
            output.append(f"  Total possible base pairs: {diversity.get('total_possible_pairs', 0)}")
            output.append(f"  Average base pairs per structure: {diversity.get('average_bp_count', 0):.2f}")
            output.append(f"  Structure entropy: {diversity.get('structure_entropy', 0):.4f}")
            output.append(f"  Diversity score: {diversity.get('diversity_score', 0):.4f}")
            output.append("")

        if args.verbose:
            output.append("Algorithm Details:")
            output.append("- Boltzmann sampling: McCaskill 1990 + stochastic backtracking")
            output.append("- Energy model: Turner 2004")
            output.append("- Temperature: 37°C")
            output.append("- Unique ML decomposition: Enabled")
            output.append("- Partition function rescaling: Based on MFE")

        # Join and output
        result_text = '\n'.join(output)

        if args.output:
            with open(args.output, 'w') as f:
                f.write(result_text)
            if args.verbose:
                print(f"Results saved to: {args.output}")
        else:
            print(result_text)

    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error performing Boltzmann sampling: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()