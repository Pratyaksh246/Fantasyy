// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts-upgradeable/utils/ReentrancyGuardUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/access/AccessControlUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/Initializable.sol";
import "@openzeppelin/contracts-upgradeable/token/ERC1155/ERC1155Upgradeable.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

import "./interfaces/ISettlementRouter.sol";
import "./interfaces/ILosersBasket.sol";

/**
 * @title PayoutEngine  
 * @dev Mint non-transferable rPT tokens and handle redemptions
 */
contract PayoutEngine is 
    Initializable,
    AccessControlUpgradeable,
    ReentrancyGuardUpgradeable,
    ERC1155Upgradeable
{
    using SafeERC20 for IERC20;

    bytes32 public constant ORCHESTRATOR_ROLE = keccak256("ORCHESTRATOR_ROLE");
    bytes32 public constant MANAGER_ROLE = keccak256("MANAGER_ROLE");

    // Events
    event TokensMinted(uint256 indexed roundId, address indexed user, uint256 amount);
    event TokensRedeemed(uint256 indexed roundId, address indexed user, uint256 amount);
    event RedemptionToTokens(uint256 indexed roundId, address indexed user, address[] tokens, uint256[] amounts);
    event RedemptionToUSDC(uint256 indexed roundId, address indexed user, uint256 amount);
    event AutoAllocation(uint256 indexed roundId, address indexed user, uint256 amount);

    struct RedemptionRequest {
        address[] tokens;
        uint256[] amounts;
        uint256[] minAmounts;
    }

    // Round redemption windows: roundId => timestamp
    mapping(uint256 => uint256) public claimDeadlines;
    
    // User balances: roundId => user => amount (in USD)
    mapping(uint256 => mapping(address => uint256)) public redemptionBalances;
    
    // Total issued per round
    mapping(uint256 => uint256) public totalIssued;

    // Contracts
    ISettlementRouter public settlementRouter;
    ILosersBasket public losersBasket;
    IERC20 public usdc;

    modifier beforeDeadline(uint256 roundId) {
        require(block.timestamp <= claimDeadlines[roundId], "Claim window expired");
        _;
    }

    modifier afterDeadline(uint256 roundId) {
        require(block.timestamp > claimDeadlines[roundId], "Claim window still active");
        _;
    }

    /// @custom:oz-upgrades-unsafe-allow constructor
    constructor() {
        _disableInitializers();
    }

    function initialize(
        address admin,
        address _settlementRouter,
        address _losersBasket,
        address _usdc
    ) public initializer {
        __AccessControl_init();
        __ReentrancyGuard_init();
        __ERC1155_init("");
        
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(ORCHESTRATOR_ROLE, admin);
        _grantRole(MANAGER_ROLE, admin);
        
        settlementRouter = ISettlementRouter(_settlementRouter);
        losersBasket = ILosersBasket(_losersBasket);
        usdc = IERC20(_usdc);
    }

    /**
     * @dev Set claim deadline for a round
     */
    function setClaimDeadline(uint256 roundId, uint256 deadline) external onlyRole(MANAGER_ROLE) {
        claimDeadlines[roundId] = deadline;
    }

    /**
     * @dev Mint redemption tokens to winners
     */
    function mint(
        uint256 roundId,
        address user,
        uint256 usdValue
    ) external onlyRole(ORCHESTRATOR_ROLE) {
        require(usdValue > 0, "Value must be positive");
        require(claimDeadlines[roundId] > block.timestamp, "Invalid claim deadline");
        
        redemptionBalances[roundId][user] += usdValue;
        totalIssued[roundId] += usdValue;
        
        // Mint ERC1155 token (token ID = roundId)
        _mint(user, roundId, usdValue, "");
        
        emit TokensMinted(roundId, user, usdValue);
    }

    /**
     * @dev Redeem to specific player tokens
     */
    function redeemToTokens(
        uint256 roundId,
        uint256 redeemAmount,
        address[] calldata tokens,
        uint256[] calldata targetAmounts,
        uint256[] calldata minAmounts
    ) external nonReentrant beforeDeadline(roundId) {
        require(redeemAmount > 0, "Amount must be positive");
        require(tokens.length == targetAmounts.length, "Array length mismatch");
        require(tokens.length == minAmounts.length, "Array length mismatch");
        require(balanceOf(msg.sender, roundId) >= redeemAmount, "Insufficient balance");
        
        // Burn redemption tokens
        _burn(msg.sender, roundId, redeemAmount);
        redemptionBalances[roundId][msg.sender] -= redeemAmount;
        
        // Process redemption through settlement router
        uint256[] memory actualAmounts = settlementRouter.redeemToTokens(
            roundId,
            msg.sender,
            redeemAmount,
            tokens,
            targetAmounts,
            minAmounts
        );
        
        emit TokensRedeemed(roundId, msg.sender, redeemAmount);
        emit RedemptionToTokens(roundId, msg.sender, tokens, actualAmounts);
    }

    /**
     * @dev Redeem to USDC
     */
    function redeemToUSDC(
        uint256 roundId,
        uint256 redeemAmount,
        uint256 minAmount
    ) external nonReentrant beforeDeadline(roundId) {
        require(redeemAmount > 0, "Amount must be positive");
        require(balanceOf(msg.sender, roundId) >= redeemAmount, "Insufficient balance");
        
        // Burn redemption tokens
        _burn(msg.sender, roundId, redeemAmount);
        redemptionBalances[roundId][msg.sender] -= redeemAmount;
        
        // Process redemption through settlement router
        uint256 actualAmount = settlementRouter.redeemToUSDC(
            roundId,
            msg.sender,
            redeemAmount,
            minAmount
        );
        
        emit TokensRedeemed(roundId, msg.sender, redeemAmount);
        emit RedemptionToUSDC(roundId, msg.sender, actualAmount);
    }

    /**
     * @dev Auto-allocate unclaimed tokens to basket mix
     */
    function autoAllocate(
        uint256 roundId,
        address user
    ) external onlyRole(ORCHESTRATOR_ROLE) afterDeadline(roundId) nonReentrant {
        uint256 balance = balanceOf(user, roundId);
        require(balance > 0, "No balance to allocate");
        
        // Burn unclaimed tokens
        _burn(user, roundId, balance);
        redemptionBalances[roundId][user] = 0;
        
        // Auto-allocate through settlement router
        settlementRouter.autoAllocate(roundId, user, balance);
        
        emit AutoAllocation(roundId, user, balance);
    }

    /**
     * @dev Get user's redemption balance
     */
    function getRedemptionBalance(uint256 roundId, address user) external view returns (uint256) {
        return redemptionBalances[roundId][user];
    }

    /**
     * @dev Check if claim window is active
     */
    function isClaimWindowActive(uint256 roundId) external view returns (bool) {
        return block.timestamp <= claimDeadlines[roundId];
    }

    /**
     * @dev Override transfer to make tokens non-transferable
     */
    function safeTransferFrom(
        address from,
        address to,
        uint256 id,
        uint256 amount,
        bytes memory data
    ) public virtual override {
        revert("Non-transferable tokens");
    }

    /**
     * @dev Override batch transfer to make tokens non-transferable
     */
    function safeBatchTransferFrom(
        address from,
        address to,
        uint256[] memory ids,
        uint256[] memory amounts,
        bytes memory data
    ) public virtual override {
        revert("Non-transferable tokens");
    }

    /**
     * @dev Override supportsInterface to resolve conflict between AccessControl and ERC1155
     */
    function supportsInterface(bytes4 interfaceId) public view virtual override(AccessControlUpgradeable, ERC1155Upgradeable) returns (bool) {
        return super.supportsInterface(interfaceId);
    }
}