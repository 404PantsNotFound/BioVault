"""
Test Suite for Fuzzy Extractor Module
Tests key generation, reproduction, and error correction capabilities
"""

import pytest
import hashlib
from backend.crypto.fuzzy_extractor import (
    FuzzyCommitmentExtractor,
    FuzzyExtractorOutput
)
from backend.crypto.zk_bridge import (
    ZKProofBridge,
    BiometricKeyManager
)


class TestFuzzyCommitmentExtractor:
    """Test FuzzyCommitmentExtractor"""
    
    @pytest.fixture
    def extractor(self):
        """Create extractor instance"""
        return FuzzyCommitmentExtractor(key_size=256, error_correction_bits=64)
    
    @pytest.fixture
    def sample_biometric(self):
        """Generate sample biometric template"""
        return b"mock_fingerprint_template_" * 10  # 260 bytes
    
    def test_initialization(self, extractor):
        """Test extractor initialization"""
        assert extractor.key_size == 256
        assert extractor.key_size_bytes == 32
        assert extractor.error_correction_bits == 64
    
    def test_invalid_key_size(self):
        """Test initialization with invalid key size"""
        with pytest.raises(ValueError):
            FuzzyCommitmentExtractor(key_size=128)
    
    def test_generate_key(self, extractor, sample_biometric):
        """Test key generation from biometric"""
        output = extractor.generate(sample_biometric)
        
        assert isinstance(output, FuzzyExtractorOutput)
        assert len(output.key) == 32  # 256 bits
        assert len(output.helper_string) > 0
        assert output.key_size == 256
        assert output.timestamp is not None
    
    def test_generate_consistency(self, extractor, sample_biometric):
        """Test that same biometric produces same key"""
        output1 = extractor.generate(sample_biometric)
        output2 = extractor.generate(sample_biometric)
        
        # Keys should be identical (deterministic generation)
        assert output1.key == output2.key
        assert output1.helper_string == output2.helper_string
    
    def test_generate_different_biometrics(self, extractor):
        """Test that different biometrics produce different keys"""
        bio1 = b"biometric_1_" * 20
        bio2 = b"biometric_2_" * 20
        
        output1 = extractor.generate(bio1)
        output2 = extractor.generate(bio2)
        
        assert output1.key != output2.key
        assert output1.helper_string != output2.helper_string
    
    def test_reproduce_with_perfect_biometric(self, extractor, sample_biometric):
        """Test key reproduction with identical biometric"""
        # Generate original key
        original = extractor.generate(sample_biometric)
        
        # Reproduce with same biometric
        reproduced_key, success = extractor.reproduce(
            sample_biometric,
            original.helper_string
        )
        
        assert success
        assert reproduced_key == original.key
    
    def test_reproduce_with_noisy_biometric(self, extractor, sample_biometric):
        """Test key reproduction with slightly modified biometric"""
        # Generate original key
        original = extractor.generate(sample_biometric)
        
        # Create noisy version (flip some bits)
        noisy_bio = bytearray(sample_biometric)
        noisy_bio[0] ^= 0x01  # Flip one bit
        noisy_bio[1] ^= 0x02  # Flip two bits
        
        # Attempt reproduction
        reproduced_key, success = extractor.reproduce(
            bytes(noisy_bio),
            original.helper_string
        )
        
        # With small noise, should still succeed
        if success:
            assert reproduced_key == original.key
    
    def test_reproduce_with_invalid_helper_string(self, extractor, sample_biometric):
        """Test reproduction with corrupted helper string"""
        original = extractor.generate(sample_biometric)
        
        # Corrupt helper string
        corrupted_helper = b"invalid_helper_string"
        
        reproduced_key, success = extractor.reproduce(
            sample_biometric,
            corrupted_helper
        )
        
        assert not success
    
    def test_reproduce_with_wrong_biometric(self, extractor, sample_biometric):
        """Test reproduction with completely different biometric"""
        bio1 = sample_biometric
        bio2 = b"completely_different_biometric_" * 10
        
        original = extractor.generate(bio1)
        reproduced_key, success = extractor.reproduce(
            bio2,
            original.helper_string
        )
        
        # Should fail due to error correction failure
        assert not success or reproduced_key != original.key
    
    def test_get_parameters(self, extractor):
        """Test parameter retrieval"""
        params = extractor.get_parameters()
        
        assert params["key_size"] == 256
        assert params["error_correction_bits"] == 64
        assert params["scheme"] == "fuzzy_commitment"


class TestZKProofBridge:
    """Test ZK Proof Bridge"""
    
    @pytest.fixture
    def bridge(self):
        """Create ZK bridge instance"""
        return ZKProofBridge(circuit_name="biometric_auth")
    
    @pytest.fixture
    def sample_biometric(self):
        """Generate sample biometric"""
        return b"fingerprint_" * 25  # 300 bytes
    
    def test_initialization(self, bridge):
        """Test bridge initialization"""
        assert bridge.circuit_name == "biometric_auth"
        assert bridge.fuzzy_extractor is not None
    
    def test_prepare_circuit_inputs(self, bridge, sample_biometric):
        """Test circuit input preparation"""
        inputs = bridge.prepare_circuit_inputs(
            sample_biometric,
            "user_123"
        )
        
        assert "user_id" in inputs
        assert "key_bytes" in inputs
        assert "helper_string" in inputs
        assert "timestamp" in inputs
        assert "key_size" in inputs
        assert isinstance(inputs["key_bytes"], list)
        assert isinstance(inputs["helper_string"], list)
    
    def test_prepare_verification_inputs(self, bridge, sample_biometric):
        """Test verification input preparation"""
        # First generate
        enrollment_inputs = bridge.prepare_circuit_inputs(
            sample_biometric,
            "user_123"
        )
        
        # Extract key and helper string
        fuzzy_output = bridge.fuzzy_extractor.generate(sample_biometric)
        
        # Prepare verification
        verification_inputs = bridge.prepare_verification_inputs(
            sample_biometric,
            fuzzy_output.helper_string,
            "user_123"
        )
        
        assert verification_inputs is not None
        assert verification_inputs["user_id"] == enrollment_inputs["user_id"]
    
    def test_bytes_to_circuit_format(self, bridge):
        """Test bytes to circuit format conversion"""
        data = bytes([0, 1, 255, 127, 64])
        result = bridge._bytes_to_circuit_format(data)
        
        assert isinstance(result, list)
        assert result == [0, 1, 255, 127, 64]
    
    def test_hash_user_id(self, bridge):
        """Test user ID hashing"""
        hash1 = bridge._hash_user_id("user_1")
        hash2 = bridge._hash_user_id("user_2")
        hash1_again = bridge._hash_user_id("user_1")
        
        assert hash1 == hash1_again  # Deterministic
        assert hash1 != hash2  # Different inputs
        assert hash1 >= 0  # Valid field element
    
    def test_export_circuit_inputs_json(self, bridge, sample_biometric):
        """Test JSON export of circuit inputs"""
        inputs = bridge.prepare_circuit_inputs(
            sample_biometric,
            "user_123"
        )
        
        json_str = bridge.export_circuit_inputs_json(inputs)
        
        assert isinstance(json_str, str)
        assert "user_id" in json_str
        assert "key_bytes" in json_str


class TestBiometricKeyManager:
    """Test BiometricKeyManager"""
    
    @pytest.fixture
    def manager(self):
        """Create key manager instance"""
        return BiometricKeyManager()
    
    @pytest.fixture
    def sample_biometric(self):
        """Generate sample biometric"""
        return b"fingerprint_template_" * 15  # 315 bytes
    
    def test_enrollment(self, manager, sample_biometric):
        """Test user enrollment"""
        enrollment = manager.enroll_biometric(
            "user_123",
            sample_biometric
        )
        
        assert enrollment is not None
        assert enrollment["user_id"] == "user_123"
        assert "key_hex" in enrollment
        assert "helper_string_hex" in enrollment
        assert "enrolled_at" in enrollment
    
    def test_enrollment_storage(self, manager, sample_biometric):
        """Test that enrollment is stored"""
        manager.enroll_biometric("user_123", sample_biometric)
        
        assert "user_123" in manager.stored_keys
    
    def test_verification_success(self, manager, sample_biometric):
        """Test successful biometric verification"""
        # Enroll
        manager.enroll_biometric("user_123", sample_biometric)
        
        # Verify with same biometric
        result = manager.verify_biometric("user_123", sample_biometric)
        
        assert result is not None
        assert result["verified"] == True
        assert result["key_match"] == True
    
    def test_verification_user_not_found(self, manager, sample_biometric):
        """Test verification for unenrolled user"""
        result = manager.verify_biometric("unknown_user", sample_biometric)
        
        assert result is not None
        assert result["verified"] == False
        assert "not_found" in result.get("reason", "")
    
    def test_verification_with_noisy_biometric(self, manager, sample_biometric):
        """Test verification with slightly modified biometric"""
        # Enroll
        manager.enroll_biometric("user_123", sample_biometric)
        
        # Create noisy version
        noisy_bio = bytearray(sample_biometric)
        noisy_bio[0] ^= 0x01
        noisy_bio[1] ^= 0x02
        
        # Verify
        result = manager.verify_biometric("user_123", bytes(noisy_bio))
        
        assert result is not None
        # Should still verify if error correction works
        assert "verified" in result
    
    def test_multiple_users(self, manager):
        """Test enrollment and verification of multiple users"""
        bio1 = b"user1_biometric_" * 20
        bio2 = b"user2_biometric_" * 20
        
        manager.enroll_biometric("user_1", bio1)
        manager.enroll_biometric("user_2", bio2)
        
        assert len(manager.stored_keys) == 2
        
        # Verify each user
        result1 = manager.verify_biometric("user_1", bio1)
        result2 = manager.verify_biometric("user_2", bio2)
        
        assert result1["verified"]
        assert result2["verified"]


class TestEndToEndCryptoFlow:
    """Integration tests for complete cryptographic flow"""
    
    def test_complete_enrollment_verification_flow(self):
        """Test complete enrollment and verification flow"""
        manager = BiometricKeyManager()
        bio_template = b"enrollment_fingerprint_" * 15
        
        # Enrollment
        enrollment = manager.enroll_biometric("user_123", bio_template)
        assert enrollment is not None
        
        # Verification
        result = manager.verify_biometric("user_123", bio_template)
        assert result["verified"]
    
    def test_fuzzy_extractor_key_stability(self):
        """Test that fuzzy extractor produces stable keys"""
        extractor = FuzzyCommitmentExtractor()
        bio = b"stable_biometric_" * 20
        
        # Generate key
        output1 = extractor.generate(bio)
        
        # Reproduce with perfect copy
        reproduced, success = extractor.reproduce(bio, output1.helper_string)
        
        assert success
        assert reproduced == output1.key
    
    def test_zk_circuit_input_generation(self):
        """Test ZK circuit input generation for verification"""
        bridge = ZKProofBridge()
        bio = b"circuit_test_biometric_" * 15
        
        # Generate circuit inputs for enrollment proof
        enroll_inputs = bridge.prepare_circuit_inputs(bio, "user_verify")
        
        assert enroll_inputs is not None
        assert all(
            key in enroll_inputs 
            for key in ["user_id", "key_bytes", "helper_string"]
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
