"""
General utility functions for ViennaRNA MCP scripts.
"""

import re
from typing import Dict, List, Tuple, Optional


def parse_base_pairs(structure: str) -> List[Tuple[int, int]]:
    """
    Parse base pairs from dot-bracket structure.

    Args:
        structure: Dot-bracket structure notation

    Returns:
        List of (i, j) tuples representing base pairs (0-indexed)
    """
    stack = []
    pairs = []

    for i, char in enumerate(structure):
        if char == '(':
            stack.append(i)
        elif char == ')':
            if stack:
                j = stack.pop()
                pairs.append((j, i))

    return pairs


def calculate_structure_stats(structure: str) -> Dict[str, int]:
    """
    Calculate basic statistics for RNA structure.

    Args:
        structure: Dot-bracket structure notation

    Returns:
        Dict with structure statistics
    """
    base_pairs = parse_base_pairs(structure)
    unpaired = structure.count('.')
    paired = len(structure) - unpaired

    return {
        "length": len(structure),
        "base_pairs": len(base_pairs),
        "paired_bases": paired,
        "unpaired_bases": unpaired,
        "gc_pairs": 0,  # Would need sequence to calculate
        "au_pairs": 0,  # Would need sequence to calculate
    }


def format_energy(energy: float, precision: int = 2) -> str:
    """Format energy value for display."""
    return f"{energy:.{precision}f} kcal/mol"


def clean_sequence(sequence: str) -> str:
    """
    Clean sequence by removing whitespace and non-nucleotide characters.

    Args:
        sequence: Raw sequence string

    Returns:
        Cleaned sequence
    """
    # Remove whitespace and common non-nucleotide characters
    sequence = re.sub(r'[^ACGTURYWSMKBDHVN]', '', sequence.upper())
    return sequence