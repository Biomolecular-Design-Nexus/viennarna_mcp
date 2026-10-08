#!/usr/bin/env python3
"""Simple test script for ViennaRNA MCP server."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

def test_mfe_prediction():
    """Test MFE prediction directly."""
    print("Testing MFE prediction...")

    try:
        from server import predict_mfe_structure

        # Test the tool function directly
        result = predict_mfe_structure(sequence="GGGAAACCC")
        print(f"Result: {result}")

        if result.get("status") == "success":
            print("✅ MFE prediction test passed")
            print(f"   Structure: {result.get('structure')}")
            print(f"   MFE: {result.get('mfe')} kcal/mol")
            return True
        else:
            print(f"❌ MFE prediction test failed: {result}")
            return False

    except Exception as e:
        print(f"❌ MFE prediction test failed with exception: {e}")
        return False

def test_job_submission():
    """Test job submission."""
    print("\nTesting job submission...")

    try:
        from server import submit_mfe_prediction, get_job_status, list_jobs

        # Submit a job
        result = submit_mfe_prediction(sequence="GGGAAACCC", job_name="test_job")
        print(f"Submit result: {result}")

        if result.get("status") == "submitted":
            job_id = result.get("job_id")
            print(f"✅ Job submitted with ID: {job_id}")

            # Check job status
            status_result = get_job_status(job_id)
            print(f"Status: {status_result}")

            # List jobs
            list_result = list_jobs()
            print(f"Jobs: {list_result}")

            return True
        else:
            print(f"❌ Job submission failed: {result}")
            return False

    except Exception as e:
        print(f"❌ Job submission test failed with exception: {e}")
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

    # Test 2: Job submission
    if test_job_submission():
        tests_passed += 1

    print("\n" + "=" * 50)
    print(f"Tests passed: {tests_passed}/{total_tests}")

    if tests_passed == total_tests:
        print("🎉 All tests passed!")
        return True
    else:
        print(f"❌ {total_tests - tests_passed} test(s) failed!")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)