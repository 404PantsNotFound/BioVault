"""
Mock Camera/Liveness Sensor Implementation
Simulates Raspberry Pi Camera with liveness detection
"""

import logging
import hashlib
import os
import numpy as np
from typing import Optional
from dataclasses import dataclass
from datetime import datetime

from . import LivenessSensor, LivenessResult, SensorCaptureException

logger = logging.getLogger(__name__)


@dataclass
class MockCameraConfig:
    """Configuration for mock camera sensor"""
    width: int = 640
    height: int = 480
    liveness_threshold: float = 0.85
    confidence: float = 0.98  # Mock confidence score


class MockCamera(LivenessSensor):
    """
    Mock Pi Camera with Liveness Detection
    Generates synthetic camera frames for testing
    """
    
    def __init__(self, config: MockCameraConfig = None):
        """Initialize mock camera"""
        self.config = config or MockCameraConfig()
        self._initialized = False
        self._capture_count = 0
        logger.info(
            "MockCamera initialized: %dx%d, confidence=%.2f",
            self.config.width, self.config.height, self.config.confidence
        )
    
    def initialize(self) -> bool:
        """Initialize camera (mock: always succeeds)"""
        try:
            self._initialized = True
            logger.info("Mock camera initialized")
            return True
        except Exception as e:
            logger.error("Failed to initialize mock camera: %s", e)
            return False
    
    def is_ready(self) -> bool:
        """Check if camera is ready"""
        return self._initialized
    
    def shutdown(self) -> None:
        """Shutdown camera"""
        self._initialized = False
        logger.info("Mock camera shutdown")
    
    def get_sensor_info(self) -> dict:
        """Get sensor metadata"""
        return {
            "type": "camera",
            "model": "MockPiCamera",
            "interface": "mock",
            "resolution": f"{self.config.width}x{self.config.height}",
            "fps": 30,
            "initialized": self._initialized,
            "captures": self._capture_count,
        }
    
    def detect_liveness(self) -> LivenessResult:
        """
        Detect liveness from camera frame (mock: generates synthetic result)
        
        Returns:
            LivenessResult with is_alive flag and confidence
        """
        if not self.is_ready():
            raise SensorCaptureException("Camera sensor not initialized")
        
        try:
            self._capture_count += 1
            
            # Generate mock frame
            frame = self._generate_mock_frame()
            
            # Perform mock liveness detection
            is_alive, raw_confidence = self._perform_liveness_detection(frame)
            
            # Save mock image
            image_path = self._save_mock_frame(self._capture_count, frame)
            
            # Calculate final confidence
            # In reality, this comes from the CNN model
            final_confidence = (
                self.config.confidence 
                if is_alive 
                else 1.0 - self.config.confidence
            )
            
            logger.info(
                "Liveness detection: is_alive=%s, confidence=%.2f, path=%s",
                is_alive, final_confidence, image_path
            )
            
            return LivenessResult(
                is_alive=is_alive,
                confidence=final_confidence,
                image_path=image_path
            )
        
        except Exception as e:
            logger.error("Liveness detection failed: %s", e)
            raise SensorCaptureException(f"Failed to detect liveness: {e}")
    
    def _generate_mock_frame(self) -> np.ndarray:
        """Generate synthetic mock camera frame"""
        # Create synthetic frame with noise pattern
        frame = np.random.randint(
            0, 256, 
            (self.config.height, self.config.width, 3),
            dtype=np.uint8
        )
        
        # Add some structure (rough face-like pattern)
        y, x = np.ogrid[
            :self.config.height, 
            :self.config.width
        ]
        center_y, center_x = (
            self.config.height // 2, 
            self.config.width // 2
        )
        mask = ((x - center_x)**2 + (y - center_y)**2) <= (100**2)
        frame[mask] = np.clip(frame[mask] + 50, 0, 255)
        
        return frame
    
    def _perform_liveness_detection(
        self, 
        frame: np.ndarray
    ) -> tuple[bool, float]:
        """
        Mock liveness detection algorithm
        
        Returns:
            (is_alive: bool, confidence: float)
        """
        # Simple mock: calculate frame statistics for consistency
        frame_hash = hashlib.md5(frame.tobytes()).hexdigest()
        hash_value = int(frame_hash[:8], 16)
        
        # Use hash for deterministic but varied results
        # ~95% liveness detection success rate in mock
        liveness_probability = (hash_value % 100) / 100
        is_alive = liveness_probability > 0.05  # 95% liveness rate
        
        logger.debug(
            "Liveness detection algorithm: hash=%s, prob=%.2f, alive=%s",
            frame_hash[:8], liveness_probability, is_alive
        )
        
        return is_alive, liveness_probability
    
    @staticmethod
    def _save_mock_frame(
        capture_num: int, 
        frame: np.ndarray
    ) -> str:
        """Save mock camera frame"""
        images_dir = os.path.join(
            os.path.dirname(__file__), 
            "mock_images"
        )
        os.makedirs(images_dir, exist_ok=True)
        
        image_path = os.path.join(images_dir, f"frame_{capture_num}.npy")
        np.save(image_path, frame)
        
        logger.debug("Mock frame saved to: %s", image_path)
        return image_path
