"""
BioVault Blockchain Module
Web3.py integration for Ethereum smart contracts
"""

import logging
from typing import Dict, Optional, Tuple
from urllib.parse import urlsplit
from web3 import Web3
from eth_account import Account
from eth_keys.datatypes import PrivateKey
from dataclasses import dataclass
from datetime import datetime
import json

logger = logging.getLogger(__name__)


@dataclass
class ContractConfig:
    """Blockchain contract configuration"""
    rpc_url: str
    contract_address: str
    private_key: str
    chain_id: int = 11155111  # Sepolia


class BlockchainConnector:
    """
    Manages blockchain interactions via web3.py
    Handles contract deployment, enrollment, and authentication
    """
    
    def __init__(self, config: ContractConfig):
        """
        Initialize blockchain connector
        
        Args:
            config: ContractConfig with RPC, address, and key
        """
        self.config = config
        self.w3 = Web3(Web3.HTTPProvider(config.rpc_url))
        
        # RPC URLs usually contain an API key, so only the host is logged
        rpc_host = urlsplit(config.rpc_url).hostname
        
        # Verify connection
        if not self.w3.is_connected():
            logger.warning(f"Failed to connect to {rpc_host}")
        else:
            logger.info(f"Connected to blockchain: {rpc_host}")
        
        # Setup account
        if config.private_key:
            try:
                self.account = Account.from_key(config.private_key)
                logger.info(f"Account loaded: {self.account.address}")
            except Exception as e:
                logger.error(f"Failed to load account: {e}")
                self.account = None
        else:
            self.account = None
        
        self.contract_address = Web3.to_checksum_address(config.contract_address)
        self.contract = None
    
    def load_contract_abi(self, abi_path: str) -> Optional[list]:
        """
        Load contract ABI from JSON file
        
        Args:
            abi_path: Path to contract ABI file
            
        Returns:
            Contract ABI or None
        """
        try:
            with open(abi_path, 'r') as f:
                abi = json.load(f)
            logger.info(f"Contract ABI loaded: {abi_path}")
            return abi
        except Exception as e:
            logger.error(f"Failed to load ABI: {e}")
            return None
    
    def initialize_contract(self, abi: list):
        """
        Initialize contract instance
        
        Args:
            abi: Contract ABI
        """
        try:
            self.contract = self.w3.eth.contract(
                address=self.contract_address,
                abi=abi
            )
            logger.info("Contract instance initialized")
        except Exception as e:
            logger.error(f"Failed to initialize contract: {e}")
    
    def get_gas_price(self) -> Optional[int]:
        """Get current gas price"""
        try:
            gas_price = self.w3.eth.gas_price
            logger.debug(f"Current gas price: {gas_price} wei")
            return gas_price
        except Exception as e:
            logger.error(f"Failed to get gas price: {e}")
            return None
    
    def estimate_gas(
        self,
        function_name: str,
        *args,
        **kwargs
    ) -> Optional[int]:
        """
        Estimate gas for function call
        
        Args:
            function_name: Name of contract function
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Estimated gas or None
        """
        try:
            if not self.contract:
                logger.error("Contract not initialized")
                return None
            
            func = getattr(self.contract.functions, function_name)
            gas_estimate = func(*args, **kwargs).estimate_gas(
                {'from': self.account.address}
            )
            logger.debug(f"Gas estimate for {function_name}: {gas_estimate}")
            return gas_estimate
        
        except Exception as e:
            logger.error(f"Gas estimation failed: {e}")
            return None
    
    def call_function(
        self,
        function_name: str,
        *args,
        **kwargs
    ) -> Optional[any]:
        """
        Call read-only contract function
        
        Args:
            function_name: Function to call
            *args: Function arguments
            **kwargs: Keyword arguments
            
        Returns:
            Function return value or None
        """
        try:
            if not self.contract:
                logger.error("Contract not initialized")
                return None
            
            func = getattr(self.contract.functions, function_name)
            result = func(*args, **kwargs).call()
            logger.debug(f"Contract call {function_name}: {result}")
            return result
        
        except Exception as e:
            logger.error(f"Contract call failed: {e}")
            return None
    
    def send_transaction(
        self,
        function_name: str,
        *args,
        gas_limit: int = 500000,
        **kwargs
    ) -> Optional[str]:
        """
        Send transaction to contract
        
        Args:
            function_name: Function to call
            *args: Function arguments
            gas_limit: Gas limit for transaction
            **kwargs: Keyword arguments
            
        Returns:
            Transaction hash or None
        """
        try:
            if not self.contract or not self.account:
                logger.error("Contract or account not initialized")
                return None
            
            func = getattr(self.contract.functions, function_name)
            
            # Build transaction
            tx = func(*args, **kwargs).build_transaction({
                'from': self.account.address,
                'nonce': self.w3.eth.get_transaction_count(self.account.address),
                'gas': gas_limit,
                'gasPrice': self.w3.eth.gas_price,
                'chainId': self.config.chain_id
            })
            
            # Sign transaction
            signed_tx = self.w3.eth.account.sign_transaction(tx, self.account.key)
            
            # Send transaction
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            tx_hash_hex = tx_hash.hex()
            
            logger.info(f"Transaction sent: {function_name}, Hash: {tx_hash_hex}")
            return tx_hash_hex
        
        except Exception as e:
            logger.error(f"Failed to send transaction: {e}")
            return None
    
    def wait_for_transaction(
        self,
        tx_hash: str,
        timeout: int = 300
    ) -> Optional[Dict]:
        """
        Wait for transaction to be mined
        
        Args:
            tx_hash: Transaction hash
            timeout: Timeout in seconds
            
        Returns:
            Transaction receipt or None
        """
        try:
            receipt = self.w3.eth.wait_for_transaction_receipt(
                tx_hash,
                timeout=timeout
            )
            
            logger.info(
                f"Transaction mined: {tx_hash}, "
                f"Block: {receipt['blockNumber']}, "
                f"Gas used: {receipt['gasUsed']}"
            )
            
            return receipt
        
        except Exception as e:
            logger.error(f"Failed to wait for transaction: {e}")
            return None
    
    def get_transaction_receipt(self, tx_hash: str) -> Optional[Dict]:
        """Get transaction receipt"""
        try:
            receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            return receipt
        except Exception as e:
            logger.error(f"Failed to get receipt: {e}")
            return None


