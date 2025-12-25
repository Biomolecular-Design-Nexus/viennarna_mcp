"""
Shared I/O functions for ViennaRNA MCP scripts.

These are extracted from the verified use cases to minimize code duplication.
"""

import sys
from pathlib import Path
from typing import Union


def read_sequence_file(filepath: Union[str, Path]) -> str:
    """
    Read sequence from file. Supports FASTA and plain text formats.

    Extracted from: examples/use_case_*.py
    Simplified for MCP usage.

    Args:
        filepath: Path to sequence file

    Returns:
        str: Cleaned sequence in uppercase

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If file is empty or invalid
    """
    filepath = Path(filepath)

    if not filepath.exists():
        raise FileNotFoundError(f"File '{filepath}' not found")

    try:
        with open(filepath, 'r') as f:
            content = f.read().strip()
    except Exception as e:
        raise ValueError(f"Error reading file '{filepath}': {e}")

    if not content:
        raise ValueError(f"File '{filepath}' is empty")

    # Handle FASTA format
    if content.startswith('>'):
        lines = content.split('\n')
        sequence = ''.join(line.strip() for line in lines[1:] if not line.startswith('>'))
    else:
        # Plain text format
        sequence = content.replace('\n', '').replace(' ', '')

    return sequence.upper()


def validate_rna_sequence(sequence: str) -> str:
    """
    Validate and convert DNA/RNA sequence for ViennaRNA compatibility.

    Extracted from: examples/use_case_*.py
    Simplified for MCP usage.

    Args:
        sequence: Input sequence

    Returns:
        str: Validated RNA sequence (DNA T converted to RNA U)

    Raises:
        ValueError: If sequence is invalid
    """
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

    return sequence


def save_results(data: str, filepath: Union[str, Path], verbose: bool = False) -> None:
    """
    Save results to file with proper error handling.

    Args:
        data: String data to save
        filepath: Output file path
        verbose: Print success message
    """
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    try:
        with open(filepath, 'w') as f:
            f.write(data)
        if verbose:
            print(f"Results saved to: {filepath}")
    except Exception as e:
        raise ValueError(f"Error saving to '{filepath}': {e}")