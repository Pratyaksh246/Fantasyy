// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts-upgradeable/access/AccessControlUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/Initializable.sol";

/**
 * @title ContestCommit
 * @dev Store Merkle root commitments for lineups
 */
contract ContestCommit is Initializable, AccessControlUpgradeable {
    
    bytes32 public constant ORCHESTRATOR_ROLE = keccak256("ORCHESTRATOR_ROLE");

    // Events
    event RoundCommitted(uint256 indexed roundId, bytes32 merkleRoot, uint256 totalParticipants);
    event LineupVerified(uint256 indexed roundId, address indexed user, bytes32 leafHash);

    // Round commitments: roundId => merkleRoot
    mapping(uint256 => bytes32) public roundCommitments;
    
    // Participant counts: roundId => count
    mapping(uint256 => uint256) public participantCounts;
    
    // Commitment timestamps: roundId => timestamp
    mapping(uint256 => uint256) public commitTimestamps;

    /// @custom:oz-upgrades-unsafe-allow constructor
    constructor() {
        _disableInitializers();
    }

    function initialize(address admin) public initializer {
        __AccessControl_init();
        
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(ORCHESTRATOR_ROLE, admin);
    }

    /**
     * @dev Commit Merkle root for a round
     */
    function commit(
        uint256 roundId,
        bytes32 merkleRoot,
        uint256 totalParticipants
    ) external onlyRole(ORCHESTRATOR_ROLE) {
        require(merkleRoot != bytes32(0), "Invalid merkle root");
        require(totalParticipants > 0, "No participants");
        require(roundCommitments[roundId] == bytes32(0), "Round already committed");
        
        roundCommitments[roundId] = merkleRoot;
        participantCounts[roundId] = totalParticipants;
        commitTimestamps[roundId] = block.timestamp;
        
        emit RoundCommitted(roundId, merkleRoot, totalParticipants);
    }

    /**
     * @dev Verify a lineup is part of the committed set
     */
    function verifyMembership(
        uint256 roundId,
        bytes32 leafHash,
        bytes32[] calldata merkleProof
    ) external view returns (bool) {
        bytes32 merkleRoot = roundCommitments[roundId];
        if (merkleRoot == bytes32(0)) {
            return false;
        }
        
        return _verifyProof(merkleProof, merkleRoot, leafHash);
    }

    /**
     * @dev Internal function to verify Merkle proof
     */
    function _verifyProof(
        bytes32[] memory proof,
        bytes32 root,
        bytes32 leaf
    ) internal pure returns (bool) {
        bytes32 computedHash = leaf;

        for (uint256 i = 0; i < proof.length; i++) {
            bytes32 proofElement = proof[i];
            if (computedHash <= proofElement) {
                // Hash(current computed hash + current element of the proof)
                computedHash = keccak256(abi.encodePacked(computedHash, proofElement));
            } else {
                // Hash(current element of the proof + current computed hash)
                computedHash = keccak256(abi.encodePacked(proofElement, computedHash));
            }
        }

        // Check if the computed hash (root) is equal to the provided root
        return computedHash == root;
    }

    /**
     * @dev Get commitment info for a round
     */
    function getRoundCommitment(uint256 roundId) external view returns (
        bytes32 merkleRoot,
        uint256 totalParticipants,
        uint256 timestamp
    ) {
        return (
            roundCommitments[roundId],
            participantCounts[roundId],
            commitTimestamps[roundId]
        );
    }

    /**
     * @dev Check if round is committed
     */
    function isRoundCommitted(uint256 roundId) external view returns (bool) {
        return roundCommitments[roundId] != bytes32(0);
    }
}