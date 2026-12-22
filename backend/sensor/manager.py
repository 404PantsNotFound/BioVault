"""
Sensor Factory and Manager
Handles initialization and switching between real/mock sensors
"""

import logging
from typing import Optional
from config import Config

from . import (
    FingerprintSensor, 
    LivenessSensor,
    SensorException,
    SensorInitializationException
)
from .mock_fingerprint import MockFingerprint, MockFingerprintConfig
from .mock_camera import MockCamera, MockCameraConfig

logger = logging.getLogger(__name__)


class SensorManager:
    """
    Centralized sensor management
    Handles initialization, lifecycle, and hardware/mock switching
    """
    
    _instance: Optional['SensorManager'] = None
    
    def __new__(cls):
        """Singleton pattern"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Initialize sensor manager"""
        if self._initialized:
            return
        
        self.config = Config()
        self.fingerprint_sensor: Optional[FingerprintSensor] = None
        self.liveness_sensor: Optional[LivenessSensor] = None
        self._sensors_ready = False
        self._initialized = True
        
        logger.info(
            "SensorManager initialized - USE_REAL_SENSOR=%s",
            self.config.USE_REAL_SENSOR
        )
    
    def initialize_all(self) -> bool:
        """
        Initialize all sensors
        
        Returns:
            bool: True if all sensors initialized successfully
        """
        try:
            # Initialize fingerprint sensor
            fingerprint_ok = self._initialize_fingerprint_sensor()
            
            # Initialize liveness sensor
            liveness_ok = self._initialize_liveness_sensor()
            
            self._sensors_ready = fingerprint_ok and liveness_ok
            
            if self._sensors_ready:
                logger.info("All sensors initialized successfully")
            else:
                logger.error("Failed to initialize all sensors")
            
            return self._sensors_ready
        
        except Exception as e:
            logger.error("Sensor initialization failed: %s", e)
            return False
    
    def _initialize_fingerprint_sensor(self) -> bool:
        """Initialize fingerprint sensor"""
        try:
            if self.config.USE_REAL_SENSOR:
                # TODO: Implement real AS608 sensor
                logger.warning("Real fingerprint sensor not yet implemented")
                self.fingerprint_sensor = self._create_mock_fingerprint()
            else:
                self.fingerprint_sensor = self._create_mock_fingerprint()
            
            success = self.fingerprint_sensor.initialize()
            
            if success:
                info = self.fingerprint_sensor.get_sensor_info()
                logger.info("Fingerprint sensor ready: %s", info)
            
            return success
        
        except Exception as e:
            logger.error("Failed to initialize fingerprint sensor: %s", e)
            raise SensorInitializationException(
                f"Fingerprint sensor init failed: {e}"
            )
    
    def _initialize_liveness_sensor(self) -> bool:
        """Initialize liveness detection sensor"""
        try:
            if self.config.USE_REAL_SENSOR:
                # TODO: Implement real Pi Camera with TFLite model
                logger.warning("Real liveness sensor not yet implemented")
                self.liveness_sensor = self._create_mock_camera()
            else:
                self.liveness_sensor = self._create_mock_camera()
            
            success = self.liveness_sensor.initialize()
            
            if success:
                info = self.liveness_sensor.get_sensor_info()
                logger.info("Liveness sensor ready: %s", info)
            
            return success
        
        except Exception as e:
            logger.error("Failed to initialize liveness sensor: %s", e)
            raise SensorInitializationException(
                f"Liveness sensor init failed: {e}"
            )
    
    def _create_mock_fingerprint(self) -> FingerprintSensor:
        """Create mock fingerprint sensor"""
        config = MockFingerprintConfig(
            quality=self.config.MOCK_FINGERPRINT_QUALITY,
            repeat=self.config.MOCK_FINGERPRINT_REPEAT
        )
        return MockFingerprint(config)
    
    def _create_mock_camera(self) -> LivenessSensor:
        """Create mock camera sensor"""
        config = MockCameraConfig(
            confidence=self.config.MOCK_LIVENESS_SCORE
        )
        return MockCamera(config)
    
    def get_fingerprint_sensor(self) -> FingerprintSensor:
        """Get fingerprint sensor instance"""
        if not self.fingerprint_sensor:
            raise SensorException("Fingerprint sensor not initialized")
        return self.fingerprint_sensor
    
    def get_liveness_sensor(self) -> LivenessSensor:
        """Get liveness detection sensor instance"""
        if not self.liveness_sensor:
            raise SensorException("Liveness sensor not initialized")
        return self.liveness_sensor
    
    def are_sensors_ready(self) -> bool:
        """Check if all sensors are ready"""
        return self._sensors_ready
    
    def shutdown_all(self) -> None:
        """Shutdown all sensors gracefully"""
        try:
            if self.fingerprint_sensor:
                self.fingerprint_sensor.shutdown()
                logger.info("Fingerprint sensor shutdown")
            
            if self.liveness_sensor:
                self.liveness_sensor.shutdown()
                logger.info("Liveness sensor shutdown")
            
            self._sensors_ready = False
            logger.info("All sensors shutdown")
        
        except Exception as e:
            logger.error("Error during sensor shutdown: %s", e)
    
    def get_all_sensor_info(self) -> dict:
        """Get information about all sensors"""
        info = {}
        
        if self.fingerprint_sensor:
            info["fingerprint"] = self.fingerprint_sensor.get_sensor_info()
        
        if self.liveness_sensor:
            info["liveness"] = self.liveness_sensor.get_sensor_info()
        
        return info
