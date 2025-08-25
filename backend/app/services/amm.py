from typing import Dict, List, Optional, Tuple
from abc import ABC, abstractmethod
import asyncio
import structlog
from web3 import Web3
from eth_account import Account
import json

from app.core.config import settings

logger = structlog.get_logger()


class AMMAdapter(ABC):
    """Abstract base class for AMM adapters"""
    
    @abstractmethod
    async def quote_exact_in(self, token_in: str, token_out: str, amount_in: int) -> Tuple[int, int]:
        """Get quote for exact input swap. Returns (amount_out, depth_bps)"""
        pass
    
    @abstractmethod
    async def swap_exact_in(self, token_in: str, token_out: str, amount_in: int, 
                           min_amount_out: int, route_data: bytes) -> int:
        """Execute exact input swap. Returns actual amount_out"""
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        """Get adapter name"""
        pass


class UniswapV3Adapter(AMMAdapter):
    """Uniswap V3 integration adapter"""
    
    def __init__(self, web3: Web3, router_address: str, factory_address: str):
        self.web3 = web3
        self.router_address = router_address
        self.factory_address = factory_address
        self.name = "Uniswap V3"
    
    async def quote_exact_in(self, token_in: str, token_out: str, amount_in: int) -> Tuple[int, int]:
        """Get Uniswap V3 quote"""
        try:
            # In a real implementation, this would:
            # 1. Query the Uniswap V3 pool for the token pair
            # 2. Calculate the exact output amount considering price impact
            # 3. Determine how much of the pool's liquidity would be used
            
            # Mock implementation for development
            price_impact_bps = 50  # 0.5% price impact
            slippage = 0.005  # 0.5% slippage
            amount_out = int(amount_in * 0.995)  # Mock 0.5% fee
            
            # Calculate depth usage (how much of pool liquidity we're using)
            depth_bps = min(1000, amount_in // 1000)  # Mock calculation
            
            return amount_out, depth_bps
            
        except Exception as e:
            logger.error(f"Uniswap V3 quote error: {e}")
            return 0, 0
    
    async def swap_exact_in(self, token_in: str, token_out: str, amount_in: int, 
                           min_amount_out: int, route_data: bytes) -> int:
        """Execute Uniswap V3 swap"""
        try:
            # In a real implementation, this would:
            # 1. Build the swap transaction
            # 2. Submit to the Uniswap V3 router
            # 3. Wait for confirmation
            # 4. Return actual output amount
            
            logger.info(f"Executing Uniswap V3 swap: {amount_in} {token_in} -> {token_out}")
            
            # Mock successful swap
            actual_amount_out = int(amount_in * 0.995)
            
            if actual_amount_out < min_amount_out:
                raise ValueError("Insufficient output amount")
            
            return actual_amount_out
            
        except Exception as e:
            logger.error(f"Uniswap V3 swap error: {e}")
            raise
    
    def get_name(self) -> str:
        return self.name


class OneInchAdapter(AMMAdapter):
    """1inch aggregator adapter"""
    
    def __init__(self, api_key: str, chain_id: int):
        self.api_key = api_key
        self.chain_id = chain_id
        self.name = "1inch"
        self.base_url = f"https://api.1inch.io/v5.0/{chain_id}"
    
    async def quote_exact_in(self, token_in: str, token_out: str, amount_in: int) -> Tuple[int, int]:
        """Get 1inch aggregator quote"""
        try:
            # In a real implementation, this would make HTTP request to 1inch API
            # Mock implementation
            amount_out = int(amount_in * 0.997)  # Mock better rate than Uniswap
            depth_bps = 30  # Lower impact due to aggregation
            
            return amount_out, depth_bps
            
        except Exception as e:
            logger.error(f"1inch quote error: {e}")
            return 0, 0
    
    async def swap_exact_in(self, token_in: str, token_out: str, amount_in: int, 
                           min_amount_out: int, route_data: bytes) -> int:
        """Execute 1inch aggregated swap"""
        try:
            logger.info(f"Executing 1inch swap: {amount_in} {token_in} -> {token_out}")
            
            # Mock successful aggregated swap
            actual_amount_out = int(amount_in * 0.997)
            
            if actual_amount_out < min_amount_out:
                raise ValueError("Insufficient output amount")
            
            return actual_amount_out
            
        except Exception as e:
            logger.error(f"1inch swap error: {e}")
            raise
    
    def get_name(self) -> str:
        return self.name


class PlayerTokenAMMAdapter(AMMAdapter):
    """Custom adapter for player token AMMs"""
    
    def __init__(self, web3: Web3, amm_addresses: Dict[str, str]):
        self.web3 = web3
        self.amm_addresses = amm_addresses  # player_id -> AMM contract address
        self.name = "Player Token AMM"
    
    async def quote_exact_in(self, token_in: str, token_out: str, amount_in: int) -> Tuple[int, int]:
        """Get quote from player token AMM"""
        try:
            # Check if this is a player token pair
            player_id = self._get_player_id_from_token(token_out)
            if not player_id or player_id not in self.amm_addresses:
                return 0, 9999  # Very high depth to discourage
            
            # Mock specialized player token AMM with better rates
            amount_out = int(amount_in * 0.999)  # Lower fees for player tokens
            depth_bps = 20  # Good liquidity for popular players
            
            return amount_out, depth_bps
            
        except Exception as e:
            logger.error(f"Player AMM quote error: {e}")
            return 0, 0
    
    async def swap_exact_in(self, token_in: str, token_out: str, amount_in: int, 
                           min_amount_out: int, route_data: bytes) -> int:
        """Execute player token AMM swap"""
        try:
            player_id = self._get_player_id_from_token(token_out)
            logger.info(f"Executing Player AMM swap for {player_id}: {amount_in} -> {token_out}")
            
            actual_amount_out = int(amount_in * 0.999)
            
            if actual_amount_out < min_amount_out:
                raise ValueError("Insufficient output amount")
            
            return actual_amount_out
            
        except Exception as e:
            logger.error(f"Player AMM swap error: {e}")
            raise
    
    def _get_player_id_from_token(self, token_address: str) -> Optional[str]:
        """Extract player ID from token address"""
        # This would be implemented based on your token naming/mapping system
        return token_address.lower() if token_address else None
    
    def get_name(self) -> str:
        return self.name


class RoutingEngine:
    """Find optimal routes across multiple AMM adapters"""
    
    def __init__(self):
        self.adapters: List[AMMAdapter] = []
        self.usdc_address = settings.USDC_ADDRESS
    
    def add_adapter(self, adapter: AMMAdapter):
        """Add AMM adapter to routing options"""
        self.adapters.append(adapter)
        logger.info(f"Added AMM adapter: {adapter.get_name()}")
    
    async def get_best_quote(self, token_in: str, token_out: str, amount_in: int) -> Dict:
        """Get best quote across all adapters"""
        best_quote = {
            'adapter': None,
            'amount_out': 0,
            'depth_bps': 9999,
            'price_impact': 1.0,
            'gas_estimate': 150000  # Default gas estimate
        }
        
        quote_tasks = []
        for adapter in self.adapters:
            task = asyncio.create_task(
                self._safe_quote(adapter, token_in, token_out, amount_in)
            )
            quote_tasks.append((adapter, task))
        
        # Wait for all quotes
        for adapter, task in quote_tasks:
            try:
                amount_out, depth_bps = await task
                
                if amount_out > best_quote['amount_out']:
                    price_impact = (amount_in - amount_out) / amount_in if amount_in > 0 else 0
                    
                    best_quote.update({
                        'adapter': adapter,
                        'amount_out': amount_out,
                        'depth_bps': depth_bps,
                        'price_impact': price_impact
                    })
                    
            except Exception as e:
                logger.warning(f"Quote failed for {adapter.get_name()}: {e}")
        
        if best_quote['adapter']:
            logger.info(
                f"Best route: {best_quote['adapter'].get_name()} - "
                f"Output: {best_quote['amount_out']}, Impact: {best_quote['price_impact']:.4f}"
            )
        
        return best_quote
    
    async def execute_swap(self, token_in: str, token_out: str, amount_in: int, 
                          min_amount_out: int, adapter: AMMAdapter, route_data: bytes = b"") -> Dict:
        """Execute swap using specified adapter"""
        try:
            start_time = asyncio.get_event_loop().time()
            
            actual_amount_out = await adapter.swap_exact_in(
                token_in, token_out, amount_in, min_amount_out, route_data
            )
            
            execution_time = asyncio.get_event_loop().time() - start_time
            
            return {
                'success': True,
                'adapter': adapter.get_name(),
                'amount_in': amount_in,
                'amount_out': actual_amount_out,
                'execution_time': execution_time,
                'gas_used': 150000,  # Mock gas usage
                'tx_hash': '0x' + '1234567890abcdef' * 8  # Mock tx hash
            }
            
        except Exception as e:
            logger.error(f"Swap execution failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'adapter': adapter.get_name() if adapter else 'Unknown'
            }
    
    async def _safe_quote(self, adapter: AMMAdapter, token_in: str, token_out: str, amount_in: int) -> Tuple[int, int]:
        """Safely get quote with timeout"""
        try:
            return await asyncio.wait_for(
                adapter.quote_exact_in(token_in, token_out, amount_in),
                timeout=5.0
            )
        except asyncio.TimeoutError:
            logger.warning(f"Quote timeout for {adapter.get_name()}")
            return 0, 9999
        except Exception as e:
            logger.warning(f"Quote error for {adapter.get_name()}: {e}")
            return 0, 9999


class SwapService:
    """High-level swap service coordinating routing and execution"""
    
    def __init__(self):
        self.routing_engine = RoutingEngine()
        self.setup_adapters()
    
    def setup_adapters(self):
        """Initialize and configure AMM adapters"""
        try:
            # Initialize web3 connection
            web3 = Web3(Web3.HTTPProvider(settings.RPC_URL))
            
            # Add Uniswap V3 adapter
            if settings.UNISWAP_V3_ROUTER:
                uniswap_adapter = UniswapV3Adapter(
                    web3=web3,
                    router_address=settings.UNISWAP_V3_ROUTER,
                    factory_address=settings.UNISWAP_V3_FACTORY
                )
                self.routing_engine.add_adapter(uniswap_adapter)
            
            # Add 1inch adapter
            oneinch_adapter = OneInchAdapter(
                api_key=settings.STATS_API_KEY,  # Reusing for demo
                chain_id=settings.CHAIN_ID
            )
            self.routing_engine.add_adapter(oneinch_adapter)
            
            # Add custom player token AMM
            player_amm_adapter = PlayerTokenAMMAdapter(
                web3=web3,
                amm_addresses={}  # Would be populated with actual AMM contracts
            )
            self.routing_engine.add_adapter(player_amm_adapter)
            
            logger.info("AMM adapters initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to setup AMM adapters: {e}")
    
    async def get_swap_quote(self, token_in: str, token_out: str, amount_in: int) -> Dict:
        """Get comprehensive swap quote"""
        quote = await self.routing_engine.get_best_quote(token_in, token_out, amount_in)
        
        if not quote['adapter']:
            return {
                'success': False,
                'error': 'No suitable route found',
                'amount_out': 0
            }
        
        # Calculate fees
        protocol_fee = int(amount_in * settings.PROTOCOL_FEE)
        impact_fee = int(amount_in * settings.IMPACT_FEE_BASE)
        total_fees = protocol_fee + impact_fee
        
        return {
            'success': True,
            'adapter': quote['adapter'].get_name(),
            'amount_in': amount_in,
            'amount_out': quote['amount_out'],
            'price_impact': quote['price_impact'],
            'protocol_fee': protocol_fee,
            'impact_fee': impact_fee,
            'total_fees': total_fees,
            'minimum_received': int(quote['amount_out'] * 0.995),  # 0.5% slippage tolerance
            'gas_estimate': quote['gas_estimate'],
            'expires_in': 30  # 30 seconds
        }
    
    async def execute_swap(self, token_in: str, token_out: str, amount_in: int, 
                          min_amount_out: int, adapter_name: str) -> Dict:
        """Execute swap with specified parameters"""
        # Find the adapter
        adapter = None
        for ada in self.routing_engine.adapters:
            if ada.get_name() == adapter_name:
                adapter = ada
                break
        
        if not adapter:
            return {
                'success': False,
                'error': f'Adapter {adapter_name} not found'
            }
        
        # Execute the swap
        result = await self.routing_engine.execute_swap(
            token_in, token_out, amount_in, min_amount_out, adapter
        )
        
        return result
    
    async def get_supported_tokens(self) -> List[Dict]:
        """Get list of supported tokens across all adapters"""
        # This would query each adapter for supported tokens
        return [
            {
                'address': settings.USDC_ADDRESS,
                'symbol': 'USDC',
                'name': 'USD Coin',
                'decimals': 6
            }
            # Player tokens would be added dynamically
        ]