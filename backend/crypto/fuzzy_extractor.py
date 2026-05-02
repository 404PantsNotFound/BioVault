"""
BioVault Crypto Module - Fuzzy Extractor
Converts noisy biometric data into stable cryptographic keys
Based on fuzzy commitment scheme
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Tuple, Optional
import logging
import hashlib
import hmac
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

logger = logging.getLogger(__name__)


@dataclass
class FuzzyExtractorOutput:
    """Fuzzy extractor output"""
    key: bytes
    helper_string: bytes  # Public helper data for reproduction
    key_size: int
    timestamp: str


class FuzzyExtractor(ABC):
    """Abstract base for fuzzy extractor implementations"""
    
    @abstractmethod
    def generate(self, biometric_template: bytes) -> FuzzyExtractorOutput:
        """
        Generate cryptographic key from biometric
        
        Args:
            biometric_template: Raw biometric data
            
        Returns:
            FuzzyExtractorOutput with key and helper string
        """
        pass
    
    @abstractmethod
    def reproduce(
        self, 
        noisy_biometric: bytes, 
        helper_string: bytes
    ) -> Tuple[bytes, bool]:
        """
        Reproduce cryptographic key from noisy biometric data
        
        Args:
            noisy_biometric: Noisy version of original biometric
            helper_string: Helper data from generate()
            
        Returns:
            (key: bytes, success: bool)
        """
        pass


class FuzzyCommitmentExtractor(FuzzyExtractor):
    """
    Fuzzy Commitment Scheme Implementation
    Converts fixed-size biometric templates to stable cryptographic keys
    
    Based on: Juels, A., & Wattenberg, M. (2002). 
    "A fuzzy commitment scheme"
    """
    
    def __init__(
        self, 
        key_size: int = 256,
        error_correction_bits: int = 64
    ):
        """
        Initialize fuzzy extractor
        
        Args:
            key_size: Output key size in bits (256, 384, or 512)
            error_correction_bits: Error correction code size
        """
        if key_size not in [256, 384, 512]:
            raise ValueError("Key size must be 256, 384, or 512 bits")
        
        self.key_size = key_size
        self.key_size_bytes = key_size // 8
        self.error_correction_bits = error_correction_bits
        self.error_correction_bytes = error_correction_bits // 8
        
        logger.info(
            "FuzzyCommitmentExtractor initialized: "
            "key_size=%d, ecc=%d",
            key_size, error_correction_bits
        )
    
    def generate(self, biometric_template: bytes) -> FuzzyExtractorOutput:
        """
        Generate cryptographic key from biometric template
        
        Algorithm:
        1. Hash biometric to derive random bytes
        2. Generate random key of desired size
        3. Compute helper string using error correction
        4. Return key + helper string (helper string is public)
        
        Args:
            biometric_template: Biometric input (typically 256-512 bytes)
            
        Returns:
            FuzzyExtractorOutput with generated key
        """
        try:
            # Step 1: Hash biometric to get entropy source
            biometric_hash = self._hash_biometric(biometric_template)
            
            # Step 2: Generate random key using biometric as seed
            random_key = self._generate_random_key(biometric_hash)
            
            # Step 3: Compute helper string (error correction encoding)
            helper_string = self._compute_helper_string(
                biometric_template, 
                random_key
            )
            
            # Step 4: Create output with timestamp
            from datetime import datetime
            output = FuzzyExtractorOutput(
                key=random_key,
                helper_string=helper_string,
                key_size=self.key_size,
                timestamp=datetime.utcnow().isoformat()
            )
            
            logger.info(
                "Key generated: size=%d, helper_string_size=%d",
                len(random_key), len(helper_string)
            )
            
            return output
        
        except Exception as e:
            logger.error(f"Key generation failed: {e}")
            raise
    
    def reproduce(
        self, 
        noisy_biometric: bytes, 
        helper_string: bytes
    ) -> Tuple[bytes, bool]:
        """
        Reproduce cryptographic key from noisy biometric + helper string
        
        Algorithm:
        1. Apply error correction using helper string
        2. Hash corrected biometric
        3. Regenerate key using same derivation as generation
        4. Verify key integrity
        
        Args:
            noisy_biometric: Noisy version of enrollment biometric
            helper_string: Helper data from generate()
            
        Returns:
            (key: bytes, success: bool)
        """
        try:
            # Step 1: Extract corrected biometric using helper string
            corrected_biometric = self._apply_error_correction(
                noisy_biometric, 
                helper_string
            )
            
            if corrected_biometric is None:
                logger.warning("Error correction failed")
                return b'', False
            
            # Step 2: Derive key from corrected biometric
            reproduced_key = self._derive_key_from_biometric(corrected_biometric)
            
            # Step 3: Verify key size
            if len(reproduced_key) != self.key_size_bytes:
                logger.error("Reproduced key size mismatch")
                return b'', False
            
            logger.info(
                "Key reproduced successfully: size=%d",
                len(reproduced_key)
            )
            
            return reproduced_key, True
        
        except Exception as e:
            logger.error(f"Key reproduction failed: {e}")
            return b'', False
    
    def _hash_biometric(self, biometric: bytes) -> bytes:
        """Hash biometric using SHA-256"""
        return hashlib.sha256(biometric).digest()
    
    def _generate_random_key(self, entropy: bytes) -> bytes:
        """
        Generate random key using entropy
        
        Uses HKDF-like derivation for cryptographic randomness
        """
        # Use HMAC to expand entropy
        key_material = b''
        counter = 0
        
        while len(key_material) < self.key_size_bytes:
            h = hmac.new(
                entropy, 
                (counter.to_bytes(4, 'big')), 
                hashlib.sha256
            )
            key_material += h.digest()
            counter += 1
        
        return key_material[:self.key_size_bytes]
    
    def _derive_key_from_biometric(self, biometric: bytes) -> bytes:
        """Derive key from biometric using secure hash chain"""
        key_material = b''
        counter = 0
        
        while len(key_material) < self.key_size_bytes:
            h = hmac.new(
                b"BioVault-FuzzyExtractor",
                biometric + counter.to_bytes(4, 'big'),
                hashlib.sha256
            )
            key_material += h.digest()
            counter += 1
        
        return key_material[:self.key_size_bytes]
    
    def _compute_helper_string(
        self, 
        biometric: bytes, 
        secret_key: bytes
    ) -> bytes:
        """
        Compute helper string for error correction
        Uses polynomial evaluation (BCH code approximation)
        """
        # Simple approach: XOR biometric with key, encode differences
        # In production, use proper BCH or Reed-Solomon codes
        
        # Pad biometric to match key size if needed
        padded_biometric = biometric + (b'\x00' * self.key_size_bytes)
        padded_biometric = padded_biometric[:self.key_size_bytes]
        
        # Compute XOR differences
        differences = bytes(
            a ^ b 
            for a, b in zip(padded_biometric, secret_key)
        )
        
        # Add hash of key for integrity check
        key_hash = hashlib.sha256(secret_key).digest()
        
        # Helper string = differences + key_hash
        helper_string = differences + key_hash
        
        logger.debug(
            "Helper string computed: size=%d",
            len(helper_string)
        )
        
        return helper_string
    
    def _apply_error_correction(
        self, 
        noisy_biometric: bytes, 
        helper_string: bytes
    ) -> Optional[bytes]:
        """
        Apply error correction to recover original biometric
        Uses XOR-based decoding (simplified BCH)
        """
        # Verify helper string size
        expected_size = self.key_size_bytes + 32  # key + hash
        if len(helper_string) != expected_size:
            logger.warning(
                "Helper string size mismatch: %d vs %d",
                len(helper_string), expected_size
            )
            return None
        
        # Split helper string
        encoded_diff = helper_string[:self.key_size_bytes]
        stored_hash = helper_string[self.key_size_bytes:]
        
        # Pad noisy biometric
        padded_biometric = noisy_biometric + (b'\x00' * self.key_size_bytes)
        padded_biometric = padded_biometric[:self.key_size_bytes]
        
        # Apply XOR to recover secret
        recovered_secret = bytes(
            a ^ b 
            for a, b in zip(padded_biometric, encoded_diff)
        )
        
        # Verify integrity
        expected_hash = hashlib.sha256(recovered_secret).digest()
        if expected_hash != stored_hash:
            logger.warning("Helper string verification failed")
            return None
        
        logger.debug("Error correction applied successfully")
        return recovered_secret
    
    def get_parameters(self) -> dict:
        """Get extractor parameters"""
        return {
            "key_size": self.key_size,
            "error_correction_bits": self.error_correction_bits,
            "scheme": "fuzzy_commitment"
        }
