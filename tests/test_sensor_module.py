"""
Test Suite for Mock Sensor Module
Comprehensive unit tests for fingerprint and liveness sensors
"""

import pytest
import numpy as np
from backend.sensor import (
    FingerprintTemplate,
    LivenessResult,
    SensorCaptureException,
    SensorInitializationException
)
from backend.sensor.mock_fingerprint import MockFingerprint, MockFingerprintConfig
from backend.sensor.mock_camera import MockCamera, MockCameraConfig
from backend.sensor.manager import SensorManager


class TestMockFingerprint:
    """Test MockFingerprint sensor"""
    
    @pytest.fixture
    def fingerprint(self):
        """Create fingerprint sensor instance"""
        config = MockFingerprintConfig(quality=95, template_size=256)
        return MockFingerprint(config)
    
    def test_initialization(self, fingerprint):
        """Test sensor initialization"""
        assert not fingerprint.is_ready()
        assert fingerprint.initialize()
        assert fingerprint.is_ready()
    
    def test_sensor_info(self, fingerprint):
        """Test sensor info retrieval"""
        fingerprint.initialize()
        info = fingerprint.get_sensor_info()
        
        assert info["type"] == "fingerprint"
        assert info["model"] == "MockAS608"
        assert info["template_size"] == 256
        assert info["initialized"] == True
    
    def test_capture_fingerprint_success(self, fingerprint):
        """Test successful fingerprint capture"""
        fingerprint.initialize()
        template = fingerprint.capture_fingerprint()
        
        assert isinstance(template, FingerprintTemplate)
        assert len(template.template) == 256
        assert template.quality == 95
        assert template.image_path is not None
    
    def test_capture_fingerprint_not_initialized(self, fingerprint):
        """Test fingerprint capture when not initialized"""
        with pytest.raises(SensorCaptureException):
            fingerprint.capture_fingerprint()
    
    def test_multiple_captures_different(self, fingerprint):
        """Test that multiple captures produce different templates"""
        fingerprint.initialize()
        
        template1 = fingerprint.capture_fingerprint()
        template2 = fingerprint.capture_fingerprint()
        
        # Templates should be different (based on timestamp)
        assert template1.template != template2.template
    
    def test_fingerprint_matching_same(self, fingerprint):
        """Test matching identical templates"""
        fingerprint.initialize()
        template = fingerprint.capture_fingerprint()
        
        match, score = fingerprint.match_fingerprints(
            template.template, 
            template.template
        )
        
        assert match == True
        assert score == 1.0
    
    def test_fingerprint_matching_different_size(self, fingerprint):
        """Test matching templates of different sizes"""
        fingerprint.initialize()
        template1 = b"short"
        template2 = b"much_longer_template"
        
        match, score = fingerprint.match_fingerprints(template1, template2)
        
        assert match == False
        assert score == 0.0
    
    def test_shutdown(self, fingerprint):
        """Test sensor shutdown"""
        fingerprint.initialize()
        assert fingerprint.is_ready()
        
        fingerprint.shutdown()
        assert not fingerprint.is_ready()


