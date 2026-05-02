#!/usr/bin/env python3
"""
BioVault API Test Script - Windows PowerShell Compatible
Tests all endpoints and prints responses
Run: python test_api.py
"""

import requests
import json
from typing import Dict, Any

BASE_URL = "http://localhost:5000/api"

# ANSI color codes for better output
class Colors:
    GREEN = '\033[92m'
    BLUE = '\033[94m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_header(text: str) -> None:
    """Print a formatted header"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*70}")
    print(f"  {text}")
    print(f"{'='*70}{Colors.RESET}\n")

def print_success(text: str) -> None:
    """Print success message"""
    print(f"{Colors.GREEN}✓ {text}{Colors.RESET}")

def print_error(text: str) -> None:
    """Print error message"""
    print(f"{Colors.RED}✗ {text}{Colors.RESET}")

def print_info(label: str, value: Any) -> None:
    """Print info label and value"""
    print(f"{Colors.YELLOW}{label}:{Colors.RESET} {value}")

def test_health() -> bool:
    """Test GET /api/health"""
    print_header("TEST 1: Health Check")
    try:
        url = f"{BASE_URL}/health"
        print_info("URL", url)
        print_info("Method", "GET")
        
        response = requests.get(url, timeout=5)
        print_info("Status Code", response.status_code)
        
        if response.status_code == 200:
            data = response.json()
            print_info("Response", json.dumps(data, indent=2))
            print_success("Health check passed")
            return True
        else:
            print_error(f"Unexpected status code: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Connection failed: {e}")
        return False

def test_sensor_status() -> bool:
    """Test GET /api/sensor/status"""
    print_header("TEST 2: Sensor Status")
    try:
        url = f"{BASE_URL}/sensor/status"
        print_info("URL", url)
        print_info("Method", "GET")
        
        response = requests.get(url, timeout=5)
        print_info("Status Code", response.status_code)
        
        if response.status_code == 200:
            data = response.json()
            print_info("Response", json.dumps(data, indent=2))
            print_success("Sensor status retrieved")
            return True
        else:
            print_error(f"Unexpected status code: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Connection failed: {e}")
        return False

def test_fingerprint_capture() -> bool:
    """Test POST /api/sensor/fingerprint/capture"""
    print_header("TEST 3: Fingerprint Capture")
    try:
        url = f"{BASE_URL}/sensor/fingerprint/capture"
        print_info("URL", url)
        print_info("Method", "POST")
        
        payload = {"user_id": "test_user_001"}
        print_info("Payload", json.dumps(payload))
        
        response = requests.post(url, json=payload, timeout=5)
        print_info("Status Code", response.status_code)
        
        if response.status_code in [200, 201]:
            data = response.json()
            print_info("Response", json.dumps(data, indent=2))
            print_success("Fingerprint captured")
            return True
        else:
            print_error(f"Unexpected status code: {response.status_code}")
            print_error(f"Response: {response.text}")
            return False
    except Exception as e:
        print_error(f"Connection failed: {e}")
        return False

def test_liveness_detect() -> bool:
    """Test POST /api/sensor/liveness/detect"""
    print_header("TEST 4: Liveness Detection")
    try:
        url = f"{BASE_URL}/sensor/liveness/detect"
        print_info("URL", url)
        print_info("Method", "POST")
        
        payload = {"user_id": "test_user_001"}
        print_info("Payload", json.dumps(payload))
        
        response = requests.post(url, json=payload, timeout=5)
        print_info("Status Code", response.status_code)
        
        if response.status_code in [200, 201]:
            data = response.json()
            print_info("Response", json.dumps(data, indent=2))
            print_success("Liveness detected")
            return True
        else:
            print_error(f"Unexpected status code: {response.status_code}")
            print_error(f"Response: {response.text}")
            return False
    except Exception as e:
        print_error(f"Connection failed: {e}")
        return False

def main() -> None:
    """Run all API tests"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}")
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║                   BioVault API Test Suite (Windows)                ║")
    print("║                        Flask on localhost:5000                     ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    print(Colors.RESET)
    
    results = {
        "Health Check": test_health(),
        "Sensor Status": test_sensor_status(),
        "Fingerprint Capture": test_fingerprint_capture(),
        "Liveness Detection": test_liveness_detect(),
    }
    
    # Summary
    print_header("TEST SUMMARY")
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, passed_flag in results.items():
        status = f"{Colors.GREEN}PASS{Colors.RESET}" if passed_flag else f"{Colors.RED}FAIL{Colors.RESET}"
        print(f"  {test_name:.<45} {status}")
    
    print(f"\n{Colors.BOLD}Total: {passed}/{total} passed{Colors.RESET}")
    
    if passed == total:
        print_success("All tests passed!")
    else:
        print_error(f"{total - passed} test(s) failed")
    
    print()

if __name__ == "__main__":
    main()
