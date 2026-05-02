"""
BioVault Crypto Module - ZK Proof Bridge
Connects fuzzy extractor output to ZK-SNARK circuit
"""

import logging
import json
from typing import Dict, List, Optional
from dataclasses import asdict
from datetime import datetime

from .fuzzy_extractor import FuzzyExtractorOutput, FuzzyCommitmentExtractor

logger = logging.getLogger(__name__)


class ZKProofBridge:
    """
    Bridge between fuzzy extractor and ZK-SNARK circuits
    Converts cryptographic material to circuit inputs
    """
    
    def __init__(self, circuit_name: str = "biometric_auth"):
        """
        Initialize ZK proof bridge
        
        Args:
            circuit_name: Name of Circom circuit to use
        """
        self.circuit_name = circuit_name
        self.fuzzy_extractor = FuzzyCommitmentExtractor(key_size=256)
        logger.info(f"ZK Bridge initialized for circuit: {circuit_name}")
    
    def prepare_circuit_inputs(
        self,
        biometric_template: bytes,
        user_id: str
    ) -> Dict[str, any]:
        """
        Prepare inputs for ZK circuit from biometric template
        
        Circuit will prove: "I know a biometric that produces this key"
        without revealing the biometric itself
        
        Args:
            biometric_template: Raw biometric template (256+ bytes)
            user_id: User identifier
            
        Returns:
            Dictionary of circuit inputs
        """
        try:
            # Generate key and helper string
            fuzzy_output = self.fuzzy_extractor.generate(biometric_template)
            
            # Convert to circuit inputs
            circuit_inputs = {
                "user_id": self._hash_user_id(user_id),
                "key_bytes": self._bytes_to_circuit_format(fuzzy_output.key),
                "helper_string": self._bytes_to_circuit_format(fuzzy_output.helper_string),
                "timestamp": fuzzy_output.timestamp,
                "key_size": fuzzy_output.key_size
            }
            
            logger.info(
                "Circuit inputs prepared for user: %s",
                user_id
            )
            
            return circuit_inputs
        
        except Exception as e:
            logger.error(f"Failed to prepare circuit inputs: {e}")
            raise
    
    def prepare_verification_inputs(
        self,
        noisy_biometric: bytes,
        helper_string: bytes,
        user_id: str
    ) -> Optional[Dict[str, any]]:
        """
        Prepare verification circuit inputs from noisy biometric
        
        Args:
            noisy_biometric: Noisy version of enrollment biometric
            helper_string: Helper string from enrollment
            user_id: User identifier
            
        Returns:
            Circuit inputs, or None if reproduction failed
        """
        try:
            # Attempt key reproduction
            reproduced_key, success = self.fuzzy_extractor.reproduce(
                noisy_biometric,
                helper_string
            )
            
            if not success:
                logger.warning("Key reproduction failed")
                return None
            
            # Prepare verification inputs
            verification_inputs = {
                "user_id": self._hash_user_id(user_id),
                "reproduced_key": self._bytes_to_circuit_format(reproduced_key),
                "helper_string": self._bytes_to_circuit_format(helper_string),
                "timestamp": datetime.utcnow().isoformat()
            }
            
            logger.info(
                "Verification inputs prepared for user: %s",
                user_id
            )
            
            return verification_inputs
        
        except Exception as e:
            logger.error(f"Failed to prepare verification inputs: {e}")
            return None
    
    def _bytes_to_circuit_format(self, data: bytes) -> List[int]:
        """
        Convert bytes to circuit-compatible format
        
        Circom works with field elements, typically in range [0, p-1]
        where p is the field prime (BN254: p = 21888242871839275222246405745257275088548364400416034343698204186575808495617)
        
        Args:
            data: Bytes to convert
            
        Returns:
            List of integers suitable for Circom
        """
        # Convert bytes to integers (each byte -> one field element)
        return [int(b) for b in data]
    
    def _hash_user_id(self, user_id: str) -> int:
        """
        Hash user ID to a field-compatible value
        
        Args:
            user_id: User identifier string
            
        Returns:
            Integer in valid field range
        """
        import hashlib
        
        hash_obj = hashlib.sha256(user_id.encode())
        # Convert first 16 bytes to integer
        hash_int = int.from_bytes(hash_obj.digest()[:16], 'big')
        
        # Map to field (use modulo operation)
        # BN254 field prime
        p = 21888242871839275222246405745257275088548364400416034343698204186575808495617
        return hash_int % p
    
    def export_circuit_inputs_json(self, inputs: Dict) -> str:
        """
        Export circuit inputs as JSON for snarkjs
        
        Args:
            inputs: Circuit inputs dictionary
            
        Returns:
            JSON string ready for snarkjs
        """
        return json.dumps(inputs, indent=2, default=str)
    
    def verify_circuit_proof(
        self,
        circuit_name: str,
        circuit_output: any,
        expected_user_id: str
    ) -> bool:
        """
        Verify circuit proof output
        
        Args:
            circuit_name: Circuit name used
            circuit_output: Output from ZK circuit
            expected_user_id: Expected user ID
            
        Returns:
            bool: Whether proof is valid
        """
        # TODO: Implement proof verification logic
        # This will be called after snarkjs generates proof
        logger.debug(
            "Verifying circuit proof: %s for user %s",
            circuit_name, expected_user_id
        )
        return True


