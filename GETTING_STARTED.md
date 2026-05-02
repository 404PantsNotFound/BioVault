# BioVault Getting Started Guide

## Project Overview

BioVault is a production-grade Zero-Knowledge Biometric Authentication System built with:
- **Backend:** Python + Flask REST API
- **Biometrics:** Mocked AS608 fingerprint sensor + Pi Camera with liveness detection
- **Cryptography:** Fuzzy Extractor (biometric → cryptographic key)
- **Zero-Knowledge:** Circom + snarkjs (Groth16 ZK-SNARKs)
- **Blockchain:** Solidity smart contracts on Ethereum Sepolia testnet
- **Integration:** web3.py for blockchain interactions

## Quick Start

### 1. Install Dependencies

```bash
# Clone or navigate to project directory
cd Biovault

# Create Python virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Install Node.js dependencies (for Circom)
npm install -g circom snarkjs

# Optional: Clone circomlib for circuit development
cd circuits
git clone https://github.com/iden3/circomlib.git
cd ..
```

### 2. Configure Environment

```bash
# Copy .env template and edit with your settings
cp .env .env.local

# Edit .env.local with your values:
# - ETHEREUM_RPC_URL: Your Infura/Alchemy endpoint
# - ETHEREUM_PRIVATE_KEY: Your private key (for contract deployment)
# - CONTRACT_ADDRESS: Deployed BioVault contract address
```

### 3. Run Flask API Server

```bash
# Start the development server
python -m backend.api.app

# API will be available at: http://localhost:5000/api
```

### 4. Run Tests

```bash
# Run all tests
pytest

# Run specific test suite
pytest tests/test_sensor_module.py -v
pytest tests/test_crypto_module.py -v
pytest tests/test_blockchain_module.py -v

# Run with coverage
pytest --cov=backend --cov-report=html
```

## API Endpoints

### Health & Status

```bash
# Health check
GET /api/health

# API version
GET /api/version

# System status
GET /api/status/config
GET /api/status/ready

# Sensor status
GET /api/sensor/status
```

### Biometric Operations

```bash
# Capture fingerprint
POST /api/sensor/fingerprint/capture
Body: {} (empty)

# Match fingerprints
POST /api/sensor/fingerprint/match
Body: {
    "template1_hex": "...",
    "template2_hex": "..."
}

# Detect liveness
POST /api/sensor/liveness/detect
Body: {} (empty)
```

### Authentication Flow

```bash
# Enroll new user with biometric
POST /api/auth/enroll
Body: {
    "user_id": "user_123",
    "user_address": "0x..." (optional for blockchain)
}

# Authenticate with biometric
POST /api/auth/authenticate
Body: {
    "user_id": "user_123",
    "user_address": "0x..." (optional),
    "nonce": 12345 (optional for replay protection)
}

# Check enrollment status
GET /api/auth/enrollment-status/<user_id>
```

## Module Architecture

### 1. Sensor Module (`backend/sensor/`)

Handles biometric capture with hardware/mock switching:

- `__init__.py`: Abstract sensor interfaces
- `mock_fingerprint.py`: Mocked AS608 fingerprint sensor
- `mock_camera.py`: Mocked Pi Camera with liveness detection
- `manager.py`: Sensor lifecycle management

**Usage:**
```python
from backend.sensor.manager import SensorManager

manager = SensorManager()
manager.initialize_all()

fingerprint = manager.get_fingerprint_sensor()
template = fingerprint.capture_fingerprint()

camera = manager.get_liveness_sensor()
liveness = camera.detect_liveness()

manager.shutdown_all()
```

### 2. Crypto Module (`backend/crypto/`)

Converts biometrics to cryptographic keys:

- `fuzzy_extractor.py`: Fuzzy Commitment Scheme implementation
- `zk_bridge.py`: ZK-SNARK circuit input preparation

**Usage:**
```python
from backend.crypto.zk_bridge import BiometricKeyManager

manager = BiometricKeyManager()

# Enrollment
enrollment = manager.enroll_biometric("user_123", biometric_template)

# Verification
result = manager.verify_biometric("user_123", noisy_template)
```

### 3. Blockchain Module (`backend/blockchain/`)

Smart contract interactions:

- `connector.py`: Web3.py blockchain interface
- `BioVault.sol`: Main authentication contract
- `Groth16Verifier.sol`: ZK proof verification

**Usage:**
```python
from backend.blockchain.connector import BlockchainConnector, BiometricAuthenticator

config = ContractConfig(
    rpc_url="https://sepolia.infura.io/v3/YOUR_KEY",
    contract_address="0x...",
    private_key="0x..."
)

blockchain = BlockchainConnector(config)
authenticator = BiometricAuthenticator(blockchain)

# Enroll on-chain
tx_hash = authenticator.enroll_on_chain(key_hash, helper_string, proof)

# Authenticate on-chain
tx_hash = authenticator.authenticate_on_chain(proof, nonce)
```

### 4. API Module (`backend/api/`)

Flask REST API:

- `__init__.py`: Flask app factory
- `routes.py`: All API endpoints
- `app.py`: Entry point

## Hardware Integration (When Hardware Arrives)

To switch from mock sensors to real hardware:

1. Set `USE_REAL_SENSOR=True` in `.env`
2. Install hardware drivers for Raspberry Pi 4:
   ```bash
   pip install adafruit-circuitpython-fingerprint
   pip install picamera
   pip install tensorflow-lite
   ```
3. Implement real sensor classes in:
   - `backend/sensor/fingerprint_as608.py`
   - `backend/sensor/camera_pi.py`
4. Update `SensorManager.py` to use real implementations
5. No other code changes needed

## Development Workflow

### Testing

```bash
# Run tests during development
pytest --watch

# Run specific test with debug output
pytest tests/test_sensor_module.py::TestMockFingerprint::test_capture -vv -s

# Generate coverage report
pytest --cov=backend --cov-report=html
open htmlcov/index.html
```

### Code Quality

```bash
# Format code
black backend/ tests/

# Lint code
flake8 backend/ tests/

# Type checking
mypy backend/
```

### Debugging

```bash
# Enable debug logging
export LOG_LEVEL=DEBUG

# Run with Python debugger
python -m pdb -m backend.api.app

# Flask debug mode
export FLASK_ENV=development
export FLASK_DEBUG=True
python -m backend.api.app
```

## Production Deployment

### Smart Contract Deployment

```bash
# Compile contracts
npx hardhat compile

# Deploy to Sepolia testnet
npx hardhat run scripts/deploy.js --network sepolia

# Verify on Etherscan
npx hardhat verify --network sepolia DEPLOYED_ADDRESS "constructor_args"
```

### API Deployment

```bash
# Using Gunicorn (production server)
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 'backend.api:create_app()'

# Using Docker
docker build -t biovault .
docker run -p 5000:5000 biovault
```

## Security Checklist

- [ ] Never commit `.env` with real private keys
- [ ] Use hardware security module for key storage in production
- [ ] Enable contract pause mechanism
- [ ] Implement rate limiting on API endpoints
- [ ] Use HTTPS in production
- [ ] Implement proper access control
- [ ] Audit ZK circuits before production
- [ ] Test error scenarios thoroughly
- [ ] Monitor contract for suspicious activity
- [ ] Regular security updates to dependencies

## Troubleshooting

### Flask server won't start
```bash
# Check if port 5000 is in use
lsof -i :5000
# Kill process if needed
kill -9 <PID>
```

### Sensor initialization fails
```bash
# Check USE_REAL_SENSOR setting
grep USE_REAL_SENSOR .env

# Verify sensor manager initialization
python -c "from backend.sensor.manager import SensorManager; SensorManager().initialize_all()"
```

### Web3 connection fails
```bash
# Test RPC endpoint
curl -X POST https://sepolia.infura.io/v3/YOUR_KEY \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"web3_clientVersion","params":[],"id":1}'
```

### Tests fail
```bash
# Ensure pytest.ini is in project root
pytest --co  # Show test collection

# Run with verbose output
pytest -vv -s tests/
```

## Next Steps

1. Deploy contracts to Sepolia testnet
2. Integrate real hardware (when available)
3. Implement database for user management
4. Build React frontend
5. Add mobile authenticator app
6. Implement advanced liveness detection (spoof prevention)
7. Add multi-factor authentication
8. Deploy to production mainnet

## Support & Resources

- [Circom Documentation](https://docs.circom.io/)
- [snarkjs GitHub](https://github.com/iden3/snarkjs)
- [web3.py Documentation](https://web3py.readthedocs.io/)
- [Solidity by Example](https://solidity-by-example.org/)
- [Ethereum Sepolia Faucet](https://sepolia-faucet.pk910.de/)

## License

MIT - Graduation Project
