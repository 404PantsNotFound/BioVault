# BioVault

University prototype: Flask API (`backend/`), Circom circuits (`circuits/`), Hardhat contracts (`contracts/`).

- Python 3.11. Run `python -m pytest` before finishing. Tests must not need a network connection.
- Contracts: `cd contracts && npm ci --legacy-peer-deps && npm test`.
- Never add real keys, RPC URLs with keys, or `.env` files. Never log keys, fingerprint data or RPC URLs.
- Do not weaken or delete a test to make it pass.
- Keep changes small and the code simple enough for students to explain.
- Do not describe the project as production-ready. Update "Known limitations" in the README when one is fixed.
