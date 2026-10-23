#!/usr/bin/env python3
"""
Use Case 5: RNA Secondary Structure Comparison

This script compares two RNA secondary structures and calculates various
distance metrics to quantify structural similarity/differences.

Features:
- Compare two secondary structures
- Calculate multiple distance metrics
- Structural alignment and visualization
- Support for different structure formats

Example:
    python examples/use_case_5_structure_comparison.py --struct1 "(((..)))" --struct2 "((....))"
    python examples/use_case_5_structure_comparison.py --file1 examples/data/structure1.db --file2 examples/data/structure2.db
"""

import RNA
import argparse
import sys
from pathlib import Path
import re


def read_structure_file(filepath):
    """Read structure from file. Supports various formats."""
    try:
        with open(filepath, 'r') as f:
            content = f.read().strip()

        # Handle different formats
        lines = content.split('\n')

        # Look for structure line (contains only ().- characters)
        structure = None
        sequence = None

        for line in lines:
            line = line.strip()
            if not line or line.startswith('#') or line.startswith('>'):
                continue

            # Check if line looks like a structure (dot-bracket notation)
            if re.match(r'^[().]+$', line):
                structure = line
            # Check if line looks like a sequence
            elif re.match(r'^[ACGURYWSMKBDHVN]+$', line, re.IGNORECASE):
                sequence = line.upper()

        if not structure:
            raise ValueError("No valid structure found in file (expected dot-bracket notation)")

        return structure, sequence

    except FileNotFoundError:
        print(f"Error: File '{filepath}' not found.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading structure file '{filepath}': {e}", file=sys.stderr)
        sys.exit(1)


def validate_structure(structure):
    """Validate dot-bracket structure notation."""
    if not structure:
        raise ValueError("Structure cannot be empty")

    # Check for valid characters
    valid_chars = set('().-')
    structure_chars = set(structure)
    if not structure_chars.issubset(valid_chars):
        invalid_chars = structure_chars - valid_chars
        raise ValueError(f"Invalid characters in structure: {invalid_chars}")

    # Check bracket balance
    balance = 0
    for char in structure:
        if char == '(':
            balance += 1
        elif char == ')':
            balance -= 1
            if balance < 0:
                raise ValueError("Unbalanced brackets: ')' without matching '('")

    if balance != 0:
        raise ValueError("Unbalanced brackets: unmatched '(' characters")

    return True


def calculate_structure_distances(struct1, struct2):
    """
    Calculate various distance metrics between two RNA structures.

    Args:
        struct1, struct2 (str): RNA structures in dot-bracket notation

    Returns:
        dict: Dictionary containing various distance metrics
    """
    validate_structure(struct1)
    validate_structure(struct2)

    if len(struct1) != len(struct2):
        raise ValueError(f"Structures must have same length: {len(struct1)} vs {len(struct2)}")

    # Calculate base pair sets
    bp1 = get_base_pairs(struct1)
    bp2 = get_base_pairs(struct2)

    # Basic distance metrics
    bp_distance = len(bp1.symmetric_difference(bp2))  # Base pair distance
    common_bp = len(bp1.intersection(bp2))
    total_bp = len(bp1.union(bp2))

    # Tree edit distance (simplified approximation)
    tree_distance = calculate_tree_distance(struct1, struct2)

    # Mountain distance (using ViennaRNA if available)
    try:
        mountain_distance = RNA.bp_distance(struct1, struct2)
    except:
        mountain_distance = bp_distance  # Fallback

    # Calculate similarity metrics
    jaccard_similarity = common_bp / total_bp if total_bp > 0 else 1.0
    sensitivity = common_bp / len(bp1) if len(bp1) > 0 else 0.0
    specificity = common_bp / len(bp2) if len(bp2) > 0 else 0.0
    f1_score = 2 * sensitivity * specificity / (sensitivity + specificity) if (sensitivity + specificity) > 0 else 0.0

    results = {
        'structure1': struct1,
        'structure2': struct2,
        'length': len(struct1),
        'bp_count1': len(bp1),
        'bp_count2': len(bp2),
        'common_bp': common_bp,
        'bp_distance': bp_distance,
        'tree_distance': tree_distance,
        'mountain_distance': mountain_distance,
        'jaccard_similarity': jaccard_similarity,
        'sensitivity': sensitivity,
        'specificity': specificity,
        'f1_score': f1_score,
        'base_pairs1': sorted(list(bp1)),
        'base_pairs2': sorted(list(bp2))
    }

    return results


def get_base_pairs(structure):
    """Extract base pairs from dot-bracket structure."""
    pairs = set()
    stack = []

    for i, char in enumerate(structure):
        if char == '(':
            stack.append(i)
        elif char == ')':
            if stack:
                j = stack.pop()
                pairs.add((j, i))

    return pairs


def calculate_tree_distance(struct1, struct2):
    """
    Calculate simplified tree edit distance between structures.
    This is an approximation of the full tree edit distance.
    """
    # Convert structures to nested representation
    def structure_to_tree(structure):
        tree = []
        stack = [tree]
        for char in structure:
            if char == '(':
                new_branch = []
                stack[-1].append(new_branch)
                stack.append(new_branch)
            elif char == ')':
                if len(stack) > 1:
                    stack.pop()
            # '.' characters don't affect tree structure

        return tree

    tree1 = structure_to_tree(struct1)
    tree2 = structure_to_tree(struct2)

    # Simple approximation: count structural differences
    bp1 = get_base_pairs(struct1)
    bp2 = get_base_pairs(struct2)

    # Tree distance approximation based on paired/unpaired differences
    diff = 0
    for i in range(len(struct1)):
        c1, c2 = struct1[i], struct2[i]
        if (c1 in '()' and c2 == '.') or (c1 == '.' and c2 in '()'):
            diff += 1

    return diff


