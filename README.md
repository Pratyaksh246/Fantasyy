# On-Chain Football Fantasy

A sophisticated on-chain football fantasy platform featuring market-based player trading, ownership-adjusted scoring, and instant settlement with automated market makers.

## Features

- **Market-Based Trading**: Trade player tokens at real market prices through AMM integration
- **Ownership-Adjusted Scoring**: Anti-concentration mechanism that rewards contrarian picks
- **Instant Settlement**: No TWAP delays - instant redemption with internal netting
- **Index Pricing**: Performance-based index pricing with market vs index basis indicators
- **Capital-Weighted Teams**: Fair scoring based on capital at risk, not token count
- **Real-Time Updates**: Live match hub with instant score updates and portfolio tracking

## Architecture

- **Frontend**: Next.js 14, TypeScript, Tailwind CSS, shadcn/ui, Framer Motion
- **Backend**: FastAPI (Python), PostgreSQL, Redis, Celery for background jobs
- **Smart Contracts**: Solidity with minimal on-chain footprint for custody and settlement
- **AMM Integration**: Pluggable adapters for Uniswap V3, 1inch, and custom player token AMMs

## Quick Start

1. **Setup**:
   ```bash
   npm run setup
   ```

2. **Development**:
   ```bash
   npm run dev
   ```

3. **Testing**:
   ```bash
   npm run test
   ```

4. **Build**:
   ```bash
   npm run build
   ```

## Project Structure

```
├── frontend/          # Next.js frontend application
├── backend/           # FastAPI backend services
├── smart-contracts/   # Solidity contracts and deployment scripts
├── docs/             # Documentation and specs
└── scripts/          # Utility scripts and tooling
```

## Core Concepts

### Scoring System
- Raw football points (goals, assists, clean sheets, etc.)
- Ownership penalty for popular players: `F_pop(O) = (O_ref/(O_ref+O))^θ`
- Capital-weighted team points: `TeamPts = Σ R_i × F_pop(O_i) × (C_i/C_ref)`

### Trading & Settlement
- Trade at market prices through DEX integrations
- Winners receive redeemable payout tokens (rPT)
- Internal netting from "Losers' Basket" reduces market impact
- Instant settlement with soft guards (no TWAP delays)

### Anti-Concentration
- Ownership-adjusted effective points penalize herd mentality
- Discovery bonuses for under-owned performers
- Optional captain congestion decay
- Scout quests reward contrarian strategies

## Development

### Prerequisites
- Node.js 18+
- Python 3.9+
- PostgreSQL 14+
- Redis 6+

### Environment Setup
Copy `.env.example` files in each package and configure:
- Database connections
- API keys for football data
- Blockchain RPC endpoints
- AMM SDK configurations

### Smart Contract Deployment
```bash
cd smart-contracts
npm run deploy:local     # Local development
npm run deploy:testnet   # Testnet deployment
npm run deploy:mainnet   # Production deployment
```

## Testing Strategy

- **Unit Tests**: Scoring math, ownership calculations, fee structures
- **Integration Tests**: End-to-end round simulation with mock data
- **Property Tests**: Value conservation in settlements
- **Load Tests**: High-frequency lineup submissions and redemptions
- **Security Tests**: Reentrancy, oracle manipulation, MEV protection

## Security Features

- Multi-sig governance with timelock
- Private execution to reduce MEV
- Rate limiting and sybil protection
- Merkle commitment proofs for lineup integrity
- Emergency pause mechanisms

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Submit a pull request

## License

MIT License - see LICENSE file for details