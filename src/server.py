#!/usr/bin/env python3
"""MCP Server for ViennaRNA

Provides both synchronous and asynchronous (submit) APIs for RNA structure prediction and analysis tools.
"""

from fastmcp import FastMCP
from pathlib import Path
from typing import Optional, List, Dict, Any, Union
import sys
import json

# Setup paths
SCRIPT_DIR = Path(__file__).parent.resolve()
MCP_ROOT = SCRIPT_DIR.parent
SCRIPTS_DIR = MCP_ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPTS_DIR))

from jobs.manager import job_manager
from loguru import logger

# Configure logging
logger.add(
    "logs/viennarna_mcp.log",
    rotation="10 MB",
    retention="1 week",
    level="INFO"
)

# Create MCP server
mcp = FastMCP("ViennaRNA")

# ==============================================================================
# Job Management Tools (for async operations)
# ==============================================================================

@mcp.tool()
def get_job_status(job_id: str) -> dict:
    """
    Get the status of a submitted job.

    Args:
        job_id: The job ID returned from a submit_* function

    Returns:
        Dictionary with job status, timestamps, and any errors
    """
    return job_manager.get_job_status(job_id)

@mcp.tool()
def get_job_result(job_id: str) -> dict:
    """
    Get the results of a completed job.

    Args:
        job_id: The job ID of a completed job

    Returns:
        Dictionary with the job results or error if not completed
    """
    return job_manager.get_job_result(job_id)

@mcp.tool()
def get_job_log(job_id: str, tail: int = 50) -> dict:
    """
    Get log output from a running or completed job.

    Args:
        job_id: The job ID to get logs for
        tail: Number of lines from end (default: 50, use 0 for all)

    Returns:
        Dictionary with log lines and total line count
    """
    return job_manager.get_job_log(job_id, tail)

@mcp.tool()
def cancel_job(job_id: str) -> dict:
    """
    Cancel a running job.

    Args:
        job_id: The job ID to cancel

    Returns:
        Success or error message
    """
    return job_manager.cancel_job(job_id)

@mcp.tool()
def list_jobs(status: Optional[str] = None) -> dict:
    """
    List all submitted jobs.

    Args:
        status: Filter by status (pending, running, completed, failed, cancelled)

    Returns:
        List of jobs with their status
    """
    return job_manager.list_jobs(status)

# ==============================================================================
# Synchronous Tools (for fast operations < 10 min)
# ==============================================================================

