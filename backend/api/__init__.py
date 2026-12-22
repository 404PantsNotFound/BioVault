"""
BioVault Flask REST API
Main application factory and configuration
"""

import logging
import logging.config
from flask import Flask, jsonify, request
from functools import wraps

from config import Config, get_config
from backend.sensor.manager import SensorManager
from backend.sensor import SensorException
from backend.crypto.zk_bridge import BiometricKeyManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class APIException(Exception):
    """Base API exception"""
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def handle_api_errors(f):
    """Decorator to handle API errors globally"""
    @wraps(f)
    def decorated(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except APIException as e:
            logger.warning(f"API Error: {e.message}")
            return jsonify({"error": e.message}), e.status_code
        except SensorException as e:
            logger.error(f"Sensor Error: {e}")
            return jsonify({"error": f"Sensor error: {str(e)}"}), 500
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
            return jsonify({"error": "Internal server error"}), 500
    return decorated


def create_app(config: Config = None):
    """
    Application factory
    
    Args:
        config: Configuration object (uses get_config() if None)
        
    Returns:
        Flask app instance
    """
    if config is None:
        config = get_config()
    
    app = Flask(__name__)
    app.config.from_object(config)
    
    # Register error handlers
    register_error_handlers(app)
    
    # Initialize sensors
    sensor_manager = SensorManager()
    if not sensor_manager.initialize_all():
        logger.warning("Some sensors failed to initialize")
    
    app.sensor_manager = sensor_manager
    
    # Shared across requests so enrolled users can authenticate (in memory only)
    app.key_manager = BiometricKeyManager()
    
    # Register blueprints
    from backend.api.routes import (
        health_bp, 
        sensor_bp, 
        auth_bp,
        status_bp
    )
    
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(sensor_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(status_bp, url_prefix="/api")
    
    logger.info(f"Flask app created - Environment: {config.ENVIRONMENT}")
    
    return app


def register_error_handlers(app: Flask):
    """Register global error handlers"""
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Endpoint not found"}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {error}")
        return jsonify({"error": "Internal server error"}), 500
    
    @app.before_request
    def before_request():
        """Before each request"""
        logger.debug(f"Request: {request.method} {request.path}")
    
    @app.after_request
    def after_request(response):
        """After each request"""
        logger.debug(f"Response: {response.status_code}")
        return response


if __name__ == "__main__":
    # For development: flask run
    app = create_app()
    app.run(debug=True, host="127.0.0.1", port=5000)