def visualize_comparison(struct1, struct2):
    """Create a simple text visualization of structure comparison."""
    lines = []
    lines.append("Structure Comparison:")
    lines.append(f"Structure 1: {struct1}")
    lines.append(f"Structure 2: {struct2}")

    # Show differences
    diff_line = ""
    for i in range(len(struct1)):
        if struct1[i] == struct2[i]:
            diff_line += " "
        else:
            diff_line += "^"

    if "^" in diff_line:
        lines.append(f"Differences: {diff_line}")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Compare RNA secondary structures and calculate distance metrics",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --struct1 "(((..)))" --struct2 "((....))"
  %(prog)s --file1 examples/data/structure1.db --file2 examples/data/structure2.db
  %(prog)s --struct1 "((...))" --struct2 "......." --show-details

Distance Metrics:
  - Base Pair Distance: Number of different base pairs
  - Tree Distance: Structural tree edit distance (approximation)
  - Mountain Distance: ViennaRNA bp_distance function
  - Jaccard Similarity: Intersection over union of base pairs
  - Sensitivity: True positive rate (recall)
  - Specificity: Positive predictive value (precision)
  - F1 Score: Harmonic mean of sensitivity and specificity
        """
    )

    # Structure input options
    struct_group = parser.add_mutually_exclusive_group(required=True)
    struct_group.add_argument('--struct1', type=str,
                              help='First structure in dot-bracket notation')
    struct_group.add_argument('--file1', type=str,
                              help='File containing first structure')

    parser.add_argument('--struct2', type=str,
                        help='Second structure in dot-bracket notation')
    parser.add_argument('--file2', type=str,
                        help='File containing second structure')

    parser.add_argument('--output', '-o', type=str,
                        help='Output file to save results (default: stdout)')
    parser.add_argument('--show-details', action='store_true',
                        help='Show detailed base pair information')
    parser.add_argument('--show-visualization', action='store_true',
                        help='Show text-based structure comparison')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Enable verbose output')

    args = parser.parse_args()

    try:
        # Get first structure
        if args.struct1:
            struct1 = args.struct1
            seq1 = None
        else:
            struct1, seq1 = read_structure_file(args.file1)

        # Get second structure
        if args.struct2:
            struct2 = args.struct2
            seq2 = None
        elif args.file2:
            struct2, seq2 = read_structure_file(args.file2)
        else:
            parser.error("Must provide either --struct2 or --file2 for second structure")

        if args.verbose:
            print(f"Comparing structures:")
            print(f"  Structure 1: {struct1}")
            print(f"  Structure 2: {struct2}")

        # Calculate distances
        results = calculate_structure_distances(struct1, struct2)

        # Format output
        output = []
        output.append("RNA Secondary Structure Comparison")
        output.append("=" * 45)
        output.append("")

        output.append("Input Structures:")
        output.append(f"  Structure 1: {results['structure1']}")
        output.append(f"  Structure 2: {results['structure2']}")
        output.append(f"  Length: {results['length']} nucleotides")
        output.append("")

        output.append("Base Pair Counts:")
        output.append(f"  Structure 1: {results['bp_count1']} base pairs")
        output.append(f"  Structure 2: {results['bp_count2']} base pairs")
        output.append(f"  Common base pairs: {results['common_bp']}")
        output.append("")

        output.append("Distance Metrics:")
        output.append(f"  Base pair distance: {results['bp_distance']}")
        output.append(f"  Tree edit distance: {results['tree_distance']}")
        output.append(f"  Mountain distance: {results['mountain_distance']}")
        output.append("")

        output.append("Similarity Metrics:")
        output.append(f"  Jaccard similarity: {results['jaccard_similarity']:.4f}")
        output.append(f"  Sensitivity (recall): {results['sensitivity']:.4f}")
        output.append(f"  Specificity (precision): {results['specificity']:.4f}")
        output.append(f"  F1 score: {results['f1_score']:.4f}")
        output.append("")

        if args.show_details:
            output.append("Base Pair Details:")
            output.append(f"  Structure 1 pairs: {results['base_pairs1']}")
            output.append(f"  Structure 2 pairs: {results['base_pairs2']}")

            # Find unique and common pairs
            bp1_set = set(results['base_pairs1'])
            bp2_set = set(results['base_pairs2'])
            unique1 = sorted(list(bp1_set - bp2_set))
            unique2 = sorted(list(bp2_set - bp1_set))
            common = sorted(list(bp1_set & bp2_set))

            if common:
                output.append(f"  Common pairs: {common}")
            if unique1:
                output.append(f"  Unique to structure 1: {unique1}")
            if unique2:
                output.append(f"  Unique to structure 2: {unique2}")
            output.append("")

        if args.show_visualization:
            visualization = visualize_comparison(struct1, struct2)
            output.append(visualization)
            output.append("")

        if args.verbose:
            output.append("Algorithm Details:")
            output.append("- Base pair distance: Symmetric difference of base pair sets")
            output.append("- Tree distance: Approximation based on paired/unpaired differences")
            output.append("- Mountain distance: ViennaRNA bp_distance function")
            output.append("- Jaccard similarity: |intersection| / |union|")
            output.append("- F1 score: 2 * precision * recall / (precision + recall)")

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
        print(f"Error comparing structures: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()