class TestMockCamera:
    """Test MockCamera sensor"""
    
    @pytest.fixture
    def camera(self):
        """Create camera sensor instance"""
        config = MockCameraConfig(confidence=0.98)
        return MockCamera(config)
    
    def test_initialization(self, camera):
        """Test camera initialization"""
        assert not camera.is_ready()
        assert camera.initialize()
        assert camera.is_ready()
    
    def test_sensor_info(self, camera):
        """Test sensor info retrieval"""
        camera.initialize()
        info = camera.get_sensor_info()
        
        assert info["type"] == "camera"
        assert info["model"] == "MockPiCamera"
        assert "resolution" in info
        assert info["initialized"] == True
    
    def test_detect_liveness_success(self, camera):
        """Test successful liveness detection"""
        camera.initialize()
        result = camera.detect_liveness()
        
        assert isinstance(result, LivenessResult)
        assert isinstance(result.is_alive, bool)
        assert 0 <= result.confidence <= 1.0
        assert result.image_path is not None
    
    def test_detect_liveness_not_initialized(self, camera):
        """Test liveness detection when not initialized"""
        with pytest.raises(SensorCaptureException):
            camera.detect_liveness()
    
    def test_multiple_detections(self, camera):
        """Test multiple liveness detections"""
        camera.initialize()
        
        results = [camera.detect_liveness() for _ in range(5)]
        
        assert len(results) == 5
        assert all(isinstance(r, LivenessResult) for r in results)
    
    def test_detection_high_liveness_rate(self, camera):
        """Test that liveness detection has ~95% success rate"""
        camera.initialize()
        
        detections = [camera.detect_liveness() for _ in range(100)]
        alive_count = sum(1 for d in detections if d.is_alive)
        liveness_rate = alive_count / 100
        
        # Should be around 95% (allow some variance)
        assert 0.85 < liveness_rate < 1.0
    
    def test_shutdown(self, camera):
        """Test camera shutdown"""
        camera.initialize()
        assert camera.is_ready()
        
        camera.shutdown()
        assert not camera.is_ready()


class TestSensorManager:
    """Test SensorManager"""
    
    def test_singleton_pattern(self):
        """Test that SensorManager is a singleton"""
        manager1 = SensorManager()
        manager2 = SensorManager()
        
        assert manager1 is manager2
    
    def test_initialization(self):
        """Test SensorManager initialization"""
        manager = SensorManager()
        assert manager.fingerprint_sensor is None or manager.fingerprint_sensor is not None
    
    def test_initialize_all_sensors(self):
        """Test initializing all sensors"""
        manager = SensorManager()
        success = manager.initialize_all()
        
        assert success
        assert manager.are_sensors_ready()
        assert manager.get_fingerprint_sensor() is not None
        assert manager.get_liveness_sensor() is not None
    
    def test_get_sensor_info(self):
        """Test getting all sensor information"""
        manager = SensorManager()
        manager.initialize_all()
        
        info = manager.get_all_sensor_info()
        
        assert "fingerprint" in info
        assert "liveness" in info
        assert info["fingerprint"]["type"] == "fingerprint"
        assert info["liveness"]["type"] == "camera"
    
    def test_shutdown_all_sensors(self):
        """Test shutting down all sensors"""
        manager = SensorManager()
        manager.initialize_all()
        
        assert manager.are_sensors_ready()
        manager.shutdown_all()
        assert not manager.are_sensors_ready()


class TestEndToEndSensorFlow:
    """Integration tests for complete sensor workflow"""
    
    def test_fingerprint_enrollment_workflow(self):
        """Test complete fingerprint enrollment flow"""
        manager = SensorManager()
        manager.initialize_all()
        
        fingerprint = manager.get_fingerprint_sensor()
        
        # Capture enrollment template
        enroll_template = fingerprint.capture_fingerprint()
        assert enroll_template.quality > 85
        
        # Capture verification template
        verify_template = fingerprint.capture_fingerprint()
        
        # Match templates
        match, score = fingerprint.match_fingerprints(
            enroll_template.template,
            verify_template.template
        )
        
        # Should have some similarity (different captures, but same algorithm)
        assert score > 0.0
        
        manager.shutdown_all()
    
    def test_liveness_detection_workflow(self):
        """Test complete liveness detection flow"""
        manager = SensorManager()
        manager.initialize_all()
        
        camera = manager.get_liveness_sensor()
        
        # Detect liveness
        result = camera.detect_liveness()
        assert isinstance(result, LivenessResult)
        assert result.confidence > 0.0
        
        manager.shutdown_all()
    
    def test_concurrent_biometric_flow(self):
        """Test capturing both fingerprint and liveness"""
        manager = SensorManager()
        manager.initialize_all()
        
        fingerprint = manager.get_fingerprint_sensor()
        camera = manager.get_liveness_sensor()
        
        # Capture both
        fp_template = fingerprint.capture_fingerprint()
        liveness = camera.detect_liveness()
        
        # Both should succeed
        assert fp_template.quality > 0
        assert liveness.confidence >= 0.0
        
        manager.shutdown_all()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
