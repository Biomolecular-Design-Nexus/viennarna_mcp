# ViennaRNA MCP Integration Test Prompts

## Tool Discovery Tests

### Prompt 1: List All Tools
"What ViennaRNA tools are available? Give me a brief description of each."

### Prompt 2: Tool Details
"Explain how to use the predict_mfe_structure tool, including all parameters."

### Prompt 3: Job Management Tools
"What job management tools do you have? List get_job_status, get_job_result, etc."

## Sync Tool Tests (Fast Operations < 10 min)

### Prompt 4: Basic MFE Prediction
"Use predict_mfe_structure with sequence='GGGAAACCC'"

### Prompt 5: MFE with File Input
"Run predict_mfe_structure on examples/data/simple_rna.seq"

### Prompt 6: Partition Function Calculation
"Use calculate_partition_function with sequence='GGGAAACCC' and save_probabilities=true"

### Prompt 7: Suboptimal Structures
"Generate suboptimal structures for sequence='GGGGAAAACCCC' with energy_range=3.0 and max_structures=20"

### Prompt 8: Structure Comparison
"Compare RNA structures using compare_rna_structures with structure1='(((....)))' and structure2='(((...)))'"

### Prompt 9: Consensus Structure
"Predict consensus structure from examples/data/demo_alignment.fa"

### Prompt 10: Boltzmann Sampling
"Sample structures from sequence='GGGAAACCC' using sample_boltzmann_ensemble with num_samples=15"

### Prompt 11: Error Handling Test
"Try running predict_mfe_structure with a non-existent file '/fake/path.seq'"

## Submit API Tests (Long-Running Operations)

### Prompt 12: Submit MFE Job
"Submit an MFE prediction job for sequence='GGGGAAAACCCC' using submit_mfe_prediction"

### Prompt 13: Check Job Status
"Check the status of job <job_id> using get_job_status"

### Prompt 14: Get Job Results
"Get the results of completed job <job_id> using get_job_result"

### Prompt 15: View Job Logs
"Show me the last 30 lines of logs for job <job_id> using get_job_log"

### Prompt 16: List All Jobs
"List all submitted jobs using list_jobs"

### Prompt 17: Filter Jobs by Status
"List all completed jobs using list_jobs with status='completed'"

### Prompt 18: Submit Partition Function Job
"Submit a partition function calculation job for examples/data/simple_rna.seq with save_probabilities=true"

### Prompt 19: Submit Suboptimal Structures Job
"Submit suboptimal structures job for sequence='GGGGAAAACCCC' with energy_range=10.0 and max_structures=500"

### Prompt 20: Submit Consensus Structure Job
"Submit consensus structure prediction for examples/data/demo_alignment.fa"

### Prompt 21: Submit Boltzmann Sampling Job
"Submit Boltzmann sampling job for sequence='GGGAAACCC' with num_samples=500"

### Prompt 22: Cancel Job (if needed)
"Cancel the running job <job_id> using cancel_job"

## Batch Processing Tests

### Prompt 23: Batch MFE Prediction
"Submit batch MFE prediction for sequences ['GGGAAACCC', 'AAAUCCCCGG', 'UUUGGGGAAA'] using submit_batch_mfe_prediction"

### Prompt 24: Batch Status Check
"Check the status of batch job <batch_job_id>"

### Prompt 25: Batch Results
"Get all results from batch job <batch_job_id>"

## End-to-End Scenarios

### Prompt 26: Full Workflow - Simple
"Analyze the RNA sequence 'GGGAAACCC':
1. First predict its MFE structure
2. Then calculate partition function
3. Finally sample 20 structures from the ensemble
4. Summarize all the results"

### Prompt 27: Full Workflow - File Input
"Analyze the RNA sequence in examples/data/simple_rna.seq:
1. Predict MFE structure with default temperature
2. Generate suboptimal structures within 5 kcal/mol
3. Compare the MFE and first suboptimal structure
4. Show me the detailed analysis"

### Prompt 28: Comparative Analysis
"Compare these two sequences:
1. Sequence 1: 'GGGAAACCC'
2. Sequence 2: 'GGGGAAAACCCC'
For each sequence, predict MFE structure and calculate partition function, then compare the results."

### Prompt 29: Alignment Analysis
"Process the alignment in examples/data/demo_alignment.fa:
1. Predict consensus structure
2. Also predict individual structures if possible
3. Compare the consensus with individual predictions"

### Prompt 30: Long-Running with Progress Monitoring
"Submit a Boltzmann sampling job for sequence='GGGGAAAACCCC' with 1000 samples.
While it's running, check the progress every 30 seconds using job status until it completes,
then show me the final results and diversity metrics."

### Prompt 31: Error Recovery Test
"Submit a consensus structure prediction job with an invalid alignment file '/nonexistent/alignment.fa'.
If it fails, show me the error log and suggest what might be wrong."

### Prompt 32: Conditional Processing
"Check if the sequence 'GGGGAAAACCCC' is longer than 10 nucleotides.
If so, submit it for batch processing with multiple temperature values.
Otherwise, analyze it directly with default parameters."

## Parameter Validation Tests

### Prompt 33: Temperature Variations
"Predict MFE structure for 'GGGAAACCC' at different temperatures: 25°C, 37°C, and 50°C. Compare the results."

### Prompt 34: Energy Range Testing
"Generate suboptimal structures for 'GGGGAAAACCCC' with energy_range=1.0, then with energy_range=5.0. Show the difference in number of structures found."

### Prompt 35: Sample Size Comparison
"Sample structures from 'GGGAAACCC' using 10 samples, then 100 samples. Compare the diversity."

## Output File Management Tests

### Prompt 36: Save to Custom Path
"Predict MFE structure for 'GGGAAACCC' and save results to 'results/test_output.json'"

### Prompt 37: Multiple Output Formats
"Run partition function for examples/data/simple_rna.seq and save both results and probabilities"

### Prompt 38: Batch Output Organization
"Submit batch job for multiple sequences and organize outputs in 'results/batch_test/' directory"

## Integration Tests with Other Tools

### Prompt 39: Sequence Preparation
"First validate that 'GGGAAACCC' is a valid RNA sequence, then predict its structure"

### Prompt 40: Results Interpretation
"Predict MFE structure for 'GGGGAAAACCCC', then explain what the energy value and structure notation mean biologically"

---

## Usage Instructions

1. **Manual Testing**: Copy and paste prompts into Claude Code chat
2. **Replace Variables**: Update `<job_id>` and `<batch_job_id>` with actual values from previous tests
3. **File Validation**: Ensure test files exist in examples/data/ before running file-based tests
4. **Progress Tracking**: Use job status checks for long-running operations
5. **Error Documentation**: Record any failures or unexpected behaviors

## Expected Response Patterns

### Successful Tool Execution
```json
{
  "status": "success",
  "result": { ... actual results ... },
  "metadata": { ... timing, parameters ... }
}
```

### Job Submission
```json
{
  "status": "submitted",
  "job_id": "abc12345",
  "message": "Job submitted. Use get_job_status('abc12345') to check progress."
}
```

### Job Status
```json
{
  "job_id": "abc12345",
  "status": "running|completed|failed",
  "submitted_at": "2024-01-01T12:00:00",
  "started_at": "2024-01-01T12:00:05",
  "completed_at": null
}
```

### Error Handling
```json
{
  "status": "error",
  "error": "Descriptive error message",
  "error_type": "ValidationError|FileNotFoundError|..."
}
```