@mcp.tool()
def predict_mfe_structure(
    sequence: Optional[str] = None,
    input_file: Optional[str] = None,
    output_file: Optional[str] = None,
    temperature: float = 37.0
) -> dict:
    """
    Predict RNA secondary structure using Minimum Free Energy method (fast operation).

    Args:
        sequence: RNA sequence string to analyze
        input_file: Path to file containing sequence (alternative to sequence)
        output_file: Optional path to save results
        temperature: Temperature in Celsius (default: 37.0)

    Returns:
        Dictionary with predicted structure, MFE energy, and metadata

    Example:
        predict_mfe_structure(sequence="GGGAAACCC")
    """
    try:
        from mfe_prediction import run_mfe_prediction

        if sequence:
            input_data = sequence
        elif input_file:
            input_data = input_file
        else:
            return {"status": "error", "error": "Either sequence or input_file must be provided"}

        result = run_mfe_prediction(
            input_data=input_data,
            output_file=output_file,
            temperature=temperature
        )
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"MFE prediction failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def calculate_partition_function(
    sequence: Optional[str] = None,
    input_file: Optional[str] = None,
    output_file: Optional[str] = None,
    temperature: float = 37.0,
    save_probabilities: bool = False
) -> dict:
    """
    Calculate RNA partition function and ensemble properties (fast operation).

    Args:
        sequence: RNA sequence string to analyze
        input_file: Path to file containing sequence
        output_file: Optional path to save results
        temperature: Temperature in Celsius (default: 37.0)
        save_probabilities: Whether to save base pair probabilities

    Returns:
        Dictionary with ensemble properties and structures

    Example:
        calculate_partition_function(sequence="GGGAAACCC")
    """
    try:
        from partition_function import run_partition_function

        if sequence:
            input_data = sequence
        elif input_file:
            input_data = input_file
        else:
            return {"status": "error", "error": "Either sequence or input_file must be provided"}

        result = run_partition_function(
            input_data=input_data,
            output_file=output_file,
            temperature=temperature,
            save_probabilities=save_probabilities
        )
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"Partition function calculation failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def generate_suboptimal_structures(
    sequence: Optional[str] = None,
    input_file: Optional[str] = None,
    output_file: Optional[str] = None,
    energy_range: float = 5.0,
    max_structures: int = 100,
    temperature: float = 37.0
) -> dict:
    """
    Generate suboptimal RNA secondary structures (fast operation for small ranges).

    Args:
        sequence: RNA sequence string to analyze
        input_file: Path to file containing sequence
        output_file: Optional path to save results
        energy_range: Energy range above MFE in kcal/mol (default: 5.0)
        max_structures: Maximum number of structures to generate (default: 100)
        temperature: Temperature in Celsius (default: 37.0)

    Returns:
        Dictionary with suboptimal structures and energies

    Example:
        generate_suboptimal_structures(sequence="GGGGAAAACCCC", energy_range=3.0)
    """
    try:
        from suboptimal_structures import run_suboptimal_structures

        if sequence:
            input_data = sequence
        elif input_file:
            input_data = input_file
        else:
            return {"status": "error", "error": "Either sequence or input_file must be provided"}

        result = run_suboptimal_structures(
            input_data=input_data,
            output_file=output_file,
            energy_range=energy_range,
            max_structures=max_structures,
            temperature=temperature
        )
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"Suboptimal structure generation failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def predict_consensus_structure(
    alignment_file: str,
    output_file: Optional[str] = None,
    temperature: float = 37.0,
    show_individual: bool = False
) -> dict:
    """
    Predict consensus RNA structure from multiple sequence alignment (fast operation for small alignments).

    Args:
        alignment_file: Path to FASTA file with aligned sequences
        output_file: Optional path to save results
        temperature: Temperature in Celsius (default: 37.0)
        show_individual: Whether to show individual structure predictions

    Returns:
        Dictionary with consensus sequence, structure, and energy

    Example:
        predict_consensus_structure(alignment_file="examples/data/demo_alignment.fa")
    """
    try:
        from consensus_structure import run_consensus_structure

        result = run_consensus_structure(
            alignment_file=alignment_file,
            output_file=output_file,
            temperature=temperature,
            show_individual=show_individual
        )
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"Consensus structure prediction failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def compare_rna_structures(
    structure1: Optional[str] = None,
    structure2: Optional[str] = None,
    file1: Optional[str] = None,
    file2: Optional[str] = None,
    output_file: Optional[str] = None,
    show_details: bool = False
) -> dict:
    """
    Compare two RNA secondary structures using distance metrics (fast operation).

    Args:
        structure1: First structure in dot-bracket notation
        structure2: Second structure in dot-bracket notation
        file1: Path to file containing first structure (alternative to structure1)
        file2: Path to file containing second structure (alternative to structure2)
        output_file: Optional path to save results
        show_details: Whether to show detailed base pair analysis

    Returns:
        Dictionary with distance and similarity metrics

    Example:
        compare_rna_structures(structure1="((...))", structure2="((...))")
    """
    try:
        from structure_comparison import run_structure_comparison

        result = run_structure_comparison(
            struct1=structure1,
            struct2=structure2,
            file1=file1,
            file2=file2,
            output_file=output_file,
            show_details=show_details
        )
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"Structure comparison failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def sample_boltzmann_ensemble(
    sequence: Optional[str] = None,
    input_file: Optional[str] = None,
    output_file: Optional[str] = None,
    num_samples: int = 10,
    temperature: float = 37.0,
    show_diversity: bool = False
) -> dict:
    """
    Sample RNA structures from Boltzmann ensemble (fast operation for small sample counts).

    Args:
        sequence: RNA sequence string to analyze
        input_file: Path to file containing sequence
        output_file: Optional path to save results
        num_samples: Number of structures to sample (default: 10)
        temperature: Temperature in Celsius (default: 37.0)
        show_diversity: Whether to calculate diversity metrics

    Returns:
        Dictionary with sampled structures and frequencies

    Example:
        sample_boltzmann_ensemble(sequence="GGGAAACCC", num_samples=20)
    """
    try:
        from boltzmann_sampling import run_boltzmann_sampling

        if sequence:
            input_data = sequence
        elif input_file:
            input_data = input_file
        else:
            return {"status": "error", "error": "Either sequence or input_file must be provided"}

        result = run_boltzmann_sampling(
            input_data=input_data,
            output_file=output_file,
            num_samples=num_samples,
            temperature=temperature,
            show_diversity=show_diversity
        )
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"Boltzmann sampling failed: {e}")
        return {"status": "error", "error": str(e)}

