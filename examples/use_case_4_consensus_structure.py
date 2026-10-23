#!/usr/bin/env python3
"""
Use Case 4: Consensus Secondary Structure Prediction

This script predicts consensus secondary structures from multiple RNA sequence alignments.
It uses comparative sequence analysis to identify conserved structural elements.

Features:
- Process multiple sequence alignments
- Generate consensus structures
- Support various alignment formats (FASTA, Clustal, Stockholm)
- Comparative folding analysis

Example:
    python examples/use_case_4_consensus_structure.py --alignment examples/data/alignment_fasta.fa
    python examples/use_case_4_consensus_structure.py --sequences "SEQ1,SEQ2,SEQ3" --input-type manual
"""

import RNA
import argparse
import sys
from pathlib import Path
import re


def read_alignment_file(filepath):
    """Read alignment from file. Supports FASTA, Clustal, and Stockholm formats."""
    try:
        with open(filepath, 'r') as f:
            content = f.read().strip()

        sequences = []

        # Detect and parse format
        if content.startswith('CLUSTAL'):
            # Clustal format
            sequences = parse_clustal_format(content)
        elif content.startswith('# STOCKHOLM'):
            # Stockholm format
            sequences = parse_stockholm_format(content)
        elif content.startswith('>'):
            # FASTA format
            sequences = parse_fasta_format(content)
        else:
            # Try to parse as simple format (one sequence per line)
            lines = [line.strip() for line in content.split('\n') if line.strip()]
            sequences = [line.upper() for line in lines if not line.startswith('#')]

        if not sequences:
            raise ValueError("No sequences found in alignment file")

        return sequences

    except FileNotFoundError:
        print(f"Error: File '{filepath}' not found.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading alignment file '{filepath}': {e}", file=sys.stderr)
        sys.exit(1)


def parse_fasta_format(content):
    """Parse FASTA format alignment."""
    sequences = []
    current_seq = ""

    for line in content.split('\n'):
        line = line.strip()
        if line.startswith('>'):
            if current_seq:
                sequences.append(current_seq.upper())
                current_seq = ""
        else:
            current_seq += line

    if current_seq:
        sequences.append(current_seq.upper())

    return sequences


def parse_clustal_format(content):
    """Parse Clustal format alignment."""
    sequences = {}
    seq_order = []

    for line in content.split('\n'):
        line = line.strip()
        if not line or line.startswith('CLUSTAL') or line.startswith(' ') or '*' in line or ':' in line:
            continue

        parts = line.split()
        if len(parts) >= 2:
            seq_id = parts[0]
            seq_data = ''.join(parts[1:])

            if seq_id not in sequences:
                sequences[seq_id] = ""
                seq_order.append(seq_id)
            sequences[seq_id] += seq_data

    return [sequences[seq_id].upper() for seq_id in seq_order]


def parse_stockholm_format(content):
    """Parse Stockholm format alignment."""
    sequences = {}
    seq_order = []

    in_alignment = False
    for line in content.split('\n'):
        line = line.strip()

        if line.startswith('#') or not line:
            continue

        if line.startswith('//'):
            break

        in_alignment = True
        parts = line.split()
        if len(parts) >= 2:
            seq_id = parts[0]
            seq_data = parts[1]

            if seq_id not in sequences:
                sequences[seq_id] = ""
                seq_order.append(seq_id)
            sequences[seq_id] += seq_data

    return [sequences[seq_id].upper() for seq_id in seq_order]


def validate_alignment(sequences):
    """Validate RNA sequence alignment."""
    if not sequences:
        raise ValueError("No sequences provided")

    if len(sequences) < 2:
        raise ValueError("At least 2 sequences required for consensus structure prediction")

    # Check all sequences have the same length
    lengths = [len(seq) for seq in sequences]
    if len(set(lengths)) > 1:
        raise ValueError(f"All sequences must have the same length. Found lengths: {set(lengths)}")

    # Check for valid RNA characters (including gaps)
    valid_chars = set('ACGURYWSMKBDHVN-.')
    for i, seq in enumerate(sequences):
        seq_chars = set(seq.upper())
        if not seq_chars.issubset(valid_chars):
            invalid_chars = seq_chars - valid_chars
            raise ValueError(f"Invalid characters in sequence {i+1}: {invalid_chars}")

    return True


def predict_consensus_structure(sequences):
    """
    Predict consensus secondary structure from alignment.

    Args:
        sequences (list): List of aligned RNA sequences

    Returns:
        dict: Results including consensus sequence and structure
    """
    validate_alignment(sequences)

    # Generate consensus sequence
    consensus_seq = RNA.aln_consensus_sequence(sequences)

    # Predict consensus structure using comparative folding
    consensus_struct, mfe = RNA.alifold(sequences)

    # Calculate individual structures for comparison
    individual_results = []
    for i, seq in enumerate(sequences):
        # Remove gaps for individual folding
        clean_seq = seq.replace('-', '').replace('.', '')
        if clean_seq:
            struct, energy = RNA.fold(clean_seq)
            individual_results.append({
                'sequence': clean_seq,
                'structure': struct,
                'energy': energy,
                'original_gapped': seq
            })

    results = {
        'alignment': sequences,
        'num_sequences': len(sequences),
        'alignment_length': len(sequences[0]),
        'consensus_sequence': consensus_seq,
        'consensus_structure': consensus_struct,
        'consensus_energy': mfe,
        'individual_structures': individual_results
    }

    return results


