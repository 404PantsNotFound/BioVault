/**
 * BioVault Hardhat Configuration
 * For compiling and deploying Solidity contracts to Ethereum Sepolia
 */

require("@nomicfoundation/hardhat-toolbox");
require("@nomiclabs/hardhat-ethers");
require("@nomiclabs/hardhat-etherscan");
require("dotenv").config();

const SEPOLIA_RPC_URL = process.env.ETHEREUM_RPC_URL || "https://sepolia.infura.io/v3/";
const PRIVATE_KEY = process.env.ETHEREUM_PRIVATE_KEY || "0x" + "0".repeat(64);
const ETHERSCAN_API_KEY = process.env.ETHERSCAN_API_KEY || "";

module.exports = {
    solidity: {
        version: "0.8.0",
        settings: {
            optimizer: {
                enabled: true,
                runs: 200,
            },
        },
    },
    
    networks: {
        sepolia: {
            url: SEPOLIA_RPC_URL,
            accounts: [PRIVATE_KEY],
            chainId: 11155111,
        },
        
        hardhat: {
            chainId: 31337,
            allowUnlimitedContractSize: true,
        },
        
        localhost: {
            url: "http://127.0.0.1:8545",
        },
    },
    
    etherscan: {
        apiKey: ETHERSCAN_API_KEY,
    },
    
    paths: {
        sources: "./contracts",
        tests: "./tests",
        cache: "./cache",
        artifacts: "./artifacts",
    },
};
