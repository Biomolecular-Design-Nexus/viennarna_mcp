#!/usr/bin/env python3
"""
Use Case 3: Suboptimal RNA Structure Prediction

This script generates all RNA secondary structures within a specified energy range
of the minimum free energy structure. Useful for exploring the structure ensemble.

Features:
- Generate suboptimal structures within energy range
- Customizable energy threshold
- Output in FASTA-like format
- Statistics on structure diversity

Example:
    python examples/use_case_3_suboptimal_structures.py --sequence "GGGGAAAACCCC" --energy-range 5.0
    python examples/use_case_3_suboptimal_structures.py --input examples/data/simple_rna.seq --energy-range 3.0
    (Use a single short sequence: read_sequence_file rejects multi-sequence
     files such as rnafold.seq, which holds three sequences.)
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
    """Validate that the sequence contains only valid RNA nucleotides."""
    valid_chars = set('ACGURYWSMKBDHVN')  # Include ambiguity codes
    sequence_chars = set(sequence.upper())

    if not sequence_chars.issubset(valid_chars):
        invalid_chars = sequence_chars - valid_chars
        raise ValueError(f"Invalid nucleotides found: {invalid_chars}")

    if len(sequence) == 0:
        raise ValueError("Sequence cannot be empty")

    return True


class SuboptimalCollector:
    """Collector class for suboptimal structures."""

    def __init__(self, sequence):
        self.sequence = sequence
        self.structures = []
        self.counter = 1

    def add_structure(self, structure, energy, data):
        """Callback function to collect suboptimal structures."""
        if structure is not None:
            self.structures.append({
                'id': self.counter,
                'structure': structure,
                'energy': energy,
                'sequence': self.sequence
            })
            self.counter += 1


def generate_suboptimal_structures(sequence, energy_range_kcal=5.0, max_structures=1000):
    """
    Generate suboptimal structures within specified energy range.

    Args:
        sequence (str): RNA sequence
        energy_range_kcal (float): Energy range in kcal/mol above MFE
        max_structures (int): Maximum number of structures to generate

    Returns:
        dict: Results including structures and statistics
    """
    validate_rna_sequence(sequence)

    # Set global switch for unique ML decomposition (recommended for subopt)
    RNA.cvar.uniq_ML = 1

    # Create fold compound
    fc = RNA.fold_compound(sequence)

    # Get MFE for reference
    mfe_struct, mfe_energy = fc.mfe()

    # Prepare collector
    collector = SuboptimalCollector(sequence)

    # Convert energy range from kcal/mol to dacal/mol (ViennaRNA internal units)
    energy_range_dacal = int(energy_range_kcal * 100)

    # Generate suboptimal structures
    # Use callback function to collect structures
    fc.subopt_cb(energy_range_dacal, collector.add_structure, None)

    # Limit number of structures if too many
    if len(collector.structures) > max_structures:
        print(f"Warning: Found {len(collector.structures)} structures, limiting to {max_structures}")
        collector.structures = collector.structures[:max_structures]

    # Calculate statistics
    energies = [s['energy'] for s in collector.structures]
    unique_structures = set(s['structure'] for s in collector.structures)

    results = {
        'sequence': sequence,
        'length': len(sequence),
        'mfe_structure': mfe_struct,
        'mfe_energy': mfe_energy,
        'energy_range_kcal': energy_range_kcal,
        'structures': collector.structures,
        'num_structures': len(collector.structures),
        'num_unique_structures': len(unique_structures),
        'energy_min': min(energies) if energies else None,
        'energy_max': max(energies) if energies else None,
        'energy_avg': sum(energies) / len(energies) if energies else None
    }

    return results


def format_structure_output(results, output_format='fasta'):
    """Format the suboptimal structures for output."""
    output = []

    if output_format == 'fasta':
        # Header information
        output.append(f"# Suboptimal structures for sequence: {results['sequence']}")
        output.append(f"# Length: {results['length']} nucleotides")
        output.append(f"# Energy range: {results['energy_range_kcal']:.1f} kcal/mol above MFE")
        output.append(f"# MFE: {results['mfe_energy']:.2f} kcal/mol")
        output.append(f"# Total structures found: {results['num_structures']}")
        output.append(f"# Unique structures: {results['num_unique_structures']}")
        output.append("")

        # Structures in FASTA-like format
        for struct in results['structures']:
            output.append(f">subopt_{struct['id']:04d} energy={struct['energy']:.2f}")
            output.append(struct['sequence'])
            output.append(struct['structure'])
            output.append("")

    elif output_format == 'table':
        # Tabular format
        output.append("ID\tStructure\tEnergy(kcal/mol)\tDelta_E")
        for struct in results['structures']:
            delta_e = struct['energy'] - results['mfe_energy']
            output.append(f"{struct['id']}\t{struct['structure']}\t{struct['energy']:.2f}\t{delta_e:.2f}")

    elif output_format == 'summary':
        # Summary only
        output.append(f"Suboptimal Structure Analysis Summary")
        output.append(f"{'=' * 40}")
        output.append(f"Sequence: {results['sequence']}")
        output.append(f"Length: {results['length']} nucleotides")
        output.append(f"Energy range: {results['energy_range_kcal']:.1f} kcal/mol")
        output.append(f"MFE: {results['mfe_energy']:.2f} kcal/mol")
        output.append(f"Total structures: {results['num_structures']}")
        output.append(f"Unique structures: {results['num_unique_structures']}")
        if results['energy_min'] is not None:
            output.append(f"Energy range: {results['energy_min']:.2f} to {results['energy_max']:.2f} kcal/mol")
            output.append(f"Average energy: {results['energy_avg']:.2f} kcal/mol")

    return '\n'.join(output)


def main():
    parser = argparse.ArgumentParser(
        description="Generate suboptimal RNA secondary structures",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --sequence "GGGGAAAACCCC" --energy-range 5.0
  %(prog)s --input examples/data/simple_rna.seq --energy-range 3.0 --max-structures 500
  %(prog)s --sequence "GAGUAGUGGAACCAGGCUAUGUUUGUGACUCGCAGACUAACA" --format table
        """
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--sequence', '-s', type=str,
                       help='RNA sequence to analyze')
    group.add_argument('--input', '-i', type=str,
                       help='Input file containing RNA sequence (FASTA or plain text)')

    parser.add_argument('--energy-range', '-e', type=float, default=5.0,
                        help='Energy range in kcal/mol above MFE (default: 5.0)')
    parser.add_argument('--max-structures', '-m', type=int, default=1000,
                        help='Maximum number of structures to output (default: 1000)')
    parser.add_argument('--format', '-f', choices=['fasta', 'table', 'summary'],
                        default='fasta', help='Output format (default: fasta)')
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
        if args.verbose:
            print(f"Generating suboptimal structures within {args.energy_range} kcal/mol of MFE...")

        # Generate suboptimal structures
        results = generate_suboptimal_structures(
            sequence,
            energy_range_kcal=args.energy_range,
            max_structures=args.max_structures
        )

        if args.verbose:
            print(f"Found {results['num_structures']} structures ({results['num_unique_structures']} unique)")

        # Format output
        output = format_structure_output(results, args.format)

        if args.verbose and args.format != 'summary':
            # Add verbose information
            verbose_info = f"\nAlgorithm Details:\n"
            verbose_info += f"- Suboptimal folding: Wuchty et al. 1999\n"
            verbose_info += f"- Energy model: Turner 2004\n"
            verbose_info += f"- Temperature: 37°C\n"
            verbose_info += f"- Unique ML decomposition: Enabled\n"
            output += verbose_info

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
        print(f"Error generating suboptimal structures: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()