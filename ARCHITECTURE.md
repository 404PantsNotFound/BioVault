# BioVault Architecture Documentation

## System Overview

BioVault is a complete zero-knowledge biometric authentication system combining:
1. **Biometric Acquisition:** Mocked hardware sensors (with real hardware support)
2. **Cryptographic Derivation:** Fuzzy Extractor for stable key generation
3. **Zero-Knowledge Proofs:** Circom circuits for privacy-preserving verification
4. **Blockchain Integration:** Smart contracts on Ethereum Sepolia testnet
5. **REST API:** Flask backend for application integration

## High-Level Data Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                      ENROLLMENT FLOW                                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  1. BIOMETRIC CAPTURE                                                │
│     ├─ Fingerprint Sensor (Mock AS608)                              │
│     └─ Camera (Mock Pi Camera with Liveness Detection)              │
│                                                                       │
│  2. LIVENESS VERIFICATION                                            │
│     └─ CNN Model (TFLite) confirms user is present                  │
│                                                                       │
│  3. KEY GENERATION (Fuzzy Extractor)                                │
│     ├─ Hash biometric template                                      │
│     ├─ Generate random cryptographic key                            │
│     └─ Compute helper string (error correction)                     │
│                                                                       │
│  4. ZK CIRCUIT INPUT PREPARATION                                     │
│     ├─ Encode key as circuit inputs                                 │
│     ├─ Prepare helper string for circuit                            │
│     └─ Generate user ID hash                                        │
│                                                                       │
│  5. BLOCKCHAIN ENROLLMENT (Optional)                                │
│     ├─ Call BioVault.enrollBiometric() contract                     │
│     ├─ Store key hash + helper string on-chain                      │
│     └─ Emit UserEnrolled event                                      │
│                                                                       │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                   AUTHENTICATION FLOW                                │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  1. BIOMETRIC CAPTURE (Again)                                        │
│     ├─ Fingerprint Sensor (might be noisy)                          │
│     └─ Camera (liveness check)                                      │
│                                                                       │
│  2. KEY REPRODUCTION (Fuzzy Extractor)                              │
│     ├─ Apply error correction using stored helper string            │
│     ├─ Derive key from corrected biometric                          │
│     └─ Compare with original key                                    │
│                                                                       │
│  3. AUTHENTICATION DECISION                                          │
│     ├─ If keys match + liveness OK = authenticated                  │
│     └─ If keys don't match = rejected                               │
│                                                                       │
│  4. ZK PROOF GENERATION (Optional)                                  │
│     ├─ Create witness from biometric                                │
│     ├─ snarkjs generates Groth16 proof                              │
│     └─ Proof reveals nothing about biometric                        │
│                                                                       │
│  5. BLOCKCHAIN VERIFICATION (Optional)                              │
│     ├─ Send proof to contract                                       │
│     ├─ Groth16Verifier checks proof                                 │
│     ├─ Contract stores proof in history                             │
│     └─ Emit AuthenticationSuccess event                             │
│                                                                       │
└─────────────────────────────────────────────────────────────────────┘
```

## Module Deep Dives

### 1. Sensor Module (`backend/sensor/`)

**Abstract Interfaces:**
- `BiometricSensor`: Base class for all sensors
- `FingerprintSensor`: Fingerprint-specific interface
- `LivenessSensor`: Liveness detection interface

**Implementations:**
- `MockFingerprint`: AS608-compatible mock
  - Generates deterministic templates
  - Supports template matching (XOR-based similarity)
  - ~95% simulated liveness rate

- `MockCamera`: Pi Camera-compatible mock
  - Generates synthetic frames
  - Deterministic liveness detection
  - Realistic confidence scores

**Manager Pattern:**
- `SensorManager`: Singleton for sensor lifecycle
- Handles initialization, shutdown, sensor switching
- Real/Mock switching via `USE_REAL_SENSOR` flag

### 2. Crypto Module (`backend/crypto/`)

**Fuzzy Commitment Scheme:**
```
GENERATION:
  template ──┐
             ├──> Hash ──> Entropy
  secret key ┤
             └──> XOR ──> Helper String (public, non-secret)
  
