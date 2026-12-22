"""
BioVault Configuration Management
Centralized configuration for all environments
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BASE_DIR = Path(__file__).parent.absolute()


class Config:
    """Base configuration"""
    
    # Environment
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    
    # Sensor Configuration
    USE_REAL_SENSOR = os.getenv("USE_REAL_SENSOR", "False").lower() == "true"
    MOCK_FINGERPRINT_QUALITY = int(os.getenv("MOCK_FINGERPRINT_QUALITY", "95"))
    MOCK_FINGERPRINT_REPEAT = os.getenv("MOCK_FINGERPRINT_REPEAT", "False").lower() == "true"
    MOCK_LIVENESS_SCORE = float(os.getenv("MOCK_LIVENESS_SCORE", "0.98"))
    
    # Flask
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
    
    # Blockchain
    ETHEREUM_RPC_URL = os.getenv("ETHEREUM_RPC_URL", "https://sepolia.infura.io/v3/")
    ETHEREUM_PRIVATE_KEY = os.getenv("ETHEREUM_PRIVATE_KEY", "")
    CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS", "0x0000000000000000000000000000000000000000")
    GAS_LIMIT = int(os.getenv("GAS_LIMIT", "500000"))
    CHAIN_ID = 11155111  # Sepolia
    
    # Database
    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/biovault.db")
    
    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # Cryptography
    FUZZY_EXTRACTOR_LENGTH = 256  # bits
    ZK_PROOF_THRESHOLD = 0.95


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False


class TestingConfig(Config):
    """Testing configuration"""
    DEBUG = True
    TESTING = True
    DATABASE_URL = "sqlite:///:memory:"


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False


def get_config():
    """Get configuration based on environment"""
    env = os.getenv("ENVIRONMENT", "development").lower()
    
    config_map = {
        "development": DevelopmentConfig,
        "testing": TestingConfig,
        "production": ProductionConfig,
    }
    
    return config_map.get(env, DevelopmentConfig)
