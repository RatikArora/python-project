
"""
Test runner script with different test scenarios.
"""
import subprocess
import sys
import os

def run_command(cmd):
    """Run command and return success status."""
    print(f"🚀 Running: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("✅ SUCCESS")
        if result.stdout:
            print(result.stdout)
    else:
        print("❌ FAILED")
        if result.stderr:
            print(result.stderr)
        if result.stdout:
            print(result.stdout)
    
    return result.returncode == 0

def main():
    """Run different test scenarios."""
    print("🧪 Starting Test Suite")
    
    # Test scenarios
    scenarios = [
        ("Unit Tests", "python -m pytest tests/unit/ -v"),
    ]
    
    results = {}
    
    for name, command in scenarios:
        print(f"\n{'='*50}")
        print(f"📋 {name}")
        print('='*50)
        
        success = run_command(command)
        results[name] = "✅ PASSED" if success else "❌ FAILED"
    
    # Summary
    print(f"\n{'='*50}")
    print("📊 TEST SUMMARY")
    print('='*50)
    
    for scenario, result in results.items():
        print(f"{scenario}: {result}")
    
    # Exit with error if any tests failed
    if "❌ FAILED" in results.values():
        sys.exit(1)
    else:
        print("\n🎉 All tests passed!")

if __name__ == "__main__":
    main()
