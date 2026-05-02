"""
Circom Circuit Compilation and Management
Handles circuit compilation, witness generation, and proof creation
"""

import json
import logging
import subprocess
import os
from typing import Dict, Optional, List
from pathlib import Path
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class CircomCircuit:
    """Circom circuit metadata"""
    name: str
    file_path: str
    power: int  # Constraint system size (power of 2)
    public_signals: List[str]
    description: str


class CircomCompiler:
    """
    Manages Circom circuit compilation
    Requires: circom, snarkjs, and Node.js
    """
    
    # Available circuits
    CIRCUITS = {
        "biometric_auth": CircomCircuit(
            name="biometric_auth",
            file_path="circuits/biometric_auth.circom",
            power=20,  # ~1M constraints
            public_signals=["publicKey", "userIdHash", "helperString"],
            description="Biometric authentication proof"
        ),
        "liveness_proof": CircomCircuit(
            name="liveness_proof",
            file_path="circuits/liveness_proof.circom",
            power=18,  # ~256K constraints
            public_signals=["livenessScore", "scoreHash", "threshold"],
            description="Liveness detection proof"
        ),
    }
    
    def __init__(self, circuits_dir: str = "circuits"):
        """Initialize Circom compiler"""
        self.circuits_dir = Path(circuits_dir)
        self.build_dir = self.circuits_dir / "build"
        self.build_dir.mkdir(exist_ok=True)
        
        logger.info(f"CircomCompiler initialized at {circuits_dir}")
    
    def compile_circuit(
        self, 
        circuit_name: str,
        optimization_level: int = 2
    ) -> bool:
        """
        Compile Circom circuit
        
        Args:
            circuit_name: Name of circuit (e.g., 'biometric_auth')
            optimization_level: 0-2 (higher = smaller)
            
        Returns:
            bool: Success status
        """
        if circuit_name not in self.CIRCUITS:
            logger.error(f"Unknown circuit: {circuit_name}")
            return False
        
        circuit = self.CIRCUITS[circuit_name]
        circuit_path = self.circuits_dir / Path(circuit.file_path).name
        
        if not circuit_path.exists():
            logger.error(f"Circuit file not found: {circuit_path}")
            return False
        
        try:
            output_dir = self.build_dir / circuit_name
            output_dir.mkdir(exist_ok=True)
            
            # Compile command
            cmd = [
                "circom",
                str(circuit_path),
                "--r1cs",
                "--wasm",
                "--sym",
                "-o", str(output_dir),
                f"-O{optimization_level}"
            ]
            
            logger.info(f"Compiling circuit: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                logger.error(f"Compilation error: {result.stderr}")
                return False
            
            logger.info(f"Circuit compiled successfully: {circuit_name}")
            return True
        
        except FileNotFoundError:
            logger.error("circom not found. Install: npm install -g circom")
            return False
        except Exception as e:
            logger.error(f"Compilation failed: {e}")
            return False
    
    def generate_witness(
        self,
        circuit_name: str,
        input_json: Dict
    ) -> Optional[bytes]:
        """
        Generate witness from circuit inputs
        
        Args:
            circuit_name: Circuit name
            input_json: Circuit inputs as dictionary
            
        Returns:
            Witness bytes, or None if generation failed
        """
        try:
            circuit = self.CIRCUITS[circuit_name]
            output_dir = self.build_dir / circuit_name
            
            # Save inputs to file
            input_file = output_dir / "input.json"
            with open(input_file, 'w') as f:
                json.dump(input_json, f)
            
            # Generate witness using snarkjs
            cmd = [
                "snarkjs",
                "wtns",
                "calculate",
                str(output_dir / f"{circuit_name}_js" / f"{circuit_name}.wasm"),
                str(input_file),
                str(output_dir / "witness.wtns")
            ]
            
            logger.info(f"Generating witness for {circuit_name}")
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                logger.error(f"Witness generation error: {result.stderr}")
                return None
            
            # Read witness file
            witness_file = output_dir / "witness.wtns"
            with open(witness_file, 'rb') as f:
                witness = f.read()
            
            logger.info(f"Witness generated: {len(witness)} bytes")
            return witness
        
        except Exception as e:
            logger.error(f"Witness generation failed: {e}")
            return None
    
    def create_proof(
        self,
        circuit_name: str,
        input_json: Dict
    ) -> Optional[Dict]:
        """
        Create ZK proof for given inputs
        
        Args:
            circuit_name: Circuit name
            input_json: Circuit inputs
            
        Returns:
            Dictionary with proof and public signals, or None
        """
        try:
            # Generate witness
            witness = self.generate_witness(circuit_name, input_json)
            if not witness:
                return None
            
            # Generate proof (requires setup keys)
            # This is simplified - actual implementation requires:
            # 1. Powers of Tau
            # 2. Circuit-specific setup
            # 3. Verification key
            
            output_dir = self.build_dir / circuit_name
            
            cmd = [
                "snarkjs",
                "groth16",
                "prove",
                str(output_dir / f"{circuit_name}_final.zkey"),
                str(output_dir / "witness.wtns"),
                str(output_dir / "proof.json"),
                str(output_dir / "public.json")
            ]
            
            logger.info(f"Creating proof for {circuit_name}")
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode != 0:
                logger.error(f"Proof generation error: {result.stderr}")
                return None
            
            # Read proof and public signals
            with open(output_dir / "proof.json", 'r') as f:
                proof = json.load(f)
            
            with open(output_dir / "public.json", 'r') as f:
                public = json.load(f)
            
            logger.info(f"Proof created successfully")
            
            return {
                "circuit": circuit_name,
                "proof": proof,
                "publicSignals": public
            }
        
        except subprocess.TimeoutExpired:
            logger.error("Proof generation timeout")
            return None
        except Exception as e:
            logger.error(f"Proof creation failed: {e}")
            return None
    
    def verify_proof(
        self,
        circuit_name: str,
        proof: Dict,
        public_signals: List
    ) -> bool:
        """
        Verify ZK proof
        
        Args:
            circuit_name: Circuit name
            proof: Proof object
            public_signals: Public signals
            
        Returns:
            bool: Verification result
        """
        try:
            output_dir = self.build_dir / circuit_name
            
            # Create verification input
            verification_input = {
                "proof": proof,
                "publicSignals": public_signals
            }
            
            # Write to file
            input_file = output_dir / "verify_input.json"
            with open(input_file, 'w') as f:
                json.dump(verification_input, f)
            
            # Verify using snarkjs
            cmd = [
                "snarkjs",
                "groth16",
                "verify",
                str(output_dir / f"{circuit_name}_vkey.json"),
                str(input_file),
                str(output_dir / "proof.json"),
                str(output_dir / "public.json")
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info("Proof verified successfully")
                return True
            else:
                logger.warning("Proof verification failed")
                return False
        
        except Exception as e:
            logger.error(f"Proof verification failed: {e}")
            return False
    
    def get_circuit_info(self, circuit_name: str) -> Optional[Dict]:
        """Get circuit information"""
        if circuit_name not in self.CIRCUITS:
            return None
        
        circuit = self.CIRCUITS[circuit_name]
        return {
            "name": circuit.name,
            "description": circuit.description,
            "public_signals": circuit.public_signals,
            "estimated_constraints": 2 ** circuit.power
        }
    
    @staticmethod
    def list_circuits() -> Dict[str, Dict]:
        """List all available circuits"""
        return {
            name: {
                "description": circuit.description,
                "file": circuit.file_path,
                "public_signals": circuit.public_signals
            }
            for name, circuit in CircomCompiler.CIRCUITS.items()
        }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    compiler = CircomCompiler()
    
    # List circuits
    print("Available Circuits:")
    for name, info in compiler.list_circuits().items():
        print(f"  {name}: {info['description']}")