def calculate_conservation_score(sequences):
    """Calculate position-wise conservation score."""
    if not sequences:
        return []

    length = len(sequences[0])
    conservation = []

    for pos in range(length):
        # Get nucleotides at this position (excluding gaps)
        nucs = [seq[pos] for seq in sequences if seq[pos] not in '-.' ]
        if nucs:
            # Calculate conservation as fraction of most common nucleotide
            nuc_counts = {}
            for nuc in nucs:
                nuc_counts[nuc] = nuc_counts.get(nuc, 0) + 1
            max_count = max(nuc_counts.values())
            conservation_score = max_count / len(nucs)
        else:
            conservation_score = 0.0

        conservation.append(conservation_score)

    return conservation


def main():
    parser = argparse.ArgumentParser(
        description="Predict consensus RNA secondary structure from alignment",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --alignment examples/data/alignment_fasta.fa
  %(prog)s --alignment examples/data/alignment_clustal.aln --format clustal
  %(prog)s --sequences "CUGCCUCACAACGUUUGUGCCUCAGUUACCCGUAGAUGUAGUGAGGGU,CUGCCUCACAACAUUUGUGCCUCAGUUACUCAUAGAUGUAGUGAGGGU,---CUCGACACCACU---GCCUCGGUUACCCAUCGGUGCAGUGCGGGU"

Supported alignment formats:
  - FASTA (default): Multiple sequences in FASTA format
  - Clustal: Clustal alignment format
  - Stockholm: Stockholm alignment format
  - Manual: Comma-separated sequences
        """
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--alignment', '-a', type=str,
                       help='Alignment file (FASTA, Clustal, Stockholm format)')
    group.add_argument('--sequences', '-s', type=str,
                       help='Comma-separated aligned sequences')

    parser.add_argument('--format', '-f', choices=['auto', 'fasta', 'clustal', 'stockholm'],
                        default='auto', help='Input format (default: auto-detect)')
    parser.add_argument('--output', '-o', type=str,
                        help='Output file to save results (default: stdout)')
    parser.add_argument('--show-individual', action='store_true',
                        help='Show individual structure predictions')
    parser.add_argument('--show-conservation', action='store_true',
                        help='Show sequence conservation scores')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Enable verbose output')

    args = parser.parse_args()

    try:
        # Get sequences
        if args.sequences:
            # Parse comma-separated sequences
            sequences = [seq.strip().upper() for seq in args.sequences.split(',')]
            if args.verbose:
                print(f"Processing {len(sequences)} manually provided sequences")
        else:
            if args.verbose:
                print(f"Reading alignment from file: {args.alignment}")
            sequences = read_alignment_file(args.alignment)

        if args.verbose:
            print(f"Alignment contains {len(sequences)} sequences of length {len(sequences[0])}")

        # Predict consensus structure
        results = predict_consensus_structure(sequences)

        # Format output
        output = []
        output.append("Consensus RNA Secondary Structure Prediction")
        output.append("=" * 50)
        output.append("")

        output.append("Alignment Information:")
        output.append(f"  Number of sequences: {results['num_sequences']}")
        output.append(f"  Alignment length: {results['alignment_length']}")
        output.append("")

        output.append("Consensus Results:")
        output.append(f"  Consensus sequence: {results['consensus_sequence']}")
        output.append(f"  Consensus structure: {results['consensus_structure']}")
        output.append(f"  Consensus energy: {results['consensus_energy']:.2f} kcal/mol")
        output.append("")

        if args.show_conservation:
            conservation = calculate_conservation_score(sequences)
            output.append("Sequence Conservation (per position):")
            for i, score in enumerate(conservation):
                output.append(f"  Position {i+1:3d}: {score:.3f}")
            output.append("")

        if args.show_individual:
            output.append("Individual Structure Predictions:")
            for i, result in enumerate(results['individual_structures']):
                output.append(f"  Sequence {i+1}:")
                output.append(f"    Gapped: {result['original_gapped']}")
                output.append(f"    Clean:  {result['sequence']}")
                output.append(f"    Structure: {result['structure']}")
                output.append(f"    Energy: {result['energy']:.2f} kcal/mol")
                output.append("")

        if args.verbose:
            output.append("Algorithm Details:")
            output.append("- Consensus prediction: RNAalifold (Hofacker et al. 2002)")
            output.append("- Energy model: Turner 2004 with covariance terms")
            output.append("- Temperature: 37°C")
            output.append("- Alignment scoring: Includes compensatory mutations")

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
        print(f"Error predicting consensus structure: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()