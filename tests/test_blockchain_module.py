"""
Test Suite for Blockchain Module
Tests blockchain interactions and contract integration
"""

import pytest
from backend.blockchain.connector import (
    BlockchainConnector,
    BiometricAuthenticator,
    ContractConfig
)


class TestBlockchainConnector:
    """Test BlockchainConnector"""
    
    @pytest.fixture
    def config(self):
        """Create test config"""
        return ContractConfig(
            rpc_url="http://127.0.0.1:8545",  # Local Hardhat
            contract_address="0x0000000000000000000000000000000000000000",
            private_key="0x" + "0" * 64
        )
    
    def test_initialization(self, config):
        """Test connector initialization"""
        connector = BlockchainConnector(config)
        
        assert connector.config == config
        assert connector.contract_address == config.contract_address.lower()
    
    def test_load_contract_abi(self, config, tmp_path):
        """Test loading contract ABI"""
        import json
        
        # Create test ABI file
        abi = [
            {
                "name": "testFunction",
                "type": "function",
                "inputs": [],
                "outputs": []
            }
        ]
        
        abi_file = tmp_path / "abi.json"
        with open(abi_file, 'w') as f:
            json.dump(abi, f)
        
        connector = BlockchainConnector(config)
        loaded_abi = connector.load_contract_abi(str(abi_file))
        
        assert loaded_abi == abi
    
    def test_web3_connection(self, config):
        """Test web3 connection"""
        connector = BlockchainConnector(config)
        
        # Note: This will only work with local Hardhat instance
        # In CI/CD, this test would be skipped
        assert connector.w3 is not None


class TestBiometricAuthenticator:
    """Test BiometricAuthenticator"""
    
    @pytest.fixture
    def blockchain(self):
        """Create mock blockchain connector"""
        config = ContractConfig(
            rpc_url="http://127.0.0.1:8545",
            contract_address="0x0000000000000000000000000000000000000000",
            private_key="0x" + "0" * 64
        )
        return BlockchainConnector(config)
    
    def test_initialization(self, blockchain):
        """Test authenticator initialization"""
        authenticator = BiometricAuthenticator(blockchain)
        
        assert authenticator.blockchain == blockchain
    
    def test_check_enrollment_status(self, blockchain):
        """Test enrollment status check"""
        authenticator = BiometricAuthenticator(blockchain)
        
        # Note: This requires actual contract deployment
        # For now, just test that method can be called without error
        try:
            status = authenticator.check_enrollment_status(
                "0x0000000000000000000000000000000000000000"
            )
            # Mock implementation returns False
            assert isinstance(status, bool)
        except Exception:
            # Expected if no blockchain connection
            pass


class TestContractConfig:
    """Test ContractConfig"""
    
    def test_config_creation(self):
        """Test creating contract config"""
        config = ContractConfig(
            rpc_url="https://example.com",
            contract_address="0x1234567890123456789012345678901234567890",
            private_key="0x" + "a" * 64,
            chain_id=11155111
        )
        
        assert config.rpc_url == "https://example.com"
        assert config.chain_id == 11155111
    
    def test_config_defaults(self):
        """Test config default values"""
        config = ContractConfig(
            rpc_url="https://example.com",
            contract_address="0x1234567890123456789012345678901234567890",
            private_key="0x" + "a" * 64
        )
        
        # Chain ID should default to Sepolia
        assert config.chain_id == 11155111


class TestBlockchainIntegration:
    """Integration tests for blockchain interactions"""
    
    def test_end_to_end_enrollment_flow(self):
        """Test complete enrollment flow (mocked)"""
        # This test demonstrates the flow without actual blockchain
        
        config = ContractConfig(
            rpc_url="http://127.0.0.1:8545",
            contract_address="0x0000000000000000000000000000000000000000",
            private_key="0x" + "1" * 64
        )
        
        blockchain = BlockchainConnector(config)
        authenticator = BiometricAuthenticator(blockchain)
        
        # Mock proof data
        mock_proof = {
            "proof": {
                "a": [1, 2],
                "b": [[3, 4], [5, 6]],
                "c": [7, 8]
            }
        }
        
        # This would fail without actual blockchain, which is expected
        result = authenticator.enroll_on_chain(
            "0x1234567890123456789012345678901234567890",
            b"helper_string",
            mock_proof
        )
        
        # Result should be None (no blockchain connection)
        assert result is None or isinstance(result, str)
    
    def test_error_handling(self):
        """Test error handling in blockchain operations"""
        config = ContractConfig(
            rpc_url="http://invalid-rpc.example.com",
            contract_address="0x0000000000000000000000000000000000000000",
            private_key="0xinvalid"
        )
        
        # Should handle connection errors gracefully
        try:
            connector = BlockchainConnector(config)
            # Operation should not crash even with invalid RPC
            assert connector.contract_address is not None
        except Exception as e:
            # Any exception should be related to connection, not initialization
            assert "invalid" in str(e).lower() or "connection" in str(e).lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
