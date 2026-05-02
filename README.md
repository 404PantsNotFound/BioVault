# BioVault - Zero-Knowledge Biometric Authentication System

A production-grade zero-knowledge biometric authentication system built with Python, Flask, Circom, and Solidity. Designed for graduation project with hardware integration capabilities (Raspberry Pi 4, AS608 fingerprint sensor, Pi Camera).

## Tech Stack

- **Backend:** Python + Flask (REST API)
- **Sensors:** Mocked AS608 fingerprint sensor + Pi Camera (hardware-ready)
- **Cryptography:** Fuzzy Extractor (biometric → crypto key)
- **Zero-Knowledge:** Circom + snarkjs (ZK-SNARKs)
- **Blockchain:** Solidity 0.8 + Hardhat + web3.py (Ethereum Sepolia)
- **AI:** TensorFlow Lite (liveness detection CNN)
- **Frontend:** React (later phase)

## Project Structure

```
biovault/
├── backend/
│   ├── sensor/         # Mocked AS608 + Pi Camera (hardware-ready)
│   ├── ai/             # Liveness detection (CNN with TFLite)
│   ├── crypto/         # Fuzzy extractor + ZKP bridge
│   ├── blockchain/     # web3.py contract interactions
│   └── api/            # Flask REST API
├── circuits/           # Circom ZK circuits
├── contracts/          # Solidity smart contracts
├── frontend/           # React UI (phase 2)
├── tests/              # Test suite
├── docs/               # Documentation
└── config.py           # Centralized configuration
```

## Quick Start

### 1. Setup Environment

```bash
pip install -r requirements.txt
cp .env .env.local
```

Configure `.env.local` with your settings.

### 2. Enable Mock Sensors (Development)

```bash
# In .env
USE_REAL_SENSOR=False
```

### 3. Run Flask API

```bash
python -m backend.api.app
```

### 4. Run Tests

```bash
pytest tests/ -v --cov=backend
```

## Development Roadmap

- [x] Project structure
- [x] Configuration management
- [ ] Mock sensor module (AS608 + Pi Camera)
- [ ] Fuzzy extractor implementation
- [ ] Circom ZK circuit
- [ ] Solidity contract
- [ ] Flask API with all endpoints
- [ ] End-to-end testing
- [ ] Hardware integration (when hardware arrives)

## Production Readiness

This codebase is built with production standards:
- Type hints throughout
- Comprehensive error handling
- Logging and monitoring
- Unit and integration tests
- Configuration management
- Security best practices

## Hardware Integration (Future)

When hardware arrives (Raspberry Pi 4, AS608, Pi Camera):

1. Set `USE_REAL_SENSOR=True` in `.env`
2. Install hardware drivers
3. Update sensor module with real implementations
4. No other code changes needed

## License

MIT - Graduation Project
