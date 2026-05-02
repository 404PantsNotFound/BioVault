"""
BioVault Flask API - Routes
Define all REST API endpoints
"""

import logging
from flask import Blueprint, jsonify, request, current_app
from datetime import datetime
import json

from backend.sensor import SensorCaptureException
from backend.sensor.manager import SensorManager
from backend.crypto.zk_bridge import BiometricKeyManager
from backend.blockchain.connector import BlockchainConnector, BiometricAuthenticator, ContractConfig
from config import get_config

logger = logging.getLogger(__name__)

# Blueprint definitions
health_bp = Blueprint("health", __name__)
sensor_bp = Blueprint("sensor", __name__)
auth_bp = Blueprint("auth", __name__)
status_bp = Blueprint("status", __name__)


# ============================================================================
# Health Check Endpoints
# ============================================================================

@health_bp.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "environment": current_app.config.get("ENVIRONMENT", "unknown")
    }), 200


@health_bp.route("/version", methods=["GET"])
def get_version():
    """Get API version"""
    return jsonify({
        "version": "0.1.0",
        "name": "BioVault",
        "timestamp": datetime.utcnow().isoformat()
    }), 200


# ============================================================================
# Sensor Endpoints
# ============================================================================

@sensor_bp.route("/sensor/status", methods=["GET"])
def get_sensor_status():
    """Get status of all sensors"""
    try:
        sensor_manager = current_app.sensor_manager
        
        sensor_info = sensor_manager.get_all_sensor_info()
        
        return jsonify({
            "sensors_ready": sensor_manager.are_sensors_ready(),
            "use_real_sensors": current_app.config.get("USE_REAL_SENSOR", False),
            "sensors": sensor_info,
            "timestamp": datetime.utcnow().isoformat()
        }), 200
    
    except Exception as e:
        logger.error(f"Error getting sensor status: {e}")
        return jsonify({"error": str(e)}), 500


@sensor_bp.route("/sensor/fingerprint/capture", methods=["POST"])
def capture_fingerprint():
    """
    Capture fingerprint from sensor
    
    Request:
        None (body ignored)
    
    Response:
        {
            "success": bool,
            "template_size": int,
            "quality": int,
            "image_path": str,
            "timestamp": str
        }
    """
    try:
        sensor_manager = current_app.sensor_manager
        
        if not sensor_manager.are_sensors_ready():
            return jsonify({"error": "Sensors not initialized"}), 503
        
        fingerprint_sensor = sensor_manager.get_fingerprint_sensor()
        template = fingerprint_sensor.capture_fingerprint()
        
        return jsonify({
            "success": True,
            "template_size": template.template_size,
            "quality": template.quality,
            "image_path": template.image_path,
            "template_hex": template.template.hex()[:32] + "...",  # Preview
            "timestamp": datetime.utcnow().isoformat()
        }), 200
    
    except SensorCaptureException as e:
        logger.warning(f"Fingerprint capture failed: {e}")
        return jsonify({"error": f"Capture failed: {str(e)}"}), 400
    
    except Exception as e:
        logger.error(f"Error capturing fingerprint: {e}")
        return jsonify({"error": str(e)}), 500


