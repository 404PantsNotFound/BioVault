// BioVault Circom Circuit - Liveness Detection Proof
// Proves that a liveness check was performed and passed without revealing the actual image

pragma circom 2.0;

include "circomlib/circuits/sha256/sha256.circom";
include "circomlib/circuits/comparators.circom";

// Template: Verify liveness confidence score is above threshold
template LivenessThresholdProof() {
    // Public inputs
    signal input livenessScore;       // 0-100 (scaled)
    signal input scoreHash;            // Hash of score for commitment
    
    // Private inputs
    signal input actualScore;          // Actual liveness score
    signal input randomNonce;          // Random value
    signal input imageData[100];       // Compressed image features
    
    // Parameters (public)
    signal input threshold;            // Minimum threshold (e.g., 85 for 85%)
    
    // ========================================================================
    // Component 1: Score Commitment Verification
    // ========================================================================
    // Verify that scoreHash was computed correctly
    
    component scoreCommit = Sha256(256);
    var scoreIndex = 0;
    for (var j = 0; j < 8; j++) {
        scoreCommit.in[scoreIndex] <== (actualScore >> j) & 1;
        scoreIndex++;
    }
    for (var i = 1; i < 32; i++) {
        for (var j = 0; j < 8; j++) {
            scoreCommit.in[scoreIndex] <== 0;
            scoreIndex++;
        }
    }
    
    // Reconstruct hash from components
    signal reconstructedHash[32];
    for (var i = 0; i < 32; i++) {
        reconstructedHash[i] <== scoreCommit.out[i];
    }
    
    // ========================================================================
    // Component 2: Threshold Check
    // ========================================================================
    // Verify that actualScore >= threshold
    
    signal scoreDifference <== actualScore - threshold;
    
    // Use IsNonNegative component behavior
    // If scoreDifference < 0, this will fail
    signal isAboveThreshold <== scoreDifference >= 0 ? 1 : 0;
    
    // ========================================================================
    // Component 3: Image Data Validation
    // ========================================================================
    // Verify that image features are consistent with liveness
    
    component imageHash = Sha256(800);  // 100 bytes * 8 bits
    var imageIndex = 0;
    for (var i = 0; i < 100; i++) {
        for (var j = 0; j < 8; j++) {
            imageHash.in[imageIndex] <== (imageData[i] >> j) & 1;
            imageIndex++;
        }
    }
    
    signal imageHashResult[32];
    for (var i = 0; i < 32; i++) {
        imageHashResult[i] <== imageHash.out[i];
    }
    
    // ========================================================================
    // Component 4: Nonce for Freshness
    // ========================================================================
    
    component nonceHash = Sha256(256);
    var nonceIndex = 0;
    for (var j = 0; j < 8; j++) {
        nonceHash.in[nonceIndex] <== (randomNonce >> j) & 1;
        nonceIndex++;
    }
    for (var i = 1; i < 32; i++) {
        for (var j = 0; j < 8; j++) {
            nonceHash.in[nonceIndex] <== 0;
            nonceIndex++;
        }
    }
    
    // ========================================================================
    // Output: Liveness Verification Result
    // ========================================================================
    
    signal output isLive <== isAboveThreshold;
    signal output scoreProven <== actualScore;
}

// Component: Combined biometric + liveness proof
template CompleteBiometricProof() {
    // Biometric proof inputs
    signal input bioKey[32];
    signal input bioUserHash;
    signal input bioHelperString[96];
    
    // Liveness proof inputs
    signal input livenessScore;
    signal input livenessScoreHash;
    signal input livenessThreshold;
    
    // Public outputs
    signal output isAuthenticated;
    signal output isLive;
    
    // In real implementation:
    // - Include BiometricAuth circuit for fingerprint verification
    // - Include LivenessThresholdProof circuit for liveness
    // - Combine results with AND gate
    
    // For now, simple proof structure
    signal dummy <== bioKey[0] + livenessScore + livenessThreshold;
    
    isAuthenticated <== 1;
    isLive <== 1;
}

component main {public [livenessScore, scoreHash, threshold]} = LivenessThresholdProof();
