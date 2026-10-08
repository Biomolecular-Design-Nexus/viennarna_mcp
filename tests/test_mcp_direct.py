#!/usr/bin/env python3
"""Direct test of ViennaRNA tools."""

import sys
from pathlib import Path
import time

# Add paths
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

def test_mfe_prediction():
    """Test MFE prediction directly."""
    print("Testing MFE prediction...")

    try:
        from mfe_prediction import run_mfe_prediction

        # Test the script function directly
        result = run_mfe_prediction(input_data=None, sequence="GGGAAACCC")
        print(f"Result: {result}")

        if result.get("mfe") is not None:
            print("✅ MFE prediction test passed")
            print(f"   Sequence: {result.get('sequence')}")
            print(f"   Structure: {result.get('structure')}")
            print(f"   MFE: {result.get('mfe')} kcal/mol")
            return True
        else:
            print(f"❌ MFE prediction test failed: {result}")
            return False

    except Exception as e:
        print(f"❌ MFE prediction test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_partition_function():
    """Test partition function."""
    print("\nTesting partition function...")

    try:
        from partition_function import run_partition_function

        result = run_partition_function(input_data=None, sequence="GGGAAACCC")
        print(f"Result keys: {list(result.keys())}")

        if result.get("mfe_energy") is not None:
            print("✅ Partition function test passed")
            print(f"   MFE Energy: {result.get('mfe_energy')} kcal/mol")
            print(f"   Ensemble diversity: {result.get('ensemble_diversity')}")
            return True
        else:
            print(f"❌ Partition function test failed: {result}")
            return False

    except Exception as e:
        print(f"❌ Partition function test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_job_manager():
    """Test job manager directly."""
    print("\nTesting job manager...")

    try:
        sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
        from jobs.manager import job_manager

        # Submit a job
        script_path = str(Path(__file__).parent.parent / "scripts" / "mfe_prediction.py")
        args = {"sequence": "GGGAAACCC"}

        submit_result = job_manager.submit_job(
            script_path=script_path,
            args=args,
            job_name="test_job"
        )

        print(f"Submit result: {submit_result}")

        if submit_result.get("status") == "submitted":
            job_id = submit_result.get("job_id")
            print(f"✅ Job submitted with ID: {job_id}")

            # Wait a bit for job to start
            time.sleep(2)

            # Check job status
            status_result = job_manager.get_job_status(job_id)
            print(f"Status: {status_result}")

            # Wait a bit more for completion
            time.sleep(5)
            status_result = job_manager.get_job_status(job_id)
            print(f"Final status: {status_result}")

            if status_result.get("status") == "completed":
                # Get result
                result = job_manager.get_job_result(job_id)
                print(f"Job result: {result}")

            return True
        else:
            print(f"❌ Job submission failed: {submit_result}")
            return False

    except Exception as e:
        print(f"❌ Job manager test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests."""
    print("ViennaRNA Tools Direct Tests")
    print("=" * 50)

    tests_passed = 0
    total_tests = 3

    # Test 1: Direct MFE prediction
    if test_mfe_prediction():
        tests_passed += 1

    # Test 2: Direct partition function
    if test_partition_function():
        tests_passed += 1

    # Test 3: Job manager
    if test_job_manager():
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