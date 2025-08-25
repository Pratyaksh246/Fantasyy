import { ethers, upgrades } from "hardhat";

async function main() {
  const [deployer] = await ethers.getSigners();
  console.log("Deploying contracts with account:", deployer.address);
  console.log("Account balance:", (await deployer.provider.getBalance(deployer.address)).toString());

  // Deploy USDC mock for testing
  const MockUSDC = await ethers.getContractFactory("MockERC20");
  const usdc = await MockUSDC.deploy("USD Coin", "USDC", 6);
  await usdc.waitForDeployment();
  console.log("Mock USDC deployed to:", await usdc.getAddress());

  // Deploy PortfolioVault
  const PortfolioVault = await ethers.getContractFactory("PortfolioVault");
  const portfolioVault = await upgrades.deployProxy(
    PortfolioVault,
    [deployer.address],
    { initializer: "initialize" }
  );
  await portfolioVault.waitForDeployment();
  console.log("PortfolioVault deployed to:", await portfolioVault.getAddress());

  // Deploy ContestCommit
  const ContestCommit = await ethers.getContractFactory("ContestCommit");
  const contestCommit = await upgrades.deployProxy(
    ContestCommit,
    [deployer.address],
    { initializer: "initialize" }
  );
  await contestCommit.waitForDeployment();
  console.log("ContestCommit deployed to:", await contestCommit.getAddress());

  // Deploy LosersBasket
  const LosersBasket = await ethers.getContractFactory("LosersBasket");
  const losersBasket = await upgrades.deployProxy(
    LosersBasket,
    [deployer.address],
    { initializer: "initialize" }
  );
  await losersBasket.waitForDeployment();
  console.log("LosersBasket deployed to:", await losersBasket.getAddress());

  // Deploy SettlementRouter
  const SettlementRouter = await ethers.getContractFactory("SettlementRouter");
  const settlementRouter = await upgrades.deployProxy(
    SettlementRouter,
    [
      deployer.address,
      await usdc.getAddress(),
      await losersBasket.getAddress()
    ],
    { initializer: "initialize" }
  );
  await settlementRouter.waitForDeployment();
  console.log("SettlementRouter deployed to:", await settlementRouter.getAddress());

  // Deploy PayoutEngine
  const PayoutEngine = await ethers.getContractFactory("PayoutEngine");
  const payoutEngine = await upgrades.deployProxy(
    PayoutEngine,
    [
      deployer.address,
      await settlementRouter.getAddress(),
      await losersBasket.getAddress(),
      await usdc.getAddress()
    ],
    { initializer: "initialize" }
  );
  await payoutEngine.waitForDeployment();
  console.log("PayoutEngine deployed to:", await payoutEngine.getAddress());

  // Setup roles
  console.log("\nSetting up roles...");
  
  // Grant roles to PayoutEngine
  const PAYOUT_ENGINE_ROLE = await portfolioVault.PAYOUT_ENGINE_ROLE();
  await portfolioVault.grantRole(PAYOUT_ENGINE_ROLE, await payoutEngine.getAddress());
  console.log("Granted PAYOUT_ENGINE_ROLE to PayoutEngine on PortfolioVault");

  // Grant roles to SettlementRouter
  const ROUTER_ROLE = await losersBasket.ROUTER_ROLE();
  await losersBasket.grantRole(ROUTER_ROLE, await settlementRouter.getAddress());
  console.log("Granted ROUTER_ROLE to SettlementRouter on LosersBasket");

  // Grant roles to PayoutEngine on SettlementRouter
  const PAYOUT_ENGINE_ROLE_ROUTER = await settlementRouter.PAYOUT_ENGINE_ROLE();
  await settlementRouter.grantRole(PAYOUT_ENGINE_ROLE_ROUTER, await payoutEngine.getAddress());
  console.log("Granted PAYOUT_ENGINE_ROLE to PayoutEngine on SettlementRouter");

  // Allow USDC in PortfolioVault
  await portfolioVault.addAllowedToken(await usdc.getAddress());
  console.log("Added USDC as allowed token");

  console.log("\n=== Deployment Summary ===");
  console.log("USDC:", await usdc.getAddress());
  console.log("PortfolioVault:", await portfolioVault.getAddress());
  console.log("ContestCommit:", await contestCommit.getAddress());
  console.log("LosersBasket:", await losersBasket.getAddress());
  console.log("SettlementRouter:", await settlementRouter.getAddress());
  console.log("PayoutEngine:", await payoutEngine.getAddress());
  
  // Save addresses to file
  const addresses = {
    usdc: await usdc.getAddress(),
    portfolioVault: await portfolioVault.getAddress(),
    contestCommit: await contestCommit.getAddress(),
    losersBasket: await losersBasket.getAddress(),
    settlementRouter: await settlementRouter.getAddress(),
    payoutEngine: await payoutEngine.getAddress(),
    deployer: deployer.address,
    network: (await ethers.provider.getNetwork()).name,
    chainId: (await ethers.provider.getNetwork()).chainId.toString(),
  };

  const fs = require('fs');
  fs.writeFileSync(
    './deployments.json',
    JSON.stringify(addresses, null, 2)
  );
  console.log("\nAddresses saved to deployments.json");
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error);
    process.exit(1);
  });