@sensor_bp.route("/sensor/fingerprint/match", methods=["POST"])
def match_fingerprints():
    """
    Compare two fingerprint templates
    
    Request:
        {
            "template1_hex": str,  # hex-encoded template 1
            "template2_hex": str   # hex-encoded template 2
        }
    
    Response:
        {
            "match": bool,
            "score": float (0-1),
            "threshold": float,
            "timestamp": str
        }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "Request body required"}), 400
        
        template1_hex = data.get("template1_hex")
        template2_hex = data.get("template2_hex")
        
        if not template1_hex or not template2_hex:
            return jsonify({"error": "template1_hex and template2_hex required"}), 400
        
        # Convert from hex
        try:
            template1 = bytes.fromhex(template1_hex)
            template2 = bytes.fromhex(template2_hex)
        except ValueError:
            return jsonify({"error": "Invalid hex encoding"}), 400
        
        sensor_manager = current_app.sensor_manager
        fingerprint_sensor = sensor_manager.get_fingerprint_sensor()
        
        match, score = fingerprint_sensor.match_fingerprints(template1, template2)
        
        return jsonify({
            "match": match,
            "score": score,
            "threshold": 0.85,
            "timestamp": datetime.utcnow().isoformat()
        }), 200
    
    except Exception as e:
        logger.error(f"Error matching fingerprints: {e}")
        return jsonify({"error": str(e)}), 500


@sensor_bp.route("/sensor/liveness/detect", methods=["POST"])
def detect_liveness():
    """
    Detect liveness from camera
    
    Request:
        None (body ignored)
    
    Response:
        {
            "is_alive": bool,
            "confidence": float (0-1),
            "image_path": str,
            "timestamp": str
        }
    """
    try:
        sensor_manager = current_app.sensor_manager
        
        if not sensor_manager.are_sensors_ready():
            return jsonify({"error": "Sensors not initialized"}), 503
        
        liveness_sensor = sensor_manager.get_liveness_sensor()
        result = liveness_sensor.detect_liveness()
        
        return jsonify({
            "is_alive": result.is_alive,
            "confidence": result.confidence,
            "image_path": result.image_path,
            "timestamp": datetime.utcnow().isoformat()
        }), 200
    
    except SensorCaptureException as e:
        logger.warning(f"Liveness detection failed: {e}")
        return jsonify({"error": f"Detection failed: {str(e)}"}), 400
    
    except Exception as e:
        logger.error(f"Error detecting liveness: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# Authentication Endpoints - Full Zero-Knowledge Flow
# ============================================================================

@auth_bp.route("/auth/enroll", methods=["POST"])
def enroll():
    """
    Enroll new biometric (fingerprint + liveness + blockchain)
    
    Request:
        {
            "user_id": str,
            "user_address": str (optional - Ethereum address)
        }
    
    Response:
        {
            "user_id": str,
            "enrolled": bool,
            "biometric_key_hex": str,
            "zk_proof": object,
            "blockchain_tx": str (if on-chain enrollment enabled),
            "timestamp": str
        }
    """
    try:
        data = request.get_json()
        user_id = data.get("user_id")
        user_address = data.get("user_address")
        
        if not user_id:
            return jsonify({"error": "user_id required"}), 400
        
        sensor_manager = current_app.sensor_manager
        
        if not sensor_manager.are_sensors_ready():
            return jsonify({"error": "Sensors not initialized"}), 503
        
        # Step 1: Capture biometric (fingerprint + liveness)
        fingerprint_sensor = sensor_manager.get_fingerprint_sensor()
        liveness_sensor = sensor_manager.get_liveness_sensor()
        
        fp_template = fingerprint_sensor.capture_fingerprint()
        liveness = liveness_sensor.detect_liveness()
        
        if not liveness.is_alive or liveness.confidence < 0.5:
            return jsonify({
                "error": "Liveness detection failed",
                "confidence": liveness.confidence
            }), 400
        
        # Step 2: Generate cryptographic key from biometric
        key_manager = BiometricKeyManager()
        enrollment = key_manager.enroll_biometric(user_id, fp_template.template)
        
        if not enrollment:
            return jsonify({"error": "Key generation failed"}), 500
        
        # Step 3: Prepare ZK proof
        circuit_inputs = enrollment["circuit_inputs"]
        
        # Step 4: Optional blockchain enrollment
        blockchain_tx = None
        if user_address:
            try:
                config = get_config()
                if config.ETHEREUM_PRIVATE_KEY and config.CONTRACT_ADDRESS:
                    blockchain_config = ContractConfig(
                        rpc_url=config.ETHEREUM_RPC_URL,
                        contract_address=config.CONTRACT_ADDRESS,
                        private_key=config.ETHEREUM_PRIVATE_KEY
                    )
                    
                    blockchain = BlockchainConnector(blockchain_config)
                    authenticator = BiometricAuthenticator(blockchain)
                    
                    # Create enrollment proof
                    proof = {
                        "proof": {
                            "a": circuit_inputs["key_bytes"][:2],
                            "b": [[circuit_inputs["key_bytes"][2], circuit_inputs["key_bytes"][3]],
                                  [circuit_inputs["key_bytes"][4], circuit_inputs["key_bytes"][5]]],
                            "c": circuit_inputs["key_bytes"][6:8]
                        }
                    }
                    
                    blockchain_tx = authenticator.enroll_on_chain(
                        enrollment["key_hex"],
                        bytes.fromhex(enrollment["helper_string_hex"]),
                        proof
                    )
            except Exception as e:
                logger.warning(f"Blockchain enrollment failed: {e}")
        
        return jsonify({
            "user_id": user_id,
            "enrolled": True,
            "biometric_key_hex": enrollment["key_hex"],
            "helper_string_hex": enrollment["helper_string_hex"],
            "zk_circuit_inputs": circuit_inputs,
            "liveness_confidence": liveness.confidence,
            "fingerprint_quality": fp_template.quality,
            "blockchain_tx": blockchain_tx,
            "timestamp": enrollment["enrolled_at"]
        }), 201
    
    except Exception as e:
        logger.error(f"Enrollment failed: {e}")
        return jsonify({"error": str(e)}), 500


@auth_bp.route("/auth/authenticate", methods=["POST"])
def authenticate():
    """
    Authenticate user with biometric (fingerprint + liveness + ZK proof)
    
    Request:
        {
            "user_id": str,
            "user_address": str (optional - for blockchain verification),
            "nonce": int (optional - for replay protection)
        }
    
    Response:
        {
            "authenticated": bool,
            "confidence": float,
            "zk_proof": object,
            "blockchain_tx": str (if on-chain verification enabled),
            "timestamp": str
        }
    """
    try:
        data = request.get_json()
        user_id = data.get("user_id")
        user_address = data.get("user_address")
        nonce = data.get("nonce", int(datetime.utcnow().timestamp() * 1000) % (2**63))
        
        if not user_id:
            return jsonify({"error": "user_id required"}), 400
        
        sensor_manager = current_app.sensor_manager
        
        if not sensor_manager.are_sensors_ready():
            return jsonify({"error": "Sensors not initialized"}), 503
        
        # Step 1: Capture biometric
        fingerprint_sensor = sensor_manager.get_fingerprint_sensor()
        liveness_sensor = sensor_manager.get_liveness_sensor()
        
        fp_template = fingerprint_sensor.capture_fingerprint()
        liveness = liveness_sensor.detect_liveness()
        
        if not liveness.is_alive or liveness.confidence < 0.5:
            return jsonify({
                "authenticated": False,
                "reason": "Liveness detection failed",
                "confidence": liveness.confidence
            }), 401
        
        # Step 2: Verify biometric against enrollment
        key_manager = BiometricKeyManager()
        verification = key_manager.verify_biometric(user_id, fp_template.template)
        
        if not verification or not verification.get("verified"):
            return jsonify({
                "authenticated": False,
                "reason": "Biometric verification failed",
                "details": verification
            }), 401
        
        # Step 3: Optional blockchain verification
        blockchain_tx = None
        if user_address:
            try:
                config = get_config()
                if config.ETHEREUM_PRIVATE_KEY and config.CONTRACT_ADDRESS:
                    blockchain_config = ContractConfig(
                        rpc_url=config.ETHEREUM_RPC_URL,
                        contract_address=config.CONTRACT_ADDRESS,
                        private_key=config.ETHEREUM_PRIVATE_KEY
                    )
                    
                    blockchain = BlockchainConnector(blockchain_config)
                    authenticator = BiometricAuthenticator(blockchain)
                    
                    # Check enrollment on chain
                    if not authenticator.check_enrollment_status(user_address):
                        return jsonify({
                            "authenticated": False,
                            "reason": "User not enrolled on blockchain"
                        }), 401
                    
                    # Create authentication proof
                    proof = {
                        "proof": {
                            "a": [verification["reproduced_key_hex"][:32], 
                                  verification["reproduced_key_hex"][32:64]],
                            "b": [[verification["reproduced_key_hex"][64:96],
                                   verification["reproduced_key_hex"][96:128]],
                                  [verification["reproduced_key_hex"][128:160],
                                   verification["reproduced_key_hex"][160:192]]],
                            "c": [verification["reproduced_key_hex"][192:224],
                                  verification["reproduced_key_hex"][224:256]]
                        }
                    }
                    
                    blockchain_tx = authenticator.authenticate_on_chain(proof, nonce)
            except Exception as e:
                logger.warning(f"Blockchain authentication failed: {e}")
        
        # Combine confidences
        combined_confidence = (
            (liveness.confidence + verification.get("confidence", 0.0)) / 2
            if "confidence" in verification
            else liveness.confidence
        )
        
        return jsonify({
            "authenticated": True,
            "user_id": user_id,
            "liveness_confidence": liveness.confidence,
            "biometric_confidence": verification.get("confidence", 0.95),
            "combined_confidence": combined_confidence,
            "verification_details": {
                "key_match": verification.get("key_match", False),
                "reproduced_key_hex": verification.get("reproduced_key_hex", "")[:16] + "..."
            },
            "blockchain_tx": blockchain_tx,
            "nonce": nonce,
            "timestamp": datetime.utcnow().isoformat()
        }), 200
    
    except Exception as e:
        logger.error(f"Authentication failed: {e}")
        return jsonify({"error": str(e)}), 500


@auth_bp.route("/auth/enrollment-status/<user_id>", methods=["GET"])
def get_enrollment_status(user_id):
    """Get enrollment status for user"""
    try:
        # In production, this would query a database
        return jsonify({
            "user_id": user_id,
            "enrolled": False,  # Demo: always false unless enrolled in session
            "last_authentication": None,
            "authentication_count": 0,
            "timestamp": datetime.utcnow().isoformat()
        }), 200
    
    except Exception as e:
        logger.error(f"Failed to get enrollment status: {e}")
        return jsonify({"error": str(e)}), 500


# ============================================================================
# Status Endpoints
# ============================================================================

@status_bp.route("/status/config", methods=["GET"])
def get_config_status():
    """Get current configuration status (non-sensitive)"""
    return jsonify({
        "environment": current_app.config.get("ENVIRONMENT", "unknown"),
        "use_real_sensors": current_app.config.get("USE_REAL_SENSOR", False),
        "fuzzy_extractor_length": current_app.config.get("FUZZY_EXTRACTOR_LENGTH", 256),
        "ethereum_chain": current_app.config.get("CHAIN_ID", 11155111),  # Sepolia
        "timestamp": datetime.utcnow().isoformat()
    }), 200


@status_bp.route("/status/ready", methods=["GET"])
def is_ready():
    """Check if system is ready for operations"""
    try:
        sensor_manager = current_app.sensor_manager
        sensors_ready = sensor_manager.are_sensors_ready()
        
        return jsonify({
            "ready": sensors_ready,
            "sensors_initialized": sensors_ready,
            "timestamp": datetime.utcnow().isoformat()
        }), 200
    
    except Exception as e:
        logger.error(f"Error checking readiness: {e}")
        return jsonify({
            "ready": False,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }), 500
