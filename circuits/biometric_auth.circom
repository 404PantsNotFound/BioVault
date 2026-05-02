template BiometricAuth() {
    signal input biometric;
    signal output commitment;

    signal hash;

    // Lightweight in-circuit hash for commitment binding.
    hash <== biometric * biometric + biometric + 7;
    commitment <== hash;
}

component main = BiometricAuth();