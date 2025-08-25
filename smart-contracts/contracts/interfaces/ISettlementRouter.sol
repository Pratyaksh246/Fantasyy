// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

interface ISettlementRouter {
    function redeemToTokens(
        uint256 roundId,
        address user,
        uint256 usdValue,
        address[] calldata tokens,
        uint256[] calldata targetAmounts,
        uint256[] calldata minAmounts
    ) external returns (uint256[] memory actualAmounts);
    
    function redeemToUSDC(
        uint256 roundId,
        address user,
        uint256 usdValue,
        uint256 minAmount
    ) external returns (uint256 actualAmount);
    
    function autoAllocate(
        uint256 roundId,
        address user,
        uint256 usdValue
    ) external;
}