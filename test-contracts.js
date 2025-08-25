const { ethers } = require('ethers');

async function testContracts() {
    console.log('🧪 Testing Smart Contract Deployment on Base Sepolia\n');
    
    // Connect to Base Sepolia
    const provider = new ethers.providers.JsonRpcProvider('https://sepolia.base.org');
    
    // Contract addresses from deployment
    const addresses = {
        usdc: '0x23C71d1a85c9863dFfa8D13C6B7aD5dAE6A9c665',
        portfolioVault: '0x96413da6d5F981D5f3785054f17313d2C0Afc086',
        contestCommit: '0xDB5485aDB0AF55e763bd09B9df0C516141B34893',
        payoutEngine: '0x2B2b408300bFC83E1858935f82dD9Ec5C353F10c'
    };
    
    console.log('📋 Checking deployed contracts...\n');
    
    for (const [name, address] of Object.entries(addresses)) {
        try {
            const code = await provider.getCode(address);
            const hasCode = code !== '0x';
            
            console.log(`${hasCode ? '✅' : '❌'} ${name}: ${address}`);
            
            if (hasCode) {
                // Get some basic info
                const balance = await provider.getBalance(address);
                console.log(`   ETH Balance: ${ethers.formatEther(balance)} ETH`);
                
                if (name === 'usdc') {
                    // Test USDC contract calls
                    try {
                        const usdcABI = [
                            "function name() view returns (string)",
                            "function symbol() view returns (string)",
                            "function decimals() view returns (uint8)",
                            "function totalSupply() view returns (uint256)"
                        ];
                        const usdc = new ethers.Contract(address, usdcABI, provider);
                        
                        const [name, symbol, decimals, supply] = await Promise.all([
                            usdc.name(),
                            usdc.symbol(), 
                            usdc.decimals(),
                            usdc.totalSupply()
                        ]);
                        
                        console.log(`   Name: ${name}`);
                        console.log(`   Symbol: ${symbol}`);
                        console.log(`   Decimals: ${decimals}`);
                        console.log(`   Total Supply: ${ethers.formatUnits(supply, decimals)}`);
                    } catch (err) {
                        console.log(`   ⚠️  Could not read USDC details: ${err.message}`);
                    }
                }
            }
            console.log('');
        } catch (error) {
            console.log(`❌ ${name}: ${address} - Error: ${error.message}\n`);
        }
    }
    
    console.log('🌐 Base Sepolia Network Info:');
    console.log(`   Chain ID: ${(await provider.getNetwork()).chainId}`);
    console.log(`   Block Number: ${await provider.getBlockNumber()}`);
    console.log('\n🔗 View on BaseScan:');
    
    for (const [name, address] of Object.entries(addresses)) {
        console.log(`   ${name}: https://sepolia.basescan.org/address/${address}`);
    }
}

testContracts().catch(console.error);