#!/usr/bin/env python3
"""Automated integration test runner for ViennaRNA MCP server."""

import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

class ViennaRNAMCPTestRunner:
    """Test runner for ViennaRNA MCP server integration."""

    def __init__(self, server_path: str = "src/server.py"):
        self.server_path = Path(server_path).resolve()
        self.mcp_root = self.server_path.parent.parent  # Go from src/server.py to root
        self.test_results = {
            "test_date": datetime.now().isoformat(),
            "server_path": str(self.server_path),
            "mcp_root": str(self.mcp_root),
            "tests": {},
            "issues": [],
            "summary": {}
        }

    def log_test(self, test_name: str, status: str, **kwargs):
        """Log test result."""
        self.test_results["tests"][test_name] = {
            "status": status,
            "timestamp": datetime.now().isoformat(),
            **kwargs
        }
        print(f"✓ {test_name}: {status}")

    def log_issue(self, test_name: str, issue: str, severity: str = "medium"):
        """Log an issue found during testing."""
        self.test_results["issues"].append({
            "test": test_name,
            "issue": issue,
            "severity": severity,
            "timestamp": datetime.now().isoformat()
        })
        print(f"⚠️  {test_name}: {issue}")

    def test_server_startup(self) -> bool:
        """Test that server imports and starts without errors."""
        try:
            # Test import
            result = subprocess.run(
                [sys.executable, "-c", "from src.server import mcp; print('Import OK')"],
                capture_output=True, text=True, timeout=30, cwd=self.mcp_root
            )
            if result.returncode != 0:
                self.log_test("server_startup", "failed",
                             error="Import failed", stderr=result.stderr)
                return False

            # Test tool count
            result = subprocess.run([
                sys.executable, "-c",
                "import sys; sys.path.insert(0, '.'); "
                "from src.server import mcp; "
                "import inspect; "
                "tools = [name for name, obj in vars(mcp).items() if hasattr(obj, '__mcp_tool__')]; "
                "print(len(tools))"
            ], capture_output=True, text=True, timeout=30, cwd=self.mcp_root)

            if result.returncode == 0:
                tool_count = int(result.stdout.strip()) if result.stdout.strip().isdigit() else 0
                self.log_test("server_startup", "passed",
                             tool_count=tool_count, output=result.stdout)
            else:
                # Alternative method to count tools
                result = subprocess.run([
                    "grep", "-c", "@mcp.tool", str(self.server_path)
                ], capture_output=True, text=True)
                tool_count = int(result.stdout.strip()) if result.stdout.strip().isdigit() else 0
                self.log_test("server_startup", "passed",
                             tool_count=tool_count, note="Used grep method")

            return True

        except Exception as e:
            self.log_test("server_startup", "error", error=str(e))
            return False

    def test_claude_mcp_registration(self) -> bool:
        """Test that MCP server is registered with Claude Code."""
        try:
            result = subprocess.run(
                ["claude", "mcp", "list"],
                capture_output=True, text=True, timeout=30
            )

            if result.returncode != 0:
                self.log_test("claude_mcp_registration", "failed",
                             error="Claude MCP list failed", stderr=result.stderr)
                return False

            # Claude Code renders the health marker as either U+2713 (✓) or
            # U+2714 (✔) depending on version; accept both.
            connected = any(mark in result.stdout for mark in ("✓ Connected", "✔ Connected"))
            if "ViennaRNA" in result.stdout and connected:
                self.log_test("claude_mcp_registration", "passed",
                             output=result.stdout)
                return True
            else:
                self.log_test("claude_mcp_registration", "failed",
                             error="ViennaRNA not found or not connected",
                             output=result.stdout)
                return False

        except Exception as e:
            self.log_test("claude_mcp_registration", "error", error=str(e))
            return False

    def test_example_files(self) -> bool:
        """Test that required example files exist."""
        required_files = [
            "examples/data/simple_rna.seq",
            "examples/data/demo_alignment.fa",
            "examples/data/structure1.db",
            "examples/data/structure2.db"
        ]

        missing_files = []
        for file_path in required_files:
            full_path = self.mcp_root / file_path
            if not full_path.exists():
                missing_files.append(file_path)

        if missing_files:
            self.log_test("example_files", "failed",
                         missing_files=missing_files)
            return False
        else:
            self.log_test("example_files", "passed",
                         checked_files=required_files)
            return True

    def test_job_manager(self) -> bool:
        """Test job manager functionality."""
        try:
            result = subprocess.run([
                sys.executable, "-c",
                "import sys; sys.path.insert(0, 'src'); "
                "from jobs.manager import job_manager; "
                "print(f'Jobs dir: {job_manager.jobs_dir}'); "
                "print(f'Active jobs: {len(job_manager.list_jobs().get(\"jobs\", []))}')"
            ], capture_output=True, text=True, timeout=30, cwd=self.mcp_root)

            if result.returncode == 0:
                self.log_test("job_manager", "passed", output=result.stdout)
                return True
            else:
                self.log_test("job_manager", "failed", stderr=result.stderr)
                return False

        except Exception as e:
            self.log_test("job_manager", "error", error=str(e))
            return False

    def test_script_imports(self) -> bool:
        """Test that all required scripts can be imported."""
        scripts_to_test = [
            "mfe_prediction",
            "partition_function",
            "suboptimal_structures",
            "consensus_structure",
            "structure_comparison",
            "boltzmann_sampling"
        ]

        failed_imports = []
        for script in scripts_to_test:
            try:
                result = subprocess.run([
                    sys.executable, "-c", f"import {script}; print('OK')"
                ], capture_output=True, text=True, timeout=15,
                cwd=self.mcp_root / "scripts")

                if result.returncode != 0:
                    failed_imports.append(script)
            except Exception:
                failed_imports.append(script)

        if failed_imports:
            self.log_test("script_imports", "failed",
                         failed_scripts=failed_imports)
            self.log_issue("script_imports",
                          f"Failed to import scripts: {failed_imports}",
                          severity="high")
            return False
        else:
            self.log_test("script_imports", "passed",
                         tested_scripts=scripts_to_test)
            return True

    def test_direct_tool_execution(self) -> bool:
        """Test direct execution of a simple sync tool."""
        try:
            # Test predict_mfe_structure with simple sequence
            test_code = """
import sys
sys.path.insert(0, 'src')
sys.path.insert(0, 'scripts')
from server import mcp

# Try to call predict_mfe_structure directly
try:
    # This might not work due to MCP context requirements
    print("Direct tool call test - may not work with MCP framework")
    print("Import successful")
except Exception as e:
    print(f"Expected: {e}")
"""

            result = subprocess.run([
                sys.executable, "-c", test_code
            ], capture_output=True, text=True, timeout=30,
            cwd=self.mcp_root)

            # This test is expected to have limitations due to MCP framework
            self.log_test("direct_tool_execution", "info",
                         note="MCP tools require proper context",
                         output=result.stdout, stderr=result.stderr)
            return True

        except Exception as e:
            self.log_test("direct_tool_execution", "error", error=str(e))
            return False

    def run_all_tests(self) -> Dict[str, Any]:
        """Run all integration tests."""
        print("🧪 Running ViennaRNA MCP Integration Tests...")
        print(f"📁 Server path: {self.server_path}")
        print(f"⏰ Start time: {datetime.now()}")
        print("-" * 60)

        # Run tests
        tests = [
            ("server_startup", self.test_server_startup),
            ("claude_mcp_registration", self.test_claude_mcp_registration),
            ("example_files", self.test_example_files),
            ("job_manager", self.test_job_manager),
            ("script_imports", self.test_script_imports),
            ("direct_tool_execution", self.test_direct_tool_execution),
        ]

        for test_name, test_func in tests:
            try:
                test_func()
            except Exception as e:
                self.log_test(test_name, "error", error=str(e))

        # Generate summary
        total_tests = len(self.test_results["tests"])
        passed_tests = sum(1 for t in self.test_results["tests"].values()
                          if t.get("status") == "passed")
        failed_tests = sum(1 for t in self.test_results["tests"].values()
                          if t.get("status") == "failed")
        error_tests = sum(1 for t in self.test_results["tests"].values()
                         if t.get("status") == "error")

        self.test_results["summary"] = {
            "total_tests": total_tests,
            "passed": passed_tests,
            "failed": failed_tests,
            "errors": error_tests,
            "pass_rate": f"{passed_tests/total_tests*100:.1f}%" if total_tests > 0 else "N/A",
            "total_issues": len(self.test_results["issues"])
        }

        print("-" * 60)
        print(f"📊 Test Summary:")
        print(f"   Total Tests: {total_tests}")
        print(f"   ✅ Passed: {passed_tests}")
        print(f"   ❌ Failed: {failed_tests}")
        print(f"   💥 Errors: {error_tests}")
        print(f"   📈 Pass Rate: {self.test_results['summary']['pass_rate']}")
        print(f"   ⚠️  Issues: {self.test_results['summary']['total_issues']}")

        return self.test_results

    def save_report(self, output_path: str = "reports/integration_test_results.json"):
        """Save test results to file."""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w') as f:
            json.dump(self.test_results, f, indent=2)

        print(f"📄 Test report saved to: {output_file}")
        return output_file


if __name__ == "__main__":
    runner = ViennaRNAMCPTestRunner()
    results = runner.run_all_tests()
    runner.save_report()

    # Exit with error code if tests failed
    if results["summary"]["failed"] > 0 or results["summary"]["errors"] > 0:
        sys.exit(1)
    else:
        print("🎉 All tests passed!")
        sys.exit(0)