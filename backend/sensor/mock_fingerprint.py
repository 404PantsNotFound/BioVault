"""
Mock Fingerprint Sensor Implementation
Simulates AS608 fingerprint sensor for development/testing
"""

import logging
import hashlib
import os
from typing import Tuple
from dataclasses import dataclass
from datetime import datetime

from . import FingerprintSensor, FingerprintTemplate, SensorCaptureException

logger = logging.getLogger(__name__)


@dataclass
class MockFingerprintConfig:
    """Configuration for mock fingerprint sensor"""
    quality: int = 95
    template_size: int = 256  # AS608 template size
    seed: str = "mock-fingerprint"
    repeat: bool = False  # True: every capture is the same finger


class MockFingerprint(FingerprintSensor):
    """
    Mock AS608 Fingerprint Sensor
    Generates consistent mock fingerprint data for testing
    """
    
    def __init__(self, config: MockFingerprintConfig = None):
        """Initialize mock fingerprint sensor"""
        self.config = config or MockFingerprintConfig()
        self._initialized = False
        self._capture_count = 0
        logger.info("MockFingerprint initialized with quality=%d", self.config.quality)
    
    def initialize(self) -> bool:
        """Initialize sensor (mock: always succeeds)"""
        try:
            self._initialized = True
            logger.info("Mock fingerprint sensor initialized")
            return True
        except Exception as e:
            logger.error("Failed to initialize mock fingerprint: %s", e)
            return False
    
    def is_ready(self) -> bool:
        """Check if sensor is ready"""
        return self._initialized
    
    def shutdown(self) -> None:
        """Shutdown sensor"""
        self._initialized = False
        logger.info("Mock fingerprint sensor shutdown")
    
    def get_sensor_info(self) -> dict:
        """Get sensor metadata"""
        return {
            "type": "fingerprint",
            "model": "MockAS608",
            "interface": "mock",
            "template_size": self.config.template_size,
            "max_quality": 100,
            "initialized": self._initialized,
            "captures": self._capture_count,
        }
    
    def capture_fingerprint(self) -> FingerprintTemplate:
        """
        Capture fingerprint (mock: generates deterministic template)
        
        Returns:
            FingerprintTemplate with mock data
        """
        if not self.is_ready():
            raise SensorCaptureException("Fingerprint sensor not initialized")
        
        try:
            self._capture_count += 1
            
            # Generate deterministic mock template based on timestamp
            timestamp = datetime.now().isoformat()
            seed_data = f"{self.config.seed}-{timestamp}-{self._capture_count}".encode()
            if self.config.repeat:
                seed_data = self.config.seed.encode()
            
            # Create template hash
            hash_obj = hashlib.sha256(seed_data)
            template_bytes = hash_obj.digest()  # 32 bytes
            
            # Expand to template_size if needed
            if len(template_bytes) < self.config.template_size:
                template_bytes = (template_bytes * 
                                 (self.config.template_size // len(template_bytes) + 1))
                template_bytes = template_bytes[:self.config.template_size]
            
            # Save mock image
            image_path = self._save_mock_image(self._capture_count)
            
            logger.info(
                "Mock fingerprint captured: quality=%d, size=%d, path=%s",
                self.config.quality,
                len(template_bytes),
                image_path
            )
            
            return FingerprintTemplate(
                template=template_bytes,
                quality=self.config.quality,
                template_size=self.config.template_size,
                image_path=image_path
            )
        
        except Exception as e:
            logger.error("Mock fingerprint capture failed: %s", e)
            raise SensorCaptureException(f"Failed to capture fingerprint: {e}")
    
    def match_fingerprints(
        self, 
        template1: bytes, 
        template2: bytes
    ) -> Tuple[bool, float]:
        """
        Compare two fingerprint templates (mock: simple similarity)
        
        Args:
            template1: First template bytes
            template2: Second template bytes
            
        Returns:
            (match: bool, score: float 0-1)
        """
        if len(template1) != len(template2):
            logger.warning("Template size mismatch: %d vs %d", 
                         len(template1), len(template2))
            return False, 0.0
        
        # Simple bit-level similarity
        matching_bits = sum(
            8 - bin(a ^ b).count('1')
            for a, b in zip(template1, template2)
        )
        total_bits = len(template1) * 8
        similarity = matching_bits / total_bits
        
        # Mock threshold: 85% similarity
        match_threshold = 0.85
        is_match = similarity >= match_threshold
        
        logger.debug("Fingerprint match: similarity=%.2f, match=%s", 
                    similarity, is_match)
        
        return is_match, similarity
    
    @staticmethod
    def _save_mock_image(capture_num: int) -> str:
        """Save mock fingerprint image (placeholder)"""
        images_dir = os.path.join(
            os.path.dirname(__file__), 
            "mock_images"
        )
        os.makedirs(images_dir, exist_ok=True)
        
        image_path = os.path.join(images_dir, f"fingerprint_{capture_num}.png")
        # In real implementation, would save actual captured image
        logger.debug("Mock image saved to: %s", image_path)
        return image_path
