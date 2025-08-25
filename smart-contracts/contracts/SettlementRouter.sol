// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts-upgradeable/utils/ReentrancyGuardUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/access/AccessControlUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/Initializable.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

import "./interfaces/IAMMAdapter.sol";
import "./interfaces/ILosersBasket.sol";
import "./interfaces/ISettlementRouter.sol";

/**
 * @title SettlementRouter
 * @dev Execute instant swaps with AMM integration and fee handling
 */
contract SettlementRouter is 
    Initializable,
    AccessControlUpgradeable,
    ReentrancyGuardUpgradeable,
    ISettlementRouter
{
    using SafeERC20 for IERC20;

    bytes32 public constant PAYOUT_ENGINE_ROLE = keccak256("PAYOUT_ENGINE_ROLE");
    bytes32 public constant MANAGER_ROLE = keccak256("MANAGER_ROLE");

    // Events
    event SwapExecuted(
        address indexed user,
        address tokenIn,
        address tokenOut,
        uint256 amountIn,
        uint256 amountOut,
        uint256 fee
    );
    
    event FeeCollected(address indexed token, uint256 amount, string feeType);
    
    event AdapterUpdated(address indexed adapter, bool enabled);

    struct FeeConfig {
        uint256 baseFee;        // Base fee in basis points (e.g., 30 = 0.3%)
        uint256 maxFee;         // Maximum fee in basis points
        uint256 impactMultiplier; // Multiplier for impact-based fees
        uint256 basisThreshold;   // Basis threshold for additional fees
    }

    // Configuration
    FeeConfig public feeConfig;
    IERC20 public usdc;
    ILosersBasket public losersBasket;
    
    // AMM Adapters
    mapping(address => bool) public enabledAdapters;
    address[] public adapterList;
    
    // Per-block limits: token => used amount this block
    mapping(address => uint256) public blockUsage;
    mapping(address => uint256) public blockLimit;
    mapping(address => uint256) public lastBlock;
    
    // Fee collection
    mapping(address => uint256) public collectedFees;

    modifier onlyPayoutEngine() {
        require(hasRole(PAYOUT_ENGINE_ROLE, msg.sender), "Not payout engine");
        _;
    }

    modifier withinBlockLimit(address token, uint256 amount) {
        if (block.number != lastBlock[token]) {
            blockUsage[token] = 0;
            lastBlock[token] = block.number;
        }
        require(blockUsage[token] + amount <= blockLimit[token], "Block limit exceeded");
        blockUsage[token] += amount;
        _;
    }

    /// @custom:oz-upgrades-unsafe-allow constructor
    constructor() {
        _disableInitializers();
    }

    function initialize(
        address admin,
        address _usdc,
        address _losersBasket
    ) public initializer {
        __AccessControl_init();
        __ReentrancyGuard_init();
        
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(MANAGER_ROLE, admin);
        
        usdc = IERC20(_usdc);
        losersBasket = ILosersBasket(_losersBasket);
        
        // Default fee configuration
        feeConfig = FeeConfig({
            baseFee: 30,          // 0.3%
            maxFee: 75,           // 0.75%
            impactMultiplier: 200, // 2x multiplier for impact
            basisThreshold: 200   // 2% basis threshold
        });
    }

    /**
     * @dev Update fee configuration
     */
    function updateFeeConfig(FeeConfig calldata newConfig) external onlyRole(MANAGER_ROLE) {
        require(newConfig.baseFee <= 100, "Base fee too high"); // Max 1%
        require(newConfig.maxFee <= 200, "Max fee too high");   // Max 2%
        feeConfig = newConfig;
    }

    /**
     * @dev Add/remove AMM adapter
     */
    function setAdapter(address adapter, bool enabled) external onlyRole(MANAGER_ROLE) {
        if (enabled && !enabledAdapters[adapter]) {
            enabledAdapters[adapter] = true;
            adapterList.push(adapter);
        } else if (!enabled && enabledAdapters[adapter]) {
            enabledAdapters[adapter] = false;
            // Remove from array
            for (uint i = 0; i < adapterList.length; i++) {
                if (adapterList[i] == adapter) {
                    adapterList[i] = adapterList[adapterList.length - 1];
                    adapterList.pop();
                    break;
                }
            }
        }
        
        emit AdapterUpdated(adapter, enabled);
    }

    /**
     * @dev Set per-block notional limit for a token
     */
    function setBlockLimit(address token, uint256 limit) external onlyRole(MANAGER_ROLE) {
        blockLimit[token] = limit;
    }

    /**
     * @dev Redeem to specific tokens with internal netting
     */
    function redeemToTokens(
        uint256 roundId,
        address user,
        uint256 usdValue,
        address[] calldata tokens,
        uint256[] calldata targetAmounts,
        uint256[] calldata minAmounts
    ) external override onlyPayoutEngine nonReentrant returns (uint256[] memory actualAmounts) {
        require(tokens.length == targetAmounts.length, "Length mismatch");
        require(tokens.length == minAmounts.length, "Length mismatch");
        
        actualAmounts = new uint256[](tokens.length);
        
        for (uint i = 0; i < tokens.length; i++) {
            if (targetAmounts[i] == 0) continue;
            
            // Try internal netting first
            uint256 fromBasket = losersBasket.draw(roundId, tokens[i], targetAmounts[i]);
            uint256 remaining = targetAmounts[i] - fromBasket;
            
            if (remaining > 0) {
                // Swap remaining amount on DEX
                uint256 swapped = _swapUSDCToToken(tokens[i], remaining, minAmounts[i]);
                actualAmounts[i] = fromBasket + swapped;
            } else {
                actualAmounts[i] = fromBasket;
            }
            
            // Transfer tokens to user
            IERC20(tokens[i]).safeTransfer(user, actualAmounts[i]);
        }
    }

    /**
     * @dev Redeem to USDC directly
     */
    function redeemToUSDC(
        uint256 roundId,
        address user,
        uint256 usdValue,
        uint256 minAmount
    ) external override onlyPayoutEngine nonReentrant returns (uint256 actualAmount) {
        // Apply fees
        uint256 fee = (usdValue * feeConfig.baseFee) / 10000;
        actualAmount = usdValue - fee;
        
        require(actualAmount >= minAmount, "Insufficient output");
        
        // Transfer USDC to user
        usdc.safeTransfer(user, actualAmount);
        
        // Collect fee
        collectedFees[address(usdc)] += fee;
        emit FeeCollected(address(usdc), fee, "redemption");
    }

    /**
     * @dev Auto-allocate to basket mix
     */
    function autoAllocate(
        uint256 roundId,
        address user,
        uint256 usdValue
    ) external override onlyPayoutEngine nonReentrant {
        // Get basket composition
        (address[] memory tokens, uint256[] memory amounts) = losersBasket.getBasketComposition(roundId);
        
        // Allocate proportionally
        for (uint i = 0; i < tokens.length; i++) {
            if (amounts[i] > 0) {
                uint256 allocatedValue = (usdValue * amounts[i]) / losersBasket.getTotalValue(roundId);
                uint256 tokenAmount = _swapUSDCToToken(tokens[i], allocatedValue, 0);
                IERC20(tokens[i]).safeTransfer(user, tokenAmount);
            }
        }
    }

    /**
     * @dev Internal function to swap USDC to token
     */
    function _swapUSDCToToken(
        address token,
        uint256 usdcAmount,
        uint256 minTokenAmount
    ) internal withinBlockLimit(token, usdcAmount) returns (uint256 tokenAmount) {
        if (usdcAmount == 0) return 0;
        
        // Find best quote from enabled adapters
        uint256 bestQuote = 0;
        address bestAdapter;
        uint256 bestDepthBps;
        
        for (uint i = 0; i < adapterList.length; i++) {
            if (enabledAdapters[adapterList[i]]) {
                try IAMMAdapter(adapterList[i]).quoteExactIn(
                    address(usdc), 
                    token, 
                    usdcAmount
                ) returns (uint256 quote, uint256 depthBps) {
                    if (quote > bestQuote) {
                        bestQuote = quote;
                        bestAdapter = adapterList[i];
                        bestDepthBps = depthBps;
                    }
                } catch {
                    // Skip failed adapter
                }
            }
        }
        
        require(bestAdapter != address(0), "No adapter available");
        require(bestQuote >= minTokenAmount, "Insufficient output");
        
        // Calculate fees
        uint256 impactFee = (bestDepthBps * feeConfig.impactMultiplier) / 10000;
        uint256 totalFee = feeConfig.baseFee + impactFee;
        if (totalFee > feeConfig.maxFee) {
            totalFee = feeConfig.maxFee;
        }
        
        uint256 feeAmount = (usdcAmount * totalFee) / 10000;
        uint256 swapAmount = usdcAmount - feeAmount;
        
        // Execute swap
        usdc.forceApprove(bestAdapter, swapAmount);
        tokenAmount = IAMMAdapter(bestAdapter).swapExactIn(
            address(usdc),
            token,
            swapAmount,
            minTokenAmount,
            ""
        );
        
        // Collect fees
        collectedFees[address(usdc)] += feeAmount;
        
        emit SwapExecuted(msg.sender, address(usdc), token, swapAmount, tokenAmount, feeAmount);
        emit FeeCollected(address(usdc), feeAmount, "impact");
    }

    /**
     * @dev Get best quote from adapters
     */
    function getBestQuote(
        address tokenIn,
        address tokenOut,
        uint256 amountIn
    ) external view returns (uint256 amountOut, address adapter) {
        uint256 bestQuote = 0;
        address bestAdapter;
        
        for (uint i = 0; i < adapterList.length; i++) {
            if (enabledAdapters[adapterList[i]]) {
                try IAMMAdapter(adapterList[i]).quoteExactIn(tokenIn, tokenOut, amountIn) 
                    returns (uint256 quote, uint256) {
                    if (quote > bestQuote) {
                        bestQuote = quote;
                        bestAdapter = adapterList[i];
                    }
                } catch {
                    // Skip failed adapter
                }
            }
        }
        
        return (bestQuote, bestAdapter);
    }

    /**
     * @dev Withdraw collected fees
     */
    function withdrawFees(address token, address to) external onlyRole(MANAGER_ROLE) {
        uint256 amount = collectedFees[token];
        require(amount > 0, "No fees to withdraw");
        
        collectedFees[token] = 0;
        IERC20(token).safeTransfer(to, amount);
    }
}