# ==============================================================================
# Submit Tools (for long-running operations > 10 min)
# ==============================================================================

@mcp.tool()
def submit_mfe_prediction(
    sequence: Optional[str] = None,
    input_file: Optional[str] = None,
    output_dir: Optional[str] = None,
    temperature: float = 37.0,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit MFE structure prediction for background processing.

    This is useful for batch processing or when integrating into workflows.
    Use get_job_status() to monitor progress and get_job_result() to retrieve results.

    Args:
        sequence: RNA sequence string to analyze
        input_file: Path to file containing sequence
        output_dir: Directory to save outputs
        temperature: Temperature in Celsius (default: 37.0)
        job_name: Optional name for the job (for easier tracking)

    Returns:
        Dictionary with job_id for tracking. Use:
        - get_job_status(job_id) to check progress
        - get_job_result(job_id) to get results when completed
        - get_job_log(job_id) to see execution logs
    """
    script_path = str(SCRIPTS_DIR / "mfe_prediction.py")

    if sequence:
        args = {"sequence": sequence}
    elif input_file:
        args = {"input": input_file}
    else:
        return {"status": "error", "error": "Either sequence or input_file must be provided"}

    args.update({
        "temperature": temperature,
        "output": output_dir
    })

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or "mfe_prediction"
    )

@mcp.tool()
def submit_partition_function(
    sequence: Optional[str] = None,
    input_file: Optional[str] = None,
    output_dir: Optional[str] = None,
    temperature: float = 37.0,
    save_probabilities: bool = False,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit partition function calculation for background processing.

    Args:
        sequence: RNA sequence string to analyze
        input_file: Path to file containing sequence
        output_dir: Directory to save outputs
        temperature: Temperature in Celsius (default: 37.0)
        save_probabilities: Whether to save base pair probabilities
        job_name: Optional name for the job

    Returns:
        Dictionary with job_id for tracking the calculation job
    """
    script_path = str(SCRIPTS_DIR / "partition_function.py")

    if sequence:
        args = {"sequence": sequence}
    elif input_file:
        args = {"input": input_file}
    else:
        return {"status": "error", "error": "Either sequence or input_file must be provided"}

    args.update({
        "temperature": temperature,
        "save_probabilities": save_probabilities,
        "output": output_dir
    })

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or "partition_function"
    )

@mcp.tool()
def submit_suboptimal_structures(
    sequence: Optional[str] = None,
    input_file: Optional[str] = None,
    output_dir: Optional[str] = None,
    energy_range: float = 10.0,
    max_structures: int = 1000,
    temperature: float = 37.0,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit suboptimal structure generation for background processing.

    Suitable for large energy ranges or high max_structures that may take time.

    Args:
        sequence: RNA sequence string to analyze
        input_file: Path to file containing sequence
        output_dir: Directory to save outputs
        energy_range: Energy range above MFE in kcal/mol (default: 10.0)
        max_structures: Maximum number of structures to generate (default: 1000)
        temperature: Temperature in Celsius (default: 37.0)
        job_name: Optional name for the job

    Returns:
        Dictionary with job_id for tracking the generation job
    """
    script_path = str(SCRIPTS_DIR / "suboptimal_structures.py")

    if sequence:
        args = {"sequence": sequence}
    elif input_file:
        args = {"input": input_file}
    else:
        return {"status": "error", "error": "Either sequence or input_file must be provided"}

    args.update({
        "energy_range": energy_range,
        "max_structures": max_structures,
        "temperature": temperature,
        "output": output_dir
    })

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or "suboptimal_structures"
    )

@mcp.tool()
def submit_consensus_structure(
    alignment_file: str,
    output_dir: Optional[str] = None,
    temperature: float = 37.0,
    show_individual: bool = False,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit consensus structure prediction for background processing.

    Suitable for large alignments that may take significant time.

    Args:
        alignment_file: Path to FASTA file with aligned sequences
        output_dir: Directory to save outputs
        temperature: Temperature in Celsius (default: 37.0)
        show_individual: Whether to show individual structure predictions
        job_name: Optional name for the job

    Returns:
        Dictionary with job_id for tracking the prediction job
    """
    script_path = str(SCRIPTS_DIR / "consensus_structure.py")

    args = {
        "alignment": alignment_file,
        "temperature": temperature,
        "show_individual": show_individual,
        "output": output_dir
    }

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or "consensus_structure"
    )

@mcp.tool()
def submit_boltzmann_sampling(
    sequence: Optional[str] = None,
    input_file: Optional[str] = None,
    output_dir: Optional[str] = None,
    num_samples: int = 1000,
    temperature: float = 37.0,
    show_diversity: bool = True,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit Boltzmann ensemble sampling for background processing.

    Suitable for large sample counts that may take significant time.

    Args:
        sequence: RNA sequence string to analyze
        input_file: Path to file containing sequence
        output_dir: Directory to save outputs
        num_samples: Number of structures to sample (default: 1000)
        temperature: Temperature in Celsius (default: 37.0)
        show_diversity: Whether to calculate diversity metrics
        job_name: Optional name for the job

    Returns:
        Dictionary with job_id for tracking the sampling job
    """
    script_path = str(SCRIPTS_DIR / "boltzmann_sampling.py")

    if sequence:
        args = {"sequence": sequence}
    elif input_file:
        args = {"input": input_file}
    else:
        return {"status": "error", "error": "Either sequence or input_file must be provided"}

    args.update({
        "num_samples": num_samples,
        "temperature": temperature,
        "show_diversity": show_diversity,
        "output": output_dir
    })

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or "boltzmann_sampling"
    )

# ==============================================================================
# Batch Processing Tools
# ==============================================================================

@mcp.tool()
def submit_batch_mfe_prediction(
    sequences: List[str],
    output_dir: Optional[str] = None,
    temperature: float = 37.0,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit batch MFE prediction for multiple sequences.

    Processes multiple sequences in a single job. Suitable for:
    - Processing many sequences at once
    - Large-scale structure prediction
    - Parallel processing of independent sequences

    Args:
        sequences: List of RNA sequences to analyze
        output_dir: Directory to save all outputs
        temperature: Temperature in Celsius (default: 37.0)
        job_name: Optional name for the batch job

    Returns:
        Dictionary with job_id for tracking the batch job
    """
    script_path = str(SCRIPTS_DIR / "mfe_prediction.py")

    # For batch processing, pass sequences as comma-separated string
    args = {
        "sequences": sequences,  # Will be converted to comma-separated in job manager
        "temperature": temperature,
        "output": output_dir
    }

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"batch_mfe_{len(sequences)}_sequences"
    )

# ==============================================================================
# Entry Point
# ==============================================================================

if __name__ == "__main__":
    # Create logs directory
    Path("logs").mkdir(exist_ok=True)

    # Log server start
    logger.info("Starting ViennaRNA MCP Server")
    logger.info(f"Scripts directory: {SCRIPTS_DIR}")
    logger.info(f"Jobs directory: {job_manager.jobs_dir}")

    # Run the MCP server
    mcp.run()