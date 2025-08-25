// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts-upgradeable/access/AccessControlUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/Initializable.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

import "./interfaces/ILosersBasket.sol";

/**
 * @title LosersBasket
 * @dev Hold contributed tokens from losing lineups for internal netting
 */
contract LosersBasket is Initializable, AccessControlUpgradeable, ILosersBasket {
    using SafeERC20 for IERC20;

    bytes32 public constant ORCHESTRATOR_ROLE = keccak256("ORCHESTRATOR_ROLE");
    bytes32 public constant ROUTER_ROLE = keccak256("ROUTER_ROLE");

    // Events
    event Contribution(uint256 indexed roundId, address indexed token, uint256 amount);
    event Draw(uint256 indexed roundId, address indexed token, uint256 amount);

    // Round baskets: roundId => token => amount
    mapping(uint256 => mapping(address => uint256)) public basketBalances;
    
    // Round token lists: roundId => token array
    mapping(uint256 => address[]) public roundTokens;
    
    // Round token tracking: roundId => token => exists
    mapping(uint256 => mapping(address => bool)) public tokenExists;
    
    // Round total values: roundId => total USD value
    mapping(uint256 => uint256) public roundTotalValues;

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
     * @dev Contribute tokens to round basket
     */
    function contribute(
        uint256 roundId,
        address token,
        uint256 amount
    ) external override onlyRole(ORCHESTRATOR_ROLE) {
        require(amount > 0, "Amount must be positive");
        
        // Transfer tokens from sender
        IERC20(token).safeTransferFrom(msg.sender, address(this), amount);
        
        // Add to basket
        basketBalances[roundId][token] += amount;
        
        // Track token in round
        if (!tokenExists[roundId][token]) {
            roundTokens[roundId].push(token);
            tokenExists[roundId][token] = true;
        }
        
        emit Contribution(roundId, token, amount);
    }

    /**
     * @dev Draw tokens from basket for redemption
     */
    function draw(
        uint256 roundId,
        address token,
        uint256 amount
    ) external override onlyRole(ROUTER_ROLE) returns (uint256 actualAmount) {
        uint256 available = basketBalances[roundId][token];
        actualAmount = amount > available ? available : amount;
        
        if (actualAmount > 0) {
            basketBalances[roundId][token] -= actualAmount;
            IERC20(token).safeTransfer(msg.sender, actualAmount);
            
            emit Draw(roundId, token, actualAmount);
        }
        
        return actualAmount;
    }

    /**
     * @dev Get basket composition for a round
     */
    function getBasketComposition(uint256 roundId) 
        external view override returns (address[] memory tokens, uint256[] memory amounts) 
    {
        tokens = roundTokens[roundId];
        amounts = new uint256[](tokens.length);
        
        for (uint i = 0; i < tokens.length; i++) {
            amounts[i] = basketBalances[roundId][tokens[i]];
        }
    }

    /**
     * @dev Get total USD value of basket
     */
    function getTotalValue(uint256 roundId) external view override returns (uint256) {
        return roundTotalValues[roundId];
    }

    /**
     * @dev Set total USD value for a round (called by orchestrator)
     */
    function setRoundTotalValue(uint256 roundId, uint256 totalValue) 
        external onlyRole(ORCHESTRATOR_ROLE) 
    {
        roundTotalValues[roundId] = totalValue;
    }

    /**
     * @dev Get balance for specific token in round
     */
    function getBalance(uint256 roundId, address token) external view returns (uint256) {
        return basketBalances[roundId][token];
    }

    /**
     * @dev Get all tokens in a round basket
     */
    function getRoundTokens(uint256 roundId) external view returns (address[] memory) {
        return roundTokens[roundId];
    }

    /**
     * @dev Emergency withdraw (admin only)
     */
    function emergencyWithdraw(
        address token,
        address to,
        uint256 amount
    ) external onlyRole(DEFAULT_ADMIN_ROLE) {
        IERC20(token).safeTransfer(to, amount);
    }
}