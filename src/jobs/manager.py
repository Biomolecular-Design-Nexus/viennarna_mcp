#!/usr/bin/env python3
"""Job management for long-running tasks."""

import uuid
import json
import os
import subprocess
import threading
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum
from loguru import logger

class JobStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class JobManager:
    """Manages asynchronous job execution."""

    def __init__(self, jobs_dir: Path = None):
        self.jobs_dir = jobs_dir or Path(__file__).parent.parent.parent / "jobs"
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self._running_jobs: Dict[str, subprocess.Popen] = {}
        logger.info(f"JobManager initialized with jobs directory: {self.jobs_dir}")

    def submit_job(
        self,
        script_path: str,
        args: Dict[str, Any],
        job_name: str = None
    ) -> Dict[str, Any]:
        """Submit a new job for background execution.

        Args:
            script_path: Path to the script to run
            args: Arguments to pass to the script
            job_name: Optional name for the job

        Returns:
            Dict with job_id and status
        """
        job_id = str(uuid.uuid4())[:8]
        job_dir = self.jobs_dir / job_id
        job_dir.mkdir(parents=True, exist_ok=True)

        # Save job metadata
        metadata = {
            "job_id": job_id,
            "job_name": job_name or f"job_{job_id}",
            "script": script_path,
            "args": args,
            "status": JobStatus.PENDING.value,
            "submitted_at": datetime.now().isoformat(),
            "started_at": None,
            "completed_at": None,
            "error": None
        }

        self._save_metadata(job_id, metadata)
        logger.info(f"Job {job_id} submitted: {job_name or script_path}")

        # Start job in background
        self._start_job(job_id, script_path, args, job_dir)

        return {
            "status": "submitted",
            "job_id": job_id,
            "message": f"Job submitted. Use get_job_status('{job_id}') to check progress."
        }

    def _start_job(self, job_id: str, script_path: str, args: Dict, job_dir: Path):
        """Start job execution in background thread."""
        def run_job():
            metadata = self._load_metadata(job_id)
            metadata["status"] = JobStatus.RUNNING.value
            metadata["started_at"] = datetime.now().isoformat()
            self._save_metadata(job_id, metadata)
            logger.info(f"Starting job {job_id}")

            try:
                # Build command - use full Python path from current environment
                import sys
                cmd = [sys.executable, script_path]
                for key, value in args.items():
                    if value is not None:
                        # Boolean parameters map to argparse store_true flags:
                        # emit the flag only when True and never pass a value
                        # (passing 'True'/'False' made argparse exit 2).
                        if isinstance(value, bool):
                            if value:
                                cmd.append(f"--{key.replace('_', '-')}")
                            continue
                        # Handle special cases
                        if key == "output" or key == "output_file":
                            cmd.extend([f"--{key.replace('_', '-')}", str(value)])
                        elif key == "input_data" or key == "input_file":
                            cmd.extend(["--input", str(value)])
                        elif key == "alignment_file":
                            cmd.extend(["--alignment", str(value)])
                        elif key == "sequences":  # for batch processing
                            # Convert list to comma-separated string
                            if isinstance(value, list):
                                cmd.extend(["--sequences", ",".join(map(str, value))])
                            else:
                                cmd.extend(["--sequences", str(value)])
                        else:
                            cmd.extend([f"--{key.replace('_', '-')}", str(value)])

                # Set output paths relative to job directory
                output_file = job_dir / "output.txt"  # Scripts output text by default
                if "--output" not in cmd and "--output-file" not in cmd:
                    cmd.extend(["--output", str(output_file)])

                logger.info(f"Running command: {' '.join(cmd)}")

                # Run script
                log_file = job_dir / "job.log"
                # Inherit the parent environment (PATH, HOME, LD_LIBRARY_PATH,
                # ...) and only add PYTHONPATH; passing env={...} alone wipes
                # everything the child process may rely on.
                child_env = {**os.environ, "PYTHONPATH": str(Path(script_path).parent)}
                with open(log_file, 'w') as log:
                    process = subprocess.Popen(
                        cmd,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        cwd=str(Path(script_path).parent.parent),
                        env=child_env
                    )
                    self._running_jobs[job_id] = process
                    process.wait()

                # Update status based on return code
                if process.returncode == 0:
                    metadata["status"] = JobStatus.COMPLETED.value
                    logger.info(f"Job {job_id} completed successfully")
                elif (self._load_metadata(job_id) or {}).get("status") == JobStatus.CANCELLED.value:
                    # cancel_job() persisted CANCELLED; the terminated process
                    # must not be relabelled as a failure.
                    metadata["status"] = JobStatus.CANCELLED.value
                    metadata.pop("error", None)
                    logger.info(f"Job {job_id} terminated by cancel request")
                else:
                    metadata["status"] = JobStatus.FAILED.value
                    metadata["error"] = f"Process exited with code {process.returncode}"
                    logger.error(f"Job {job_id} failed with code {process.returncode}")

            except Exception as e:
                metadata["status"] = JobStatus.FAILED.value
                metadata["error"] = str(e)
                logger.error(f"Job {job_id} failed: {e}")

            finally:
                # This worker holds an in-memory copy loaded at start; if
                # cancel_job() has since persisted CANCELLED, keep it (BUG-AF).
                persisted = self._load_metadata(job_id) or {}
                if persisted.get("status") == JobStatus.CANCELLED.value:
                    metadata["status"] = JobStatus.CANCELLED.value
                    metadata["error"] = None
                metadata["completed_at"] = datetime.now().isoformat()
                self._save_metadata(job_id, metadata)
                self._running_jobs.pop(job_id, None)

        thread = threading.Thread(target=run_job, daemon=True)
        thread.start()

    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get status of a submitted job."""
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        result = {
            "job_id": job_id,
            "job_name": metadata.get("job_name"),
            "status": metadata["status"],
            "submitted_at": metadata.get("submitted_at"),
            "started_at": metadata.get("started_at"),
            "completed_at": metadata.get("completed_at")
        }

        if metadata["status"] == JobStatus.FAILED.value:
            result["error"] = metadata.get("error")

        return result

    def get_job_result(self, job_id: str) -> Dict[str, Any]:
        """Get results of a completed job."""
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        if metadata["status"] != JobStatus.COMPLETED.value:
            return {
                "status": "error",
                "error": f"Job not completed. Current status: {metadata['status']}"
            }

        # Load output - try both text and JSON files
        job_dir = self.jobs_dir / job_id

        # Try JSON first (for future compatibility)
        json_file = job_dir / "output.json"
        if json_file.exists():
            try:
                with open(json_file) as f:
                    result = json.load(f)
                return {"status": "success", "result": result}
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON output for job {job_id}: {e}")

        # Try text file (current format)
        text_file = job_dir / "output.txt"
        if text_file.exists():
            try:
                with open(text_file) as f:
                    text_content = f.read().strip()

                # Parse text output into structured format
                result = self._parse_text_output(text_content)
                return {"status": "success", "result": result}
            except Exception as e:
                return {"status": "error", "error": f"Failed to parse text output: {e}"}

        # Try to find any output files
        output_files = list(job_dir.glob("output.*"))
        if output_files:
            try:
                with open(output_files[0]) as f:
                    content = f.read().strip()
                result = self._parse_text_output(content)
                return {"status": "success", "result": result}
            except Exception as e:
                return {"status": "error", "error": f"Failed to parse output: {e}"}

        return {"status": "error", "error": "No output file found"}

    def get_job_log(self, job_id: str, tail: int = 50) -> Dict[str, Any]:
        """Get log output from a job."""
        job_dir = self.jobs_dir / job_id
        log_file = job_dir / "job.log"

        if not log_file.exists():
            return {"status": "error", "error": f"Log not found for job {job_id}"}

        try:
            with open(log_file) as f:
                lines = f.readlines()

            if tail == 0:
                result_lines = lines
            else:
                result_lines = lines[-tail:]

            return {
                "status": "success",
                "job_id": job_id,
                "log_lines": result_lines,
                "total_lines": len(lines)
            }
        except Exception as e:
            return {"status": "error", "error": f"Failed to read log: {e}"}

    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        """Cancel a running job."""
        if job_id in self._running_jobs:
            try:
                self._running_jobs[job_id].terminate()
                metadata = self._load_metadata(job_id)
                if metadata:
                    metadata["status"] = JobStatus.CANCELLED.value
                    metadata["completed_at"] = datetime.now().isoformat()
                    self._save_metadata(job_id, metadata)
                logger.info(f"Job {job_id} cancelled")
                return {"status": "success", "message": f"Job {job_id} cancelled"}
            except Exception as e:
                return {"status": "error", "error": f"Failed to cancel job: {e}"}

        # Check if job exists
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        # If job is not running, it can't be cancelled
        status = metadata.get("status")
        if status in [JobStatus.COMPLETED.value, JobStatus.FAILED.value, JobStatus.CANCELLED.value]:
            return {"status": "error", "error": f"Job {job_id} is already {status}"}

        return {"status": "error", "error": f"Job {job_id} not running"}

    def list_jobs(self, status: Optional[str] = None) -> Dict[str, Any]:
        """List all jobs, optionally filtered by status."""
        jobs = []
        try:
            for job_dir in self.jobs_dir.iterdir():
                if job_dir.is_dir():
                    metadata = self._load_metadata(job_dir.name)
                    if metadata:
                        if status is None or metadata["status"] == status:
                            jobs.append({
                                "job_id": metadata["job_id"],
                                "job_name": metadata.get("job_name"),
                                "status": metadata["status"],
                                "submitted_at": metadata.get("submitted_at"),
                                "script": metadata.get("script", "").split("/")[-1]  # Just filename
                            })

            # Sort by submission time (newest first)
            jobs.sort(key=lambda x: x.get("submitted_at", ""), reverse=True)

            return {"status": "success", "jobs": jobs, "total": len(jobs)}
        except Exception as e:
            return {"status": "error", "error": f"Failed to list jobs: {e}"}

    def _save_metadata(self, job_id: str, metadata: Dict):
        """Save job metadata to disk."""
        meta_file = self.jobs_dir / job_id / "metadata.json"
        meta_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(meta_file, 'w') as f:
                json.dump(metadata, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save metadata for job {job_id}: {e}")

    def _load_metadata(self, job_id: str) -> Optional[Dict]:
        """Load job metadata from disk."""
        meta_file = self.jobs_dir / job_id / "metadata.json"
        if meta_file.exists():
            try:
                with open(meta_file) as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load metadata for job {job_id}: {e}")
        return None

    def _parse_text_output(self, text: str) -> Dict[str, Any]:
        """Parse text output from scripts into structured format."""
        lines = text.strip().split('\n')
        result = {"raw_output": text}

        # Parse common patterns from ViennaRNA scripts
        for line in lines:
            line = line.strip()
            if line.startswith("Sequence: "):
                result["sequence"] = line.replace("Sequence: ", "")
            elif line.startswith("Structure: "):
                result["structure"] = line.replace("Structure: ", "")
            elif line.startswith("MFE: "):
                mfe_str = line.replace("MFE: ", "").replace(" kcal/mol", "")
                try:
                    result["mfe"] = float(mfe_str)
                except ValueError:
                    result["mfe"] = mfe_str
            elif line.startswith("Length: "):
                length_str = line.replace("Length: ", "").replace(" nucleotides", "")
                try:
                    result["length"] = int(length_str)
                except ValueError:
                    result["length"] = length_str
            elif "Energy:" in line:
                # Parse other energy values
                if ":" in line:
                    key, value = line.split(":", 1)
                    key = key.strip().lower().replace(" ", "_")
                    value = value.strip().replace(" kcal/mol", "")
                    try:
                        result[key] = float(value)
                    except ValueError:
                        result[key] = value

        return result

# Global job manager instance
job_manager = JobManager()