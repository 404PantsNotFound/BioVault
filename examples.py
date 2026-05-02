"""
BioVault Complete Example Workflow
Demonstrates full enrollment and authentication flow
"""

# ============================================================================
# Example 1: Direct Python API (No Flask)
# ============================================================================

def example_direct_python_flow():
    """Direct Python usage without Flask"""
    
    from backend.sensor.manager import SensorManager
    from backend.crypto.zk_bridge import BiometricKeyManager
    from backend.blockchain.connector import (
        BlockchainConnector, 
        BiometricAuthenticator, 
        ContractConfig
    )
    
    # Step 1: Initialize sensors
    print("="*70)
    print("STEP 1: Initialize Sensors")
    print("="*70)
    
    sensor_manager = SensorManager()
    sensor_manager.initialize_all()
    
    print(f"Fingerprint Sensor: {sensor_manager.fingerprint_sensor.is_ready()}")
    print(f"Liveness Sensor: {sensor_manager.liveness_sensor.is_ready()}")
    
    # Step 2: Capture biometric for enrollment
    print("\n" + "="*70)
    print("STEP 2: Capture Biometric for Enrollment")
    print("="*70)
    
    fingerprint_sensor = sensor_manager.get_fingerprint_sensor()
    liveness_sensor = sensor_manager.get_liveness_sensor()
    
    # Capture fingerprint
    fingerprint = fingerprint_sensor.capture_fingerprint()
    print(f"Fingerprint captured: quality={fingerprint.quality}, size={len(fingerprint.template)} bytes")
    
    # Check liveness
    liveness = liveness_sensor.detect_liveness()
    print(f"Liveness detection: is_alive={liveness.is_alive}, confidence={liveness.confidence:.2f}")
    
    # Step 3: Generate cryptographic key
    print("\n" + "="*70)
    print("STEP 3: Generate Cryptographic Key")
    print("="*70)
    
    key_manager = BiometricKeyManager()
    enrollment = key_manager.enroll_biometric("alice_001", fingerprint.template)
    
    print(f"Key generated: {enrollment['key_hex'][:32]}...")
    print(f"Helper string: {enrollment['helper_string_hex'][:32]}...")
    print(f"Enrolled at: {enrollment['enrolled_at']}")
    
    # Step 4: Verify with same biometric
    print("\n" + "="*70)
    print("STEP 4: Authentication with Same Biometric")
    print("="*70)
    
    # Capture biometric again (should be slightly different)
    fingerprint2 = fingerprint_sensor.capture_fingerprint()
    
    result = key_manager.verify_biometric("alice_001", fingerprint2.template)
    
    print(f"Verification result: {result['verified']}")
    print(f"Key match: {result['key_match']}")
    print(f"Verified at: {result['verified_at']}")
    
    # Step 5: Optional blockchain enrollment
    print("\n" + "="*70)
    print("STEP 5: Blockchain Integration (Optional)")
    print("="*70)
    
    # This requires real blockchain connection
    print("Blockchain enrollment would happen here if:")
    print("  1. ETHEREUM_PRIVATE_KEY is set in .env")
    print("  2. CONTRACT_ADDRESS is deployed")
    print("  3. Web3 connection is available")
    
    # Cleanup
    sensor_manager.shutdown_all()
    print("\nSensors shutdown")


# ============================================================================
# Example 2: REST API Calls (Using curl or requests)
# ============================================================================

def example_rest_api_flow():
    """Example REST API calls"""
    
    import requests
    import json
    
    BASE_URL = "http://localhost:5000/api"
    
    print("="*70)
    print("REST API Examples")
    print("="*70)
    
    # Health check
    print("\n1. Health Check")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Sensor status
    print("\n2. Get Sensor Status")
    response = requests.get(f"{BASE_URL}/sensor/status")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Capture fingerprint
    print("\n3. Capture Fingerprint")
    response = requests.post(f"{BASE_URL}/sensor/fingerprint/capture")
    if response.status_code == 200:
        data = response.json()
        template_hex = data['template_hex']
        print(f"Fingerprint quality: {data['quality']}")
        print(f"Template preview: {template_hex}")
    else:
        print(f"Error: {response.json()}")
    
    # Detect liveness
    print("\n4. Detect Liveness")
    response = requests.post(f"{BASE_URL}/sensor/liveness/detect")
    if response.status_code == 200:
        data = response.json()
        print(f"Is alive: {data['is_alive']}")
        print(f"Confidence: {data['confidence']:.2f}")
    else:
        print(f"Error: {response.json()}")
    
    # Enroll user
    print("\n5. Enroll User")
    response = requests.post(
        f"{BASE_URL}/auth/enroll",
        json={
            "user_id": "alice_001",
            "user_address": "0x1234567890123456789012345678901234567890"  # Optional
        }
    )
    if response.status_code == 201:
        data = response.json()
        print(f"Enrolled: {data['enrolled']}")
        print(f"Key: {data['biometric_key_hex'][:32]}...")
        print(f"Confidence: {data['combined_confidence']:.2f}")
    else:
        print(f"Error: {response.json()}")
    
    # Authenticate user
    print("\n6. Authenticate User")
    response = requests.post(
        f"{BASE_URL}/auth/authenticate",
        json={
            "user_id": "alice_001",
            "user_address": "0x1234567890123456789012345678901234567890"  # Optional
        }
    )
    if response.status_code == 200:
        data = response.json()
        print(f"Authenticated: {data['authenticated']}")
        print(f"Confidence: {data['combined_confidence']:.2f}")
    else:
        print(f"Error: {response.json()}")


# ============================================================================
# Example 3: Testing Workflow
# ============================================================================

def example_testing_workflow():
    """Example test execution"""
    
    import subprocess
    
    print("="*70)
    print("Testing Workflow")
    print("="*70)
    
    # Run all tests
    print("\n1. Running all tests...")
    result = subprocess.run(
        ["pytest", "tests/", "-v", "--tb=short"],
        capture_output=True,
        text=True
    )
    print(result.stdout)
    
    if result.returncode == 0:
        print("✓ All tests passed!")
    else:
        print("✗ Some tests failed")
    
    # Run with coverage
    print("\n2. Running tests with coverage...")
    result = subprocess.run(
        ["pytest", "tests/", "--cov=backend", "--cov-report=term-missing"],
        capture_output=True,
        text=True
    )
    print(result.stdout)


# ============================================================================
# Example 4: Curl Commands
# ============================================================================

CURL_EXAMPLES = """
# Health Check
curl http://localhost:5000/api/health

# Get Sensor Status
curl http://localhost:5000/api/sensor/status

# Capture Fingerprint
curl -X POST http://localhost:5000/api/sensor/fingerprint/capture

# Detect Liveness
curl -X POST http://localhost:5000/api/sensor/liveness/detect

# Enroll User
curl -X POST http://localhost:5000/api/auth/enroll \\
  -H "Content-Type: application/json" \\
  -d '{
    "user_id": "alice_001",
    "user_address": "0x1234567890123456789012345678901234567890"
  }'

# Authenticate User
curl -X POST http://localhost:5000/api/auth/authenticate \\
  -H "Content-Type: application/json" \\
  -d '{
    "user_id": "alice_001",
    "user_address": "0x1234567890123456789012345678901234567890"
  }'

# Match Fingerprints
curl -X POST http://localhost:5000/api/sensor/fingerprint/match \\
  -H "Content-Type: application/json" \\
  -d '{
    "template1_hex": "abcd1234...",
    "template2_hex": "abcd1234..."
  }'
"""


# ============================================================================
# Example 5: Configuration
# ============================================================================

ENV_EXAMPLES = """
# .env configuration examples

# For mock sensors (development)
USE_REAL_SENSOR=False
MOCK_FINGERPRINT_QUALITY=95
MOCK_LIVENESS_SCORE=0.98

# For blockchain integration (optional)
ETHEREUM_RPC_URL=https://sepolia.infura.io/v3/YOUR_INFURA_KEY
ETHEREUM_PRIVATE_KEY=0xYOUR_PRIVATE_KEY
CONTRACT_ADDRESS=0xYOUR_CONTRACT_ADDRESS

# Flask configuration
FLASK_ENV=development
SECRET_KEY=your-secret-key

# Logging
LOG_LEVEL=INFO
"""


if __name__ == "__main__":
    print("\nBioVault Example Workflows")
    print("="*70)
    
    # Show examples
    print("\nExample 1: Direct Python API")
    print("-"*70)
    print("# example_direct_python_flow()")
    
    print("\n\nExample 2: REST API Calls")
    print("-"*70)
    print("# example_rest_api_flow()")
    
    print("\n\nExample 3: Testing")
    print("-"*70)
    print("# example_testing_workflow()")
    
    print("\n\nExample 4: Curl Commands")
    print("-"*70)
    print(CURL_EXAMPLES)
    
    print("\n\nExample 5: Configuration")
    print("-"*70)
    print(ENV_EXAMPLES)
    
    print("\n" + "="*70)
    print("To run examples:")
    print("  1. python -m backend.api.app  # Start server")
    print("  2. python examples.py          # Run examples")
    print("  3. pytest tests/ -v            # Run tests")
    print("="*70)