class BiometricAuthenticator:
    """
    High-level interface for biometric authentication on blockchain
    """
    
    def __init__(self, blockchain: BlockchainConnector):
        """
        Initialize biometric authenticator
        
        Args:
            blockchain: BlockchainConnector instance
        """
        self.blockchain = blockchain
        logger.info("BiometricAuthenticator initialized")
    
    def enroll_on_chain(
        self,
        biometric_key_hash: str,
        helper_string: bytes,
        enrollment_proof: Dict
    ) -> Optional[str]:
        """
        Enroll biometric on blockchain
        
        Args:
            biometric_key_hash: Hash of derived key
            helper_string: Helper string for error correction
            enrollment_proof: ZK proof of enrollment
            
        Returns:
            Transaction hash or None
        """
        try:
            # Convert proof to contract format
            proof_a = (
                int(enrollment_proof['proof']['a'][0]),
                int(enrollment_proof['proof']['a'][1])
            )
            proof_b = (
                (int(enrollment_proof['proof']['b'][0][0]),
                 int(enrollment_proof['proof']['b'][0][1])),
                (int(enrollment_proof['proof']['b'][1][0]),
                 int(enrollment_proof['proof']['b'][1][1]))
            )
            proof_c = (
                int(enrollment_proof['proof']['c'][0]),
                int(enrollment_proof['proof']['c'][1])
            )
            
            # Convert key hash
            key_hash = bytes.fromhex(biometric_key_hash.replace('0x', ''))
            
            # Send enrollment transaction
            tx_hash = self.blockchain.send_transaction(
                'enrollBiometric',
                key_hash,
                helper_string,
                (proof_a, proof_b, proof_c),
                gas_limit=1000000
            )
            
            if tx_hash:
                logger.info(f"Enrollment transaction sent: {tx_hash}")
                
                # Wait for confirmation
                receipt = self.blockchain.wait_for_transaction(tx_hash)
                if receipt and receipt['status'] == 1:
                    logger.info("Enrollment confirmed on blockchain")
                    return tx_hash
            
            return None
        
        except Exception as e:
            logger.error(f"Enrollment failed: {e}")
            return None
    
    def authenticate_on_chain(
        self,
        authentication_proof: Dict,
        nonce: int
    ) -> Optional[str]:
        """
        Authenticate user on blockchain
        
        Args:
            authentication_proof: ZK proof of authentication
            nonce: Nonce for replay protection
            
        Returns:
            Transaction hash or None
        """
        try:
            # Convert proof
            proof_a = (
                int(authentication_proof['proof']['a'][0]),
                int(authentication_proof['proof']['a'][1])
            )
            proof_b = (
                (int(authentication_proof['proof']['b'][0][0]),
                 int(authentication_proof['proof']['b'][0][1])),
                (int(authentication_proof['proof']['b'][1][0]),
                 int(authentication_proof['proof']['b'][1][1]))
            )
            proof_c = (
                int(authentication_proof['proof']['c'][0]),
                int(authentication_proof['proof']['c'][1])
            )
            
            # Send authentication transaction
            tx_hash = self.blockchain.send_transaction(
                'authenticate',
                (proof_a, proof_b, proof_c),
                nonce,
                gas_limit=500000
            )
            
            if tx_hash:
                logger.info(f"Authentication transaction sent: {tx_hash}")
                receipt = self.blockchain.wait_for_transaction(tx_hash)
                
                if receipt and receipt['status'] == 1:
                    logger.info("Authentication verified on blockchain")
                    return tx_hash
            
            return None
        
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            return None
    
    def check_enrollment_status(self, user_address: str) -> bool:
        """
        Check if user is enrolled
        
        Args:
            user_address: User's Ethereum address
            
        Returns:
            Whether user is enrolled
        """
        try:
            is_enrolled = self.blockchain.call_function(
                'isUserEnrolled',
                Web3.to_checksum_address(user_address)
            )
            logger.debug(f"Enrollment status for {user_address}: {is_enrolled}")
            return is_enrolled
        
        except Exception as e:
            logger.error(f"Failed to check enrollment: {e}")
            return False
    
    def get_user_proof_count(self, user_address: str) -> int:
        """Get number of verified proofs for user"""
        try:
            count = self.blockchain.call_function(
                'getProofCount',
                Web3.to_checksum_address(user_address)
            )
            return count
        except Exception as e:
            logger.error(f"Failed to get proof count: {e}")
            return 0
