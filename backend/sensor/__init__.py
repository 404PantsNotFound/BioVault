"""
BioVault Backend - Sensor Module
Abstract interfaces for biometric sensor hardware
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class SensorType(Enum):
    """Supported sensor types"""
    FINGERPRINT = "fingerprint"
    LIVENESS = "liveness"


@dataclass
class FingerprintTemplate:
    """Fingerprint sensor output"""
    template: bytes
    quality: int  # 0-100
    template_size: int
    image_path: Optional[str] = None
    

@dataclass
class LivenessResult:
    """Liveness detection output"""
    is_alive: bool
    confidence: float  # 0-1
    image_path: Optional[str] = None


class BiometricSensor(ABC):
    """Base class for biometric sensors"""
    
    @abstractmethod
    def initialize(self) -> bool:
        """Initialize sensor hardware"""
        pass
    
    @abstractmethod
    def is_ready(self) -> bool:
        """Check if sensor is ready"""
        pass
    
    @abstractmethod
    def shutdown(self) -> None:
        """Shutdown sensor gracefully"""
        pass
    
    @abstractmethod
    def get_sensor_info(self) -> dict:
        """Get sensor metadata"""
        pass


class FingerprintSensor(BiometricSensor):
    """Interface for fingerprint sensor"""
    
    @abstractmethod
    def capture_fingerprint(self) -> FingerprintTemplate:
        """
        Capture fingerprint image and extract template
        
        Returns:
            FingerprintTemplate with extracted biometric data
            
        Raises:
            SensorException: If capture fails
        """
        pass
    
    @abstractmethod
    def match_fingerprints(
        self, 
        template1: bytes, 
        template2: bytes
    ) -> Tuple[bool, float]:
        """
        Compare two fingerprint templates
        
        Returns:
            (match: bool, score: float)
        """
        pass


class LivenessSensor(BiometricSensor):
    """Interface for liveness detection"""
    
    @abstractmethod
    def detect_liveness(self) -> LivenessResult:
        """
        Capture image and detect if subject is alive
        
        Returns:
            LivenessResult with is_alive flag and confidence
            
        Raises:
            SensorException: If detection fails
        """
        pass


class SensorException(Exception):
    """Base exception for sensor errors"""
    pass


class SensorInitializationException(SensorException):
    """Raised when sensor initialization fails"""
    pass


class SensorCaptureException(SensorException):
    """Raised when sensor capture fails"""
    pass
