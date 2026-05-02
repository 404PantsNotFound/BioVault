// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface IGroth16Verifier {
    function verifyProof(
        uint256[2] calldata pA,
        uint256[2][2] calldata pB,
        uint256[2] calldata pC,
        uint256[2] calldata pubSignals
    ) external view returns (bool);
}

/// @title BioVault
/// @notice Zero-knowledge identity registry using commitment-based biometric authentication.
contract BioVault {
    struct Identity {
        address owner;
        uint256 nonce;
        bool active;
        bool revoked;
    }

    error ZeroCommitment();
    error IdentityAlreadyExists();
    error IdentityNotFound();
    error IdentityIsRevoked();
    error UnauthorizedRevocation();
    error InvalidProofEncoding();
    error ReplayDetected(uint256 expectedNonce, uint256 providedNonce);

    event IdentityRegistered(address indexed owner, bytes32 indexed commitment, uint256 nonce);
    event VerificationAttempt(
        address indexed caller,
        bytes32 indexed commitment,
        uint256 indexed nonce,
        bool success
    );
    event IdentityRevoked(address indexed owner, bytes32 indexed commitment, uint256 nonce);

    IGroth16Verifier public immutable verifier;
    mapping(bytes32 => Identity) private identities;

    constructor(address verifierAddress) {
        require(verifierAddress != address(0), "Invalid verifier");
        verifier = IGroth16Verifier(verifierAddress);
    }

    function register(bytes32 commitment) external {
        if (commitment == bytes32(0)) revert ZeroCommitment();

        Identity storage identity = identities[commitment];
        if (identity.active || identity.revoked) revert IdentityAlreadyExists();

        identities[commitment] = Identity({owner: msg.sender, nonce: 0, active: true, revoked: false});

        emit IdentityRegistered(msg.sender, commitment, 0);
    }

    function verify(bytes calldata proof, bytes32 commitment) external returns (bool) {
        Identity storage identity = identities[commitment];
        if (!identity.active) revert IdentityNotFound();
        if (identity.revoked) revert IdentityIsRevoked();

        (
            uint256[2] memory pA,
            uint256[2][2] memory pB,
            uint256[2] memory pC,
            uint256[2] memory pubSignals,
            uint256 providedNonce
        ) = _decodeProof(proof);

        uint256 expectedNonce = identity.nonce;
        if (providedNonce != expectedNonce) {
            revert ReplayDetected(expectedNonce, providedNonce);
        }

        // Bind the public circuit commitment to the registered identity commitment.
        if (pubSignals[0] != uint256(commitment)) {
            emit VerificationAttempt(msg.sender, commitment, providedNonce, false);
            return false;
        }

        bool verified = verifier.verifyProof(pA, pB, pC, pubSignals);
        if (verified) {
            identity.nonce = expectedNonce + 1;
        }

        emit VerificationAttempt(msg.sender, commitment, providedNonce, verified);
        return verified;
    }

    function revokeIdentity(bytes32 commitment) external {
        Identity storage identity = identities[commitment];
        if (!identity.active) revert IdentityNotFound();
        if (identity.owner != msg.sender) revert UnauthorizedRevocation();

        identity.active = false;
        identity.revoked = true;

        emit IdentityRevoked(msg.sender, commitment, identity.nonce);
    }

    function getIdentity(bytes32 commitment)
        external
        view
        returns (address owner, uint256 nonce, bool active, bool revoked)
    {
        Identity memory identity = identities[commitment];
        return (identity.owner, identity.nonce, identity.active, identity.revoked);
    }

    function _decodeProof(bytes calldata proof)
        private
        pure
        returns (
            uint256[2] memory pA,
            uint256[2][2] memory pB,
            uint256[2] memory pC,
            uint256[2] memory pubSignals,
            uint256 nonce
        )
    {
        // 2 + 4 + 2 + 2 + 1 words = 11 * 32 bytes.
        if (proof.length != 352) revert InvalidProofEncoding();
        return abi.decode(proof, (uint256[2], uint256[2][2], uint256[2], uint256[2], uint256));
    }
}