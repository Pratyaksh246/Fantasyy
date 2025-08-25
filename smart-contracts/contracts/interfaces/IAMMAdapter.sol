// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

interface IAMMAdapter {
    function quoteExactIn(
        address tokenIn,
        address tokenOut,
        uint256 amountIn
    ) external view returns (uint256 amountOut, uint256 depthBps);
    
    function swapExactIn(
        address tokenIn,
        address tokenOut,
        uint256 amountIn,
        uint256 minAmountOut,
        bytes calldata route
    ) external returns (uint256 amountOut);
}