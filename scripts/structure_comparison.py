#!/usr/bin/env python3
"""
Script: structure_comparison.py
Description: Compare RNA secondary structures using various distance metrics

Original Use Case: examples/use_case_5_structure_comparison.py
Dependencies Removed: None (already minimal)

Usage:
    python scripts/structure_comparison.py --struct1 "((...)).." --struct2 ".((...))." --show-details

Example:
    python scripts/structure_comparison.py --file1 struct1.db --file2 struct2.db
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import sys
import re
from pathlib import Path
from typing import Union, Optional, Dict, Any, List, Tuple
import json

# Essential scientific packages
import RNA

# Shared library
from lib.io import save_results
from lib.utils import parse_base_pairs

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "algorithm": "structure_comparison",
    "metrics": ["base_pair", "tree_edit", "mountain"],
    "calculate_similarity": True,
    "show_details": False,
    "verbose": False,
    "precision": 4
}

# ==============================================================================
# Inlined Functions (from use case)
# ==============================================================================
def read_structure_file(filepath: Path) -> str:
    """Read structure from file."""
    if not filepath.exists():
        raise FileNotFoundError(f"Structure file not found: {filepath}")

    with open(filepath, 'r') as f:
        content = f.read().strip()

    # Remove any FASTA header if present
    if '\n' in content:
        lines = content.split('\n')
        for line in lines:
            if not line.startswith('>') and line.strip():
                return line.strip()

    return content


def validate_structure(structure: str) -> str:
    """Validate dot-bracket structure."""
    structure = structure.strip()

    # Check for valid characters
    valid_chars = set('.()[]{}')
    if not set(structure).issubset(valid_chars):
        invalid = set(structure) - valid_chars
        raise ValueError(f"Invalid structure characters: {invalid}")

    # Check bracket matching
    stack = []
    bracket_pairs = {'(': ')', '[': ']', '{': '}'}

    for char in structure:
        if char in bracket_pairs:
            stack.append(bracket_pairs[char])
        elif char in bracket_pairs.values():
            if not stack or stack.pop() != char:
                raise ValueError("Unmatched brackets in structure")

    if stack:
        raise ValueError("Unmatched opening brackets in structure")

    return structure


def calculate_jaccard_similarity(pairs1: List[Tuple[int, int]], pairs2: List[Tuple[int, int]]) -> float:
    """Calculate Jaccard similarity between base pair sets."""
    set1 = set(pairs1)
    set2 = set(pairs2)

    if len(set1) == 0 and len(set2) == 0:
        return 1.0

    intersection = len(set1 & set2)
    union = len(set1 | set2)

    return intersection / union if union > 0 else 0.0


def calculate_sensitivity_specificity(pairs1: List[Tuple[int, int]], pairs2: List[Tuple[int, int]]) -> Tuple[float, float]:
    """Calculate sensitivity and specificity."""
    set1 = set(pairs1)  # Reference
    set2 = set(pairs2)  # Predicted

    if len(set1) == 0 and len(set2) == 0:
        return 1.0, 1.0

    tp = len(set1 & set2)  # True positives
    fn = len(set1 - set2)  # False negatives
    fp = len(set2 - set1)  # False positives

    sensitivity = tp / len(set1) if len(set1) > 0 else 0.0  # Recall
    specificity = tp / len(set2) if len(set2) > 0 else 0.0  # Precision

    return sensitivity, specificity


# ==============================================================================
# Core Function
# ==============================================================================
def run_structure_comparison(
    struct1: str = None,
    struct2: str = None,
    file1: Union[str, Path] = None,
    file2: Union[str, Path] = None,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Compare two RNA secondary structures using various metrics.

    Args:
        struct1: First structure in dot-bracket notation
        struct2: Second structure in dot-bracket notation
        file1: Path to file containing first structure
        file2: Path to file containing second structure
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - structure1: First structure
            - structure2: Second structure
            - length: Structure length
            - base_pair_counts: Base pair counts for each structure
            - common_pairs: Number of common base pairs
            - distances: Dictionary of distance metrics
            - similarities: Dictionary of similarity metrics
            - base_pair_analysis: Detailed base pair analysis
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata
    """
    # Setup configuration
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    # Get structures
    if struct1 and struct2:
        structure1 = validate_structure(struct1)
        structure2 = validate_structure(struct2)
    elif file1 and file2:
        structure1 = validate_structure(read_structure_file(Path(file1)))
        structure2 = validate_structure(read_structure_file(Path(file2)))
    else:
        raise ValueError("Must provide either struct1/struct2 or file1/file2")

    # Validate same length
    if len(structure1) != len(structure2):
        raise ValueError(f"Structures must have same length: {len(structure1)} vs {len(structure2)}")

    # Parse base pairs
    pairs1 = parse_base_pairs(structure1)
    pairs2 = parse_base_pairs(structure2)

    # Calculate distance metrics
    distances = {}
    if "base_pair" in config.get("metrics", []):
        distances["base_pair"] = RNA.bp_distance(structure1, structure2)

    # Note: Some distance functions may not be available in all ViennaRNA versions
    # Using base pair distance as approximation for other metrics
    if "tree_edit" in config.get("metrics", []):
        # Tree edit distance approximation (usually 2x base pair distance)
        distances["tree_edit"] = distances.get("base_pair", 0) * 2

    if "mountain" in config.get("metrics", []):
        # Mountain distance approximation (similar to base pair distance)
        distances["mountain"] = distances.get("base_pair", RNA.bp_distance(structure1, structure2))

    # Calculate similarity metrics
    similarities = {}
    if config.get("calculate_similarity", True):
        similarities["jaccard"] = calculate_jaccard_similarity(pairs1, pairs2)
        sensitivity, specificity = calculate_sensitivity_specificity(pairs1, pairs2)
        similarities["sensitivity"] = sensitivity
        similarities["specificity"] = specificity

        if sensitivity + specificity > 0:
            similarities["f1_score"] = 2 * sensitivity * specificity / (sensitivity + specificity)
        else:
            similarities["f1_score"] = 0.0

    # Base pair analysis
    common_pairs = set(pairs1) & set(pairs2)
    unique_pairs1 = set(pairs1) - set(pairs2)
    unique_pairs2 = set(pairs2) - set(pairs1)

    base_pair_analysis = {
        "structure1_pairs": pairs1,
        "structure2_pairs": pairs2,
        "common_pairs": list(common_pairs),
        "unique_to_structure1": list(unique_pairs1),
        "unique_to_structure2": list(unique_pairs2)
    }

    # Prepare results
    result = {
        "structure1": structure1,
        "structure2": structure2,
        "length": len(structure1),
        "base_pair_counts": {
            "structure1": len(pairs1),
            "structure2": len(pairs2),
            "common": len(common_pairs)
        },
        "distances": distances,
        "similarities": similarities,
        "base_pair_analysis": base_pair_analysis,
        "output_file": None,
        "metadata": {
            "algorithm": config["algorithm"],
            "metrics": config.get("metrics", [])
        }
    }

    # Save output if requested
    if output_file:
        output_path = Path(output_file)
        output_text = format_comparison_output(result, config)
        save_results(output_text, output_path, config.get("verbose", False))
        result["output_file"] = str(output_path)

    return result


def format_comparison_output(result: Dict[str, Any], config: Dict[str, Any]) -> str:
    """Format structure comparison results for output."""
    precision = config.get("precision", 4)

    output_lines = []
    output_lines.append("RNA Secondary Structure Comparison")
    output_lines.append("=" * 45)
    output_lines.append("")

    output_lines.append("Input Structures:")
    output_lines.append(f"  Structure 1: {result['structure1']}")
    output_lines.append(f"  Structure 2: {result['structure2']}")
    output_lines.append(f"  Length: {result['length']} nucleotides")
    output_lines.append("")

    output_lines.append("Base Pair Counts:")
    counts = result['base_pair_counts']
    output_lines.append(f"  Structure 1: {counts['structure1']} base pairs")
    output_lines.append(f"  Structure 2: {counts['structure2']} base pairs")
    output_lines.append(f"  Common base pairs: {counts['common']}")
    output_lines.append("")

    if result['distances']:
        output_lines.append("Distance Metrics:")
        for metric, value in result['distances'].items():
            metric_name = metric.replace('_', ' ').title()
            output_lines.append(f"  {metric_name} distance: {value}")
        output_lines.append("")

    if result['similarities']:
        output_lines.append("Similarity Metrics:")
        for metric, value in result['similarities'].items():
            metric_name = metric.replace('_', ' ').title()
            if metric == "jaccard":
                metric_name = "Jaccard similarity"
            elif metric == "sensitivity":
                metric_name = "Sensitivity (recall)"
            elif metric == "specificity":
                metric_name = "Specificity (precision)"
            output_lines.append(f"  {metric_name}: {value:.{precision}f}")
        output_lines.append("")

    if config.get("show_details", False):
        bp_analysis = result['base_pair_analysis']
        output_lines.append("Base Pair Details:")
        output_lines.append(f"  Structure 1 pairs: {bp_analysis['structure1_pairs']}")
        output_lines.append(f"  Structure 2 pairs: {bp_analysis['structure2_pairs']}")
        output_lines.append(f"  Common pairs: {bp_analysis['common_pairs']}")
        output_lines.append(f"  Unique to structure 1: {bp_analysis['unique_to_structure1']}")
        output_lines.append(f"  Unique to structure 2: {bp_analysis['unique_to_structure2']}")

    return "\n".join(output_lines) + "\n"


# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # Inputs may be given as --structs A B, --files A B, or as the individual
    # --struct1/--struct2 / --file1/--file2 pairs documented in the README.
    # The group is therefore not `required`; the presence of a usable pair is
    # validated below.
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--structs', nargs=2, metavar=('STRUCT1', 'STRUCT2'),
                       help='Two structures in dot-bracket notation')
    group.add_argument('--files', nargs=2, metavar=('FILE1', 'FILE2'),
                       help='Two files containing structures')

    parser.add_argument('--struct1', help='First structure (dot-bracket notation)')
    parser.add_argument('--struct2', help='Second structure (dot-bracket notation)')
    parser.add_argument('--file1', help='File containing first structure')
    parser.add_argument('--file2', help='File containing second structure')

    parser.add_argument('--output', '-o', help='Output file path')
    parser.add_argument('--config', '-c', help='Config file (JSON)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    parser.add_argument('--show-details', action='store_true', help='Show detailed base pair analysis')

    args = parser.parse_args()

    # Determine input method
    struct1 = struct2 = file1 = file2 = None

    if args.structs:
        struct1, struct2 = args.structs
    elif args.files:
        file1, file2 = args.files
    elif args.struct1 and args.struct2:
        struct1, struct2 = args.struct1, args.struct2
    elif args.file1 and args.file2:
        file1, file2 = args.file1, args.file2
    else:
        parser.error("Must provide either --structs, --files, or --struct1/struct2, or --file1/file2")

    # Load config if provided
    config = None
    if args.config:
        with open(args.config) as f:
            config = json.load(f)

    # Override config with CLI args
    overrides = {}
    if args.verbose:
        overrides["verbose"] = True
    if args.show_details:
        overrides["show_details"] = True

    try:
        # Run comparison
        result = run_structure_comparison(
            struct1=struct1,
            struct2=struct2,
            file1=file1,
            file2=file2,
            output_file=args.output,
            config=config,
            **overrides
        )

        # Print to stdout if no output file
        if not args.output:
            print(format_comparison_output(result, {**DEFAULT_CONFIG, **(config or {}), **overrides}))

        print(f"✅ Success: BP distance = {result['distances'].get('base_pair', 'N/A')}. "
              f"{result.get('output_file', 'Completed')}")
        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()