REPRODUCTION:
  noisy_template ──┐
                  ├──> Error Correction (using helper string)
  helper_string ──┤
                  └──> Recovered Secret
                       (should match original if similarity > threshold)
```

**Key Components:**
- `FuzzyCommitmentExtractor`: Main extractor class
  - 256/384/512-bit keys
  - 64-bit error correction
  - HMAC-based key derivation
  - SHA-256 integrity verification

- `ZKProofBridge`: Circuit integration
  - Converts key material to circuit inputs
  - Handles field element mapping
  - Prepares verification inputs

- `BiometricKeyManager`: High-level manager
  - Enrollment/verification orchestration
  - In-memory storage (demo)
  - JSON export for circuit inputs

### 3. Circom Circuits (`circuits/`)

**biometric_auth.circom:**
- 1M+ constraints
- Proves knowledge of biometric producing specific key
- Public signals: publicKey, userIdHash, helperString
- Privacy: biometric never revealed

**liveness_proof.circom:**
- 256K+ constraints
- Proves liveness score above threshold
- Public signals: livenessScore, scoreHash, threshold
- Privacy: actual image data hidden

**Compilation & Proof System:**
- Circom → R1CS constraints
- snarkjs → Groth16 proofs
- BN254 pairing-friendly curve

### 4. Blockchain Module (`backend/blockchain/`)

**BioVault.sol - Main Contract:**
```solidity
// Key Functions:
enrollBiometric(keyHash, helperString, proof)
  - Enrolls user with ZK proof
  - Stores key hash + helper string
  - Emits UserEnrolled event

authenticate(proof, nonce)
  - Verifies ZK proof of authentication
  - Replay protection via nonce
  - Records proof in history

getProofCount(user) / getProofHistory(user, start, limit)
  - Query user's authentication history
  - Paginated retrieval
```

**Groth16Verifier.sol - Proof Verification:**
- Implements pairing checks
- BN254 curve compatibility
- Extensible for multiple circuits

**web3.py Integration:**
- `BlockchainConnector`: Low-level contract interactions
- `BiometricAuthenticator`: High-level enrollment/auth
- Automatic gas estimation
- Transaction waiting and receipt retrieval

### 5. Flask API (`backend/api/`)

**Architecture:**
- Application Factory pattern
- Blueprints for modular routes
- Global error handlers
- Dependency injection via `current_app`

**Route Groups:**

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Health check |
| `/version` | GET | API version |
| `/sensor/status` | GET | Sensor readiness |
| `/sensor/fingerprint/capture` | POST | Capture fingerprint |
| `/sensor/fingerprint/match` | POST | Compare templates |
| `/sensor/liveness/detect` | POST | Liveness check |
| `/auth/enroll` | POST | Enroll user |
| `/auth/authenticate` | POST | Authenticate user |
| `/status/config` | GET | Configuration status |
| `/status/ready` | GET | System readiness |

## Key Design Decisions

### 1. Production-Quality Code
- Type hints throughout
- Comprehensive error handling
- Structured logging
- Configurable via environment variables

### 2. Modularity
- Each component independently testable
- Clear interfaces (abstract base classes)
- Easy to extend or replace components
- Hardware/mock switching at runtime

### 3. Security First
- Fuzzy Extractor prevents biometric database attacks
- ZK proofs hide biometric data
- Replay protection via nonces
- Private keys not in code

### 4. Real Hardware Support
- Mock implementations now
- Designed for hardware replacement when available
- No code changes needed to switch
- Just install drivers + set `USE_REAL_SENSOR=True`

### 5. Testing
- 40+ unit tests
- Integration test patterns
- Mock implementations for testing
- Pytest configuration with coverage

## Data Security Model

### Attack Scenarios Addressed

| Attack | Mitigation |
|--------|-----------|
| Biometric database breach | Fuzzy Extractor never stores raw templates |
| Replay attacks | Blockchain nonce validation |
| Man-in-the-middle | HTTPS + signed transactions |
| Biometric spoofing | Liveness detection CNN |
| ZK proof forgery | Groth16 proof verification + curve security |
| Key derivation attacks | HMAC-based KDF + integrity checks |

## Performance Characteristics

| Operation | Time | Notes |
|-----------|------|-------|
| Fingerprint capture | ~100ms | Mock: instant |
| Liveness detection | ~50ms | Mock: TFLite ~200ms real |
| Key generation | ~10ms | HMAC-based derivation |
| Key reproduction | ~15ms | Error correction included |
| ZK proof generation | 30-60s | snarkjs on modern CPU |
| Blockchain transaction | 12-20s | Sepolia block time ~12s |
| Proof verification | <100ms | Pairing checks |

## Scalability Considerations

### Current Limitations
- In-memory user storage (demo)
- Single Flask process
- Local blockchain calls

### Production Scaling
- PostgreSQL/MongoDB for user data
- Redis for caching
- Gunicorn with multiple workers
- Load balancing
- Database indexing on user_id, enrollment_time

## Testing Strategy

### Test Coverage
- **Unit Tests**: Sensor, crypto, blockchain modules
- **Integration Tests**: Full enrollment/auth flows
- **API Tests**: Endpoint validation
- **Contract Tests**: Solidity contract logic (via Hardhat)

### Test Execution
```bash
# All tests
pytest

# With coverage report
pytest --cov=backend --cov-report=html

# Specific module
pytest tests/test_crypto_module.py -v

# Watch mode for development
pytest-watch
```

## Deployment Architecture

```
┌──────────────────────────────────────────┐
│          Production Setup                 │
├──────────────────────────────────────────┤
│                                           │
│  ┌─────────────────────────────────┐    │
│  │  Load Balancer (Nginx)          │    │
│  └──────────────┬──────────────────┘    │
│                 │                        │
│    ┌────────────┼────────────┐          │
│    │            │            │          │
│  ┌─┴──┐  ┌─────┴──┐  ┌─────┴──┐       │
│  │Gunic│  │Gunic   │  │Gunic   │       │
│  │orn1 │  │orn2    │  │orn3    │       │
│  └──┬──┘  └────┬───┘  └────┬───┘       │
│     │         │            │          │
│  ┌──────────────────────────────┐     │
│  │  PostgreSQL (User Data)      │     │
│  └──────────────────────────────┘     │
│                                       │
│  ┌──────────────────────────────┐    │
│  │  Redis (Cache)               │    │
│  └──────────────────────────────┘    │
│                                       │
│  ┌──────────────────────────────┐    │
│  │  Ethereum Sepolia (via RPC)  │    │
│  └──────────────────────────────┘    │
│                                       │
└──────────────────────────────────────────┘
```

## Future Enhancements

1. **Advanced Liveness Detection**
   - Multi-frame analysis
   - Challenge-response protocol
   - Spoof detection models

2. **Enhanced ZK Circuits**
   - Batch verification
   - Conditional proofs
   - Multi-modal biometric proofs

3. **Blockchain Optimization**
   - Layer 2 solutions (Polygon, Optimism)
   - Batch proof verification
   - Off-chain computation

4. **Mobile Integration**
   - iOS/Android authenticator apps
   - Biometric sensor APIs
   - Offline proof generation

5. **Advanced Features**
   - Multi-factor authentication
   - Threshold signatures
   - Decentralized identity
   - Privacy-preserving analytics

## References

- Juels & Wattenberg: "A fuzzy commitment scheme" (2002)
- Ben-Sasson et al: "Zerocash: Decentralized Anonymous Payments" (2014)
- snarkjs: https://github.com/iden3/snarkjs
- Circom: https://docs.circom.io/
- Ethereum: https://ethereum.org/
- Web3.py: https://web3py.readthedocs.io/
