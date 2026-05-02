# CircomLib setup for BioVault
# This file documents circuit dependencies and setup

## Installation

1. Install Circom:
```bash
npm install -g circom
npm install -g snarkjs
```

2. Clone circomlib:
```bash
cd circuits
git clone https://github.com/iden3/circomlib.git
```

3. Build circuits:
```bash
python -m backend.circuits.compiler
```

## Circuit Files

- `biometric_auth.circom`: Main biometric authentication proof
- `liveness_proof.circom`: Liveness detection proof

## Public Signals (On-Chain)

### biometric_auth
- `publicKey`: Derived cryptographic key (32 bytes)
- `userIdHash`: Hash of user ID (field element)
- `helperString`: Error correction helper data (96 bytes)

### liveness_proof
- `livenessScore`: Liveness confidence score (0-100)
- `scoreHash`: Hash of score
- `threshold`: Minimum threshold

## Proof Verification Flow

1. User generates witness from biometric template
2. System creates ZK proof using witness
3. Proof is submitted to Solidity contract
4. Contract verifies proof using verification key
5. If valid, user is authenticated

## Performance Notes

- Circuit size: ~1M constraints (biometric_auth)
- Proof generation: ~30-60 seconds (on modern CPU)
- Proof size: ~1KB
- Verification: <100ms
