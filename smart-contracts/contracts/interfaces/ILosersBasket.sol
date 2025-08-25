// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

interface ILosersBasket {
    function contribute(
        uint256 roundId,
        address token,
        uint256 amount
    ) external;
    
    function draw(
        uint256 roundId,
        address token,
        uint256 amount
    ) external returns (uint256 actualAmount);
    
    function getBasketComposition(uint256 roundId) 
        external view returns (address[] memory tokens, uint256[] memory amounts);
    
    function getTotalValue(uint256 roundId) external view returns (uint256);
}