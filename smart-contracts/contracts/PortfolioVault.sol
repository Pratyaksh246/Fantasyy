// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts-upgradeable/utils/ReentrancyGuardUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/access/AccessControlUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/Initializable.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

/**
 * @title PortfolioVault
 * @dev Custody player ERC-20 tokens during rounds with user attribution
 */
contract PortfolioVault is 
    Initializable, 
    AccessControlUpgradeable, 
    ReentrancyGuardUpgradeable 
{
    using SafeERC20 for IERC20;

    bytes32 public constant MANAGER_ROLE = keccak256("MANAGER_ROLE");
    bytes32 public constant PAYOUT_ENGINE_ROLE = keccak256("PAYOUT_ENGINE_ROLE");

    // Events
    event Deposit(address indexed user, address indexed token, uint256 amount);
    event Withdraw(address indexed user, address indexed token, uint256 amount);
    event Lock(uint256 indexed roundId, address indexed user, address indexed token, uint256 amount);
    event Unlock(uint256 indexed roundId, address indexed user);
    event Transfer(address indexed from, address indexed to, address indexed token, uint256 amount);

    // User token balances: user => token => amount
    mapping(address => mapping(address => uint256)) public balances;
    
    // Locked balances for rounds: roundId => user => token => amount
    mapping(uint256 => mapping(address => mapping(address => uint256))) public lockedBalances;
    
    // Round lock status: roundId => user => isLocked
    mapping(uint256 => mapping(address => bool)) public isLocked;
    
    // Allowed tokens
    mapping(address => bool) public allowedTokens;
    
    // Total supply per token for accounting
    mapping(address => uint256) public totalSupply;

    modifier onlyAllowedToken(address token) {
        require(allowedTokens[token], "Token not allowed");
        _;
    }

    modifier notLocked(uint256 roundId, address user) {
        require(!isLocked[roundId][user], "User portfolio is locked");
        _;
    }

    /// @custom:oz-upgrades-unsafe-allow constructor
    constructor() {
        _disableInitializers();
    }

    function initialize(address admin) public initializer {
        __AccessControl_init();
        __ReentrancyGuard_init();
        
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(MANAGER_ROLE, admin);
    }

    /**
     * @dev Add allowed token
     */
    function addAllowedToken(address token) external onlyRole(MANAGER_ROLE) {
        allowedTokens[token] = true;
    }

    /**
     * @dev Remove allowed token
     */
    function removeAllowedToken(address token) external onlyRole(MANAGER_ROLE) {
        allowedTokens[token] = false;
    }

    /**
     * @dev Deposit tokens for a user
     */
    function depositFor(
        address token,
        address user,
        uint256 amount
    ) external onlyAllowedToken(token) nonReentrant {
        require(amount > 0, "Amount must be positive");
        
        IERC20(token).safeTransferFrom(msg.sender, address(this), amount);
        
        balances[user][token] += amount;
        totalSupply[token] += amount;
        
        emit Deposit(user, token, amount);
    }

    /**
     * @dev Withdraw tokens to user
     */
    function withdrawTo(
        address token,
        address user,
        uint256 amount
    ) external onlyAllowedToken(token) nonReentrant {
        require(amount > 0, "Amount must be positive");
        require(balances[user][token] >= amount, "Insufficient balance");
        
        balances[user][token] -= amount;
        totalSupply[token] -= amount;
        
        IERC20(token).safeTransfer(user, amount);
        
        emit Withdraw(user, token, amount);
    }

    /**
     * @dev Lock user's tokens for a round
     */
    function lock(
        uint256 roundId,
        address user,
        address token,
        uint256 amount
    ) external onlyRole(MANAGER_ROLE) onlyAllowedToken(token) {
        require(amount > 0, "Amount must be positive");
        require(balances[user][token] >= amount, "Insufficient balance");
        require(!isLocked[roundId][user], "Already locked");
        
        balances[user][token] -= amount;
        lockedBalances[roundId][user][token] = amount;
        isLocked[roundId][user] = true;
        
        emit Lock(roundId, user, token, amount);
    }

    /**
     * @dev Unlock user's tokens after round completion
     */
    function unlock(uint256 roundId, address user) external onlyRole(MANAGER_ROLE) {
        require(isLocked[roundId][user], "Not locked");
        
        isLocked[roundId][user] = false;
        
        emit Unlock(roundId, user);
    }

    /**
     * @dev Transfer locked tokens between users (for payouts)
     */
    function transferLocked(
        uint256 roundId,
        address from,
        address to,
        address token,
        uint256 amount
    ) external onlyRole(PAYOUT_ENGINE_ROLE) onlyAllowedToken(token) {
        require(amount > 0, "Amount must be positive");
        require(lockedBalances[roundId][from][token] >= amount, "Insufficient locked balance");
        
        lockedBalances[roundId][from][token] -= amount;
        balances[to][token] += amount;
        
        emit Transfer(from, to, token, amount);
    }

    /**
     * @dev Get user's available balance
     */
    function balanceOf(address user, address token) external view returns (uint256) {
        return balances[user][token];
    }

    /**
     * @dev Get user's locked balance for a round
     */
    function lockedBalanceOf(
        uint256 roundId,
        address user,
        address token
    ) external view returns (uint256) {
        return lockedBalances[roundId][user][token];
    }

    /**
     * @dev Check if user is locked for a round
     */
    function isUserLocked(uint256 roundId, address user) external view returns (bool) {
        return isLocked[roundId][user];
    }
}