class BiometricKeyManager:
    """
    High-level manager for biometric key generation and storage
    """
    
    def __init__(self):
        """Initialize key manager"""
        self.zk_bridge = ZKProofBridge()
        self.stored_keys: Dict[str, Dict] = {}  # In-memory for demo
        logger.info("BiometricKeyManager initialized")
    
    def enroll_biometric(
        self,
        user_id: str,
        biometric_template: bytes
    ) -> Optional[Dict]:
        """
        Enroll user's biometric and generate cryptographic key
        
        Args:
            user_id: User identifier
            biometric_template: Biometric template bytes
            
        Returns:
            Enrollment record with key and helper string
        """
        try:
            # Generate key from biometric
            fuzzy_output = self.zk_bridge.fuzzy_extractor.generate(
                biometric_template
            )
            
            # Prepare circuit inputs for enrollment proof
            circuit_inputs = self.zk_bridge.prepare_circuit_inputs(
                biometric_template,
                user_id
            )
            
            # Store enrollment record
            enrollment = {
                "user_id": user_id,
                "enrolled_at": fuzzy_output.timestamp,
                "key_hex": fuzzy_output.key.hex(),
                "helper_string_hex": fuzzy_output.helper_string.hex(),
                "circuit_inputs": circuit_inputs
            }
            
            self.stored_keys[user_id] = enrollment
            
            logger.info(f"User enrolled: {user_id}")
            
            return enrollment
        
        except Exception as e:
            logger.error(f"Enrollment failed for user {user_id}: {e}")
            return None
    
    def verify_biometric(
        self,
        user_id: str,
        noisy_biometric: bytes
    ) -> Optional[Dict]:
        """
        Verify user's biometric against enrollment
        
        Args:
            user_id: User identifier
            noisy_biometric: Noisy biometric template
            
        Returns:
            Verification result with key reproduction status
        """
        try:
            if user_id not in self.stored_keys:
                logger.warning(f"User not enrolled: {user_id}")
                return {"verified": False, "reason": "user_not_found"}
            
            enrollment = self.stored_keys[user_id]
            helper_string = bytes.fromhex(enrollment["helper_string_hex"])
            
            # Attempt to reproduce key
            reproduced_key, success = self.zk_bridge.fuzzy_extractor.reproduce(
                noisy_biometric,
                helper_string
            )
            
            if not success:
                logger.warning(f"Verification failed for user: {user_id}")
                return {"verified": False, "reason": "key_reproduction_failed"}
            
            # Compare keys
            original_key = bytes.fromhex(enrollment["key_hex"])
            key_match = reproduced_key == original_key
            
            result = {
                "verified": key_match,
                "user_id": user_id,
                "reproduced_key_hex": reproduced_key.hex(),
                "key_match": key_match,
                "verified_at": datetime.utcnow().isoformat()
            }
            
            logger.info(f"Verification result for {user_id}: {key_match}")
            
            return result
        
        except Exception as e:
            logger.error(f"Verification error for user {user_id}: {e}")
            return {"verified": False, "reason": str(e)}
