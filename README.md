# BioVault

[![Tests](https://github.com/404PantsNotFound/BioVault/actions/workflows/tests.yml/badge.svg)](https://github.com/404PantsNotFound/BioVault/actions/workflows/tests.yml)

A graduation project exploring fingerprint login where the server checks a cryptographic proof instead of a stored fingerprint. It combines a Flask API, a fuzzy-commitment key scheme, a Circom circuit and a Solidity identity registry.

> **Status: working prototype, not production software.** Each part runs and is tested, but they are not joined end to end yet, and the current circuit is not private. See [Known limitations](#known-limitations).

## How it works

```mermaid
flowchart LR
    F[Fingerprint scan] --> K[Fuzzy commitment<br/>derives a key]
    L[Liveness check] --> A
    K --> A[Flask API<br/>enroll and authenticate]
    C[Circom circuit] --> P[Groth16 proof]
    P --> S[BioVault.sol<br/>register, verify, revoke]
    A -. not connected yet .-> C
```

1. **Enroll:** a scan is turned into a 256-bit key and a helper string.
2. **Authenticate:** a new scan and the helper string must reproduce the same key.
3. **On chain:** the contract stores a commitment, verifies a Groth16 proof against it and lets the owner revoke it.

## What works today

| Part | Status |
|---|---|
| Flask API: enroll, authenticate, sensor and health endpoints | Working, with simulated sensors |
| Key from fingerprint (fuzzy commitment) | Working for identical scans, no error correction yet |
| Solidity registry and Groth16 verifier | Working, 11 tests, including a real proof |
| Circom circuit | Simplified placeholder, with a sample proof the contract accepts. The liveness circuit is unfinished |
| API to blockchain connection | Not working yet, the function names don't match the contract |
| Fingerprint sensor (AS608) and Pi Camera | Simulated in this repo, drivers not included |
| Liveness model | Simulated score, no trained model in this repo |

## Run it

Needs Python 3.11.

```bash
git clone https://github.com/404PantsNotFound/BioVault.git
cd BioVault
python3.11 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python -m backend.api.app
```

In a second terminal:

```bash
curl -X POST localhost:5000/api/auth/enroll -H "Content-Type: application/json" -d '{"user_id":"demo"}'
curl -X POST localhost:5000/api/auth/authenticate -H "Content-Type: application/json" -d '{"user_id":"demo"}'
```

The second call returns `"authenticated": true`. The simulated camera rejects about 1 scan in 20, so if you see "Liveness detection failed", send it again. Set `MOCK_FINGERPRINT_REPEAT=False` in `.env` and restart to make every scan a different finger, which is rejected. Enrolled users are kept in memory, so they are lost on restart.

## Tests

```bash
python -m pytest                              # 61 backend tests

cd contracts                                  # 11 contract tests, needs Node 22
npm ci --legacy-peer-deps
npm test
```

## Project layout

```
backend/api/         Flask app and routes
backend/crypto/      Fuzzy commitment and circuit input preparation
backend/sensor/      Sensor interfaces and simulated sensors
backend/blockchain/  web3.py connector
circuits/            Circom circuits and proof files
contracts/           Solidity contracts, tests and deploy script
tests/               Backend tests
```

## Known limitations

These need fixing before the project could protect anyone's identity:

- **The circuit is not private.** Its biometric input is a public signal, so it appears in the proof data. It must become a private input, with a proper hash such as Poseidon in place of the placeholder formula.
- **Proofs can be reused.** The contract's nonce is not part of the proof, so someone who sees a valid proof can resubmit it with the next nonce.
- **No error correction.** Real scans of the same finger differ slightly, and even one changed bit is rejected. This needs a code such as BCH or Reed-Solomon.
- **The enroll response includes the derived key.** That helps when debugging and must be removed for real use.

## Keys and secrets

Keys are read from `.env`, which git ignores. Use a throwaway testnet wallet, and never commit a real key.

## Team

Graduation project by a team of three at MAHE Dubai, including [Nikesh Singh](https://github.com/Nik-sh04).
