"""
Shared I/O functions for ViennaRNA MCP scripts.

These are extracted from the verified use cases to minimize code duplication.
"""

import sys
from pathlib import Path
from typing import Union


def read_sequence_file(filepath: Union[str, Path]) -> str:
    """
    Read a single sequence from file. Supports FASTA and plain text formats.

    Exactly ONE sequence is accepted:
      * FASTA - one '>' record (its sequence may wrap over several lines);
      * plain text - a single non-empty line.

    Multi-sequence files (e.g. examples/data/rnafold.seq, which holds three
    sequences, or any multi-record FASTA) are rejected instead of being
    silently concatenated into one chimeric sequence.

    Extracted from: examples/use_case_*.py
    Simplified for MCP usage.

    Args:
        filepath: Path to sequence file

    Returns:
        str: Cleaned sequence in uppercase

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If file is empty, invalid, or holds more than one sequence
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
            raise ValueError(
                f"File '{filepath}' contains {len(records)} FASTA records, but a "
                "single sequence is required. Split the file, or pass one sequence."
            )
        sequence = records[0]
    else:
        # Plain text: exactly one sequence per file (a single non-empty line).
        lines = [line.strip() for line in content.split('\n') if line.strip()]
        if len(lines) != 1:
            raise ValueError(
                f"File '{filepath}' contains {len(lines)} sequences (one per line), "
                "but a single sequence is required. Split the file, or wrap a single "
                "sequence in FASTA (a '>name' header followed by the sequence)."
            )
        sequence = lines[0]

    return sequence.replace(' ', '').upper()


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