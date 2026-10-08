#!/usr/bin/env python3
"""Test script for ViennaRNA MCP server."""

import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from server import mcp


def call_tool(name, args):
    """Invoke an MCP tool in-process and return its structured payload.

    FastMCP 4.x exposes call_tool as a coroutine returning a ToolResult;
    unwrap structured_content so callers get the plain result dict.
    """
    result = asyncio.run(mcp.call_tool(name, args))
    return getattr(result, "structured_content", result)

def test_mfe_prediction():
    """Test MFE prediction sync tool."""
    print("Testing MFE prediction...")

    # Test the tool function directly
    result = call_tool("predict_mfe_structure", {"sequence": "GGGAAACCC"})

    print(f"Result: {result}")

    if result.get("status") == "success":
        print("✅ MFE prediction test passed")
        return True
    else:
        print(f"❌ MFE prediction test failed: {result}")
        return False

def test_job_management():
    """Test job management tools."""
    print("\nTesting job management...")

    # Submit a job
    submit_result = call_tool(
        "submit_mfe_prediction",
        {"sequence": "GGGAAACCC", "job_name": "test_job"}
    )

    print(f"Submit result: {submit_result}")

    if submit_result.get("status") == "submitted":
        job_id = submit_result.get("job_id")
        print(f"✅ Job submitted with ID: {job_id}")

        # Check job status
        status_result = call_tool("get_job_status", {"job_id": job_id})
        print(f"Status result: {status_result}")

        # List jobs
        list_result = call_tool("list_jobs", {})
        print(f"List result: {list_result}")

        return True
    else:
        print(f"❌ Job submission failed: {submit_result}")
        return False

def main():
    """Run all tests."""
    print("ViennaRNA MCP Server Tests")
    print("=" * 50)

    tests_passed = 0
    total_tests = 2

    # Test 1: Sync MFE prediction
    if test_mfe_prediction():
        tests_passed += 1

    # Test 2: Job management
    if test_job_management():
        tests_passed += 1

    print("\n" + "=" * 50)
    print(f"Tests passed: {tests_passed}/{total_tests}")

    if tests_passed == total_tests:
        print("🎉 All tests passed!")
        return True
    else:
        print("❌ Some tests failed!")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)