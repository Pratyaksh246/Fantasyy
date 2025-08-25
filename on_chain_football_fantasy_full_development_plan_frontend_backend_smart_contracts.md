# On‑Chain Football Fantasy — Full Development Plan (Frontend • Backend • Smart Contracts)
**Architecture goal:** Most logic off‑chain for speed + iteration. Minimal, auditable on‑chain primitives for custody, settlement, and proof of fairness.  
**Trading goal:** Normal trades at market price through existing AMM SDK(s). Redemption uses market price with *soft* index bands + instant execution (no TWAP).  
**UX goal:** World‑class, “don’t‑leave” experience with real‑time feedback, delightful micro‑interactions, and pro‑grade analytics.

---

## 0) System Overview
- **Client (Web/PWA + Mobile‑friendly):** React/Next.js, TypeScript, Tailwind + shadcn/ui, Framer Motion, Radix primitives.  
- **API & Orchestration:** FastAPI (Python) + Postgres (Supabase) + Redis.  
- **Workers/Jobs:** Celery (Python) for ingestion, scoring, settlement scheduling; optional Temporal/Prefect for workflows.  
- **On‑Chain:** Minimal contracts: `PortfolioVault`, `ContestCommit`, `PayoutEngine (rPT)`, `LosersBasket`, `SettlementRouter`, `IndexOracle`, `StatsOracle` interfaces.  
- **Quoting/Routes:** AMM SDK adapter(s) (e.g., Uniswap v3/CL, 1inch/0x RFQ, DEX‑specific player‑token SDK).  
- **Data Feeds:** Official football stats provider(s) + backup; price feeds from on‑chain DEX indexers; internal Index Engine for performance price.  
- **Observability:** Prometheus + Grafana, OpenTelemetry traces, Sentry, structured logging.

---

## 1) Frontend — Product & UX Spec
### 1.1 Pages/Flows
1) **Landing / Explore**  
   - Market vs Index for top players (badge: 🟢Cheap / 🔴Rich).  
   - Trending (form streaks), Under‑owned gems (<10% ownership), Upcoming fixtures.  
2) **Build Lineup (1–11 players)**  
   - Player cards with: headshot, team, projected minutes, recent Form, ownership meter, Market & Index price, Basis badge, captain toggle.  
   - Stake input in **credits** with slider + numeric (capital‑weighted); live preview of TeamPts projection.  
   - **All‑in** quick action.  
   - Lock countdown + rules tooltips.  
3) **My Portfolio**  
   - Tokens held (vaulted + wallet), cost basis, PnL, % of team.  
   - One‑tap rotate: Player→USDC, Player→Player (router via AMM SDK).  
4) **Live Match Hub**  
   - Real‑time raw points `R`, effective points `E`, team delta, clean‑sheet risk alerts, captain multiplier display, event ticker.  
5) **Results & Redemption**  
   - rPT balance, claim window timer.  
   - **Redeem to tokens** (picker with Cheap/Rich sorting) or **Redeem to USDC**.  
   - Auto‑allocation banner with preview basket if idle.  
6) **Leagues & Guilds**  
   - Create/join private leagues, pooled entries, internal chat, custom badges.  
7) **Analytics / Scout**  
   - Ownership histograms, top discovery wins, streak tables, player drill‑downs with rolling Z‑scores.  
8) **Account / Wallet**  
   - Connect (Privy or RainbowKit), signature settings, notifications, region/legal gates.

### 1.2 Components & States
- **Player Card:** price chip (Market + Index), Basis pill, ownership meter, form sparkline, captain toggle, stake slider.  
- **Skeletons & Empty States:** shimmering loaders, “No fixtures” playful illustrations, retry affordances.  
- **Toasts & Side Panels:** non‑blocking confirmations; undo for 5s on edits (client only).  
- **Animations:** Framer Motion for list transitions, score bumps on goals, confetti on wins, subtle haptics (if PWA/mobile).  
- **A11y:** keyboard nav, focus rings, ARIA roles, contrast ≥ 4.5:1, reduced motion mode.  
- **Perf budgets:** TTI < 2.0s on 4G, Lighthouse ≥ 90, interaction latency < 100ms, images lazy‑loaded.

### 1.3 Visual Design System
- **Typography:** Inter/Geist (UI), Söhne/Whyte alt; 8‑pt grid; fluid type scale.  
- **Color:** neutral dark base (#0b0d10), electric accent gradient for basis badges; semantic greens/reds for cheap/rich.  
- **Cards:** glassy, 2xl radius, soft shadows; always reserve space to avoid CLS.  
- **Charts:** lightweight (Recharts) for form and ownership.

### 1.4 Frontend Tasks
- [ ] App shell + routing (Next.js, SSR for SEO, edge caching)  
- [ ] Wallet connect (Privy/RainbowKit), EIP‑712 signature helpers  
- [ ] Global state (Zustand/Redux Toolkit), query cache (TanStack Query)  
- [ ] Player directory + search + filters (team, position, price, basis, ownership)  
- [ ] Lineup builder with capital‑weighted stake sliders + captain  
- [ ] Lock state + snapshot banner  
- [ ] Live hub (socket) + event ticker  
- [ ] Portfolio vault view + swaps (via Router API)  
- [ ] Redemption UI (rPT balance, token picker, USDC)  
- [ ] Leagues/Guilds (create, invite, leaderboard)  
- [ ] Scout analytics (ownership hist, Z‑scores, streaks)  
- [ ] Notifications (email/push/Telegram)  
- [ ] Settings, legal, KYC gates (if required)  
- [ ] A/B flags, analytics events (Amplitude/Segment)  
- [ ] Theming, accessibility, perf budget enforcement

---

## 2) Backend — Services & APIs
### 2.1 Microservices (can be one monolith first)
1) **Ingestion Service**  
   - Pulls fixtures, lineups, live events, final stats from primary provider; verifies against backup.  
   - Normalizes into internal schema (players, teams, events).  
2) **Scoring Service**  
   - Computes raw points `R`, ownership `O`, effective points `E` using \(F_{pop}\).  
   - Capital‑weighted team points, user shares, prize pot.  
3) **Index Engine**  
   - Computes Form multipliers (Z, streaks, EMA), popularity pressure, **Index Price**.  
4) **Settlement Orchestrator**  
   - Triggers rPT mint, builds redemption entitlements, manages claim window, talks to Router.  
5) **Router API**  
   - Off‑chain quoting/route selection with AMM SDK(s); produces calldata for `SettlementRouter` on‑chain; supports private RFQ.  
6) **Ownership Snapshotter**  
   - At lock, freezes per‑player ownership `O` and per‑user stake values; computes Merkle tree.  
7) **Anti‑Abuse Service**  
   - Sybil heuristics, duplicate lineup detection, correlated wallets; risk scoring & throttles.  
8) **Notification/Comms**  
   - WebSocket for live events; email/push for major milestones.

### 2.2 API (REST/GraphQL examples)
**Auth & User**  
- `POST /auth/nonce` → EIP‑4361 SIWE  
- `POST /auth/verify` → session JWT  
- `GET /me` → profile, wallets, region flags

**Players & Prices**  
- `GET /players?search=&team=&pos=&sort=`  
- `GET /players/{id}` → { marketPrice, indexPrice, basis, ownership, form, fixtures }

**Lineups**  
- `POST /lineups/draft` → save draft  
- `POST /lineups/commit` → {players:[{id, stakeCredits, captain}], sig}  
- `GET /lineups/{round}/mine`  
- `GET /ownership/{round}` → histograms (after lock)

**Live & Results**  
- `GET /live/{round}` → events feed  
- `GET /results/{round}` → points, shares, prize pot

**Redemption**  
- `GET /redemption/{round}` → rPT balance, window  
- `POST /redemption/claim` → {prefer:[{playerId, usd}], usdc:usd}

**Swaps (Router)**  
- `POST /router/quote` → best route via AMM SDK  
- `POST /router/execute` → returns tx payload for `SettlementRouter`

### 2.3 Data Model (Postgres)
- `users(id, wallet, region, created_at)`  
- `players(id, team_id, pos, meta)`  
- `player_prices(player_id, ts, market_usd, index_usd, basis)`  
- `fixtures(id, kickoff, teams, round_id)`  
- `events(id, fixture_id, ts, type, player_id, payload)`  
- `rounds(id, status LOCKED|LIVE|FINALIZING|CLAIM|CLOSED, lock_ts, claim_end_ts, pot_usd)`  
- `lineups(id, user_id, round_id, captain_player_id, commit_hash, status)`  
- `lineup_slots(lineup_id, player_id, stake_credits)`  
- `ownership(round_id, player_id, ownership_share, total_credits)`  
- `scores(round_id, player_id, R, E)`  
- `team_points(lineup_id, points, share)`  
- `rpt(round_id, user_id, usd_value, claimed, tx_hash)`  
- `basket(round_id, player_id, qty_tokens)`  
- `swaps(id, user_id, ts, from_token, to_token, amount, route, status)`  
- `risk_flags(user_id, round_id, reason, score)`

### 2.4 Jobs / Schedulers
- **T‑60m:** preload fixtures, injuries; cache player projections.  
- **T‑10m:** lineup lock → snapshot ownership, upload Merkle root to chain (`ContestCommit`).  
- **LIVE:** stream events → update `R`.  
- **T+15m post‑final:** finalize stats; compute `E`, shares; mint rPT.  
- **CLAIM window:** process user claims instantly via Router.  
- **T+24h:** auto‑allocate unclaimed rPT to basket mix.

---

## 3) Smart Contracts — Minimal Primitives
> Solidity ^0.8.24, OpenZeppelin libs, Foundry tests, UUPS proxies for upgradability (guarded by timelock).

### 3.1 `PortfolioVault`
- **Purpose:** Custody player ERC‑20 tokens during a round; attribute balances to users; allow post‑round withdraw/swap.  
- **Key:** ERC‑4626‑style accounting per token, or internal mapping `(user, token) → amount`.  
- **Functions:**  
  - `depositFor(token, user, amount)`  
  - `withdrawTo(token, user, amount)`  
  - `transferLocked(token, fromUser, toUser, amount)` (only `PayoutEngine`/`LosersBasket`)  
  - `lock(roundId, user, token, amount)` / `unlock(roundId, user)`  
- **Security:** Reentrancy guards, allowlist tokens, Permit2 support.

### 3.2 `ContestCommit`
- **Purpose:** On lock, store **Merkle root** of all user lineups (off‑chain built).  
- **Why:** Single on‑chain commitment proves the set of lineups; cheap for users.  
- **Functions:** `commit(roundId, merkleRoot)`; `isMember(roundId, leaf, proof)` view.

### 3.3 `PayoutEngine (rPT)`
- **Purpose:** Mint non‑transferable **rPT** (ERC‑1155 per round or ERC‑20 SBT) representing USD value to claim.  
- **Functions:**  
  - `mint(roundId, user, usdValue)` (only orchestrator)  
  - `redeemToTokens(roundId, user, selections[], minOuts[])`  
  - `redeemToUSDC(roundId, user, usdValue, minOut)`  
  - `autoAllocate(roundId, user)`  
- **Hooks:** calls `SettlementRouter` for swaps; pulls from `LosersBasket` then market.  
- **Constraints:** claim window times; non‑transferable.

### 3.4 `LosersBasket`
- **Purpose:** Hold per‑round contributed tokens from losing lineups for netting.  
- **Functions:** `contribute(roundId, token, amount)` (by orchestrator based on off‑chain calc)  
  `draw(roundId, token, amount)` (by `PayoutEngine`).

### 3.5 `SettlementRouter`
- **Purpose:** Execute **instant** swaps using AMM SDK routes; apply soft fees.  
- **Interfaces:** `IAMMAdapter` (pluggable) with `quoteExactIn`, `swapExactIn` (route bytes).  
- **Fees:**  
  - `f_impact` based on pool depth consumed (adapter reports `%depthUsed`).  
  - `f_basis` when |basis| > δ (basis provided by backend oracle via signed message).
- **Private exec:** supports RFQ sign‑and‑settle flows to avoid MEV.

### 3.6 `IndexOracle` (thin)
- **Purpose:** Publish signed messages with `index_price` per player per round; on‑chain used only to validate `f_basis` inputs.  
- **Alt:** fully on‑chain storage if desired.

### 3.7 `StatsOracle` (interface)
- Off‑chain service; optional on‑chain anchoring of finalization hash for auditability.

---

## 4) AMM SDK Integration (Provision)
- **Adapter pattern:**  
```solidity
interface IAMMAdapter {
  function quoteExactIn(address tokenIn, address tokenOut, uint256 amountIn)
    external view returns (uint256 amountOut, uint256 depthBps);
  function swapExactIn(address tokenIn, address tokenOut, uint256 amountIn, uint256 minOut, bytes calldata route)
    external returns (uint256 amountOut);
}
```
- **Implementations:** `UniswapV3Adapter`, `ZeroXAdapter`, `CustomPlayerAMMAdapter`.  
- **Backend Quote Service:** chooses best adapter/route, signs calldata blob passed to `SettlementRouter`.  
- **Config:** per‑token allowlist, per‑venue slippage caps, per‑block notional limits.

---

## 5) Contest Lifecycle (State Machine)
1) **CREATED** → fixtures loaded, UI open.  
2) **LOCKED (T‑10m)** → Ownership snapshot, Merkle root committed on‑chain.  
3) **LIVE** → ingest events, update R; UI live hub.  
4) **FINALIZING (T+15m)** → settle data, compute E, shares, pot.  
5) **CLAIM (24h)** → mint rPT; user claims → tokens/USDC instantly; internal netting first.  
6) **CLOSED** → auto‑allocation of unclaimed; archive.

---

## 6) Anti‑Abuse & Fairness
- **Lock & Snapshot:** immutable proof via Merkle root.  
- **Sybil heuristics:** device fingerprint, wallet clustering (tx graph), lineup similarity checks.  
- **Risk scoring:** throttle claims for flagged users (manual review flow).  
- **Private routing:** reduce MEV; optional per‑block notional cap per player.  
- **Basis/Impact fees:** discourage extreme dislocation hits and pool drains without blocking.

---

## 7) Security, Compliance, and Recovery
- **Audits:** internal + external (top firm) before mainnet.  
- **Key mgmt:** multi‑sig for upgrades; separate signer for oracle messages; hardware‑backed.  
- **Rate limits & WAF:** Cloudflare, token buckets per endpoint.  
- **Data redundancy:** multi‑region Postgres, S3 snapshots.  
- **Kill switches:** pause `PayoutEngine`/`Router` in catastrophic feeds mismatch; graceful refund in USDC.  
- **Versioned rules:** scoring & fee params are versioned with on‑chain hash references; UI shows rule version per round.

---

## 8) Analytics & Growth
- **Product analytics:** Segment/Amplitude events: lineup_create, lock, goal_event, claim_tokens, swap, arb_click, league_create.  
- **Funnel:** Explore → Lineup → Lock → Claim → Rotate.  
- **Cohorts:** contrarian players, captains abusers, basis traders.  
- **A/B:** badges, discovery boosts, captain decay thresholds.  
- **SEO:** static pages for players, teams, fixtures with index price history.

---

## 9) Testing Strategy
- **Unit:** scoring math, ownership penalty, index calc, fee math.  
- **Property‑based:** conservation in netting; no value creation in internal transfers.  
- **Integration:** end‑to‑end round with mock stats + mock AMM.  
- **Chaos:** delayed stats, data disagreement, missing markets.  
- **Load:** 50k concurrent lineup commits; redemption spikes.  
- **Security:** reentrancy, oracle spoof, sandwich attempts via private relays.

---

## 10) Deliverables & Sprints (8–10 weeks v1)
**Sprint 1–2:** Foundations  
- Repo setup (mono‑repo), CI/CD, envs, DB schema, auth, player directory, ingestion MVP.

**Sprint 3–4:** Lineup + Lock  
- Builder UI, ownership snapshotter, ContestCommit, live hub skeleton.

**Sprint 5–6:** Scoring + Index + Settlement  
- Scoring service, index engine, rPT mint, LosersBasket wiring, Router with AMM adapter.

**Sprint 7:** Redemption + Portfolio  
- Claim UI, instant swaps, portfolio vault view, rotate flows, fees & guards.

**Sprint 8:** Leagues + Scout + Polish  
- Guilds, analytics dashboards, notifications, perf & a11y polish, docs.

---

## 11) Environment & DevOps
- **Infra:** Kubernetes (GKE), Postgres (Supabase), Redis (ElastiCache), S3 buckets.  
- **CI/CD:** GitHub Actions → staging → production with canary.  
- **Secrets:** Doppler/Vault; rotation policies.  
- **Telemetry:** OpenTelemetry traces, Prometheus, Grafana, Sentry.

**ENV Vars (sample):**  
```
DATABASE_URL=
REDIS_URL=
STATS_API_KEY=
BACKUP_STATS_API_KEY=
RPC_URL=
CHAIN_ID=
ORACLE_SIGNER_PK=
ROUTER_EXECUTOR_PK=
AMM_SDK_KEYS=...
ALLOWLIST_TOKENS=...
```

---

## 12) What “Done” Looks Like (Acceptance Criteria)
- Users can: connect wallet, buy tokens via AMM, build 1–11 lineup, lock, watch live points, receive rPT, redeem instantly to tokens/USDC, rotate portfolio.  
- Ownership‑adjusted scoring affects results; Market/Index/Basis visible everywhere.  
- Internal netting reduces external swaps; basis/impact fees visible in receipts.  
- Merkle root committed for every round; on‑chain events match backend records.  
- Admin console: round control, data reconciliation, basket audit, fee ledger.

---

## 13) Nice‑to‑Haves (v1.1+)
- **Mobile app wrapper** (Capacitor) with push.  
- **P2P side markets** (team vs team prop bets in credits view).  
- **Social graph:** follow sharp wallets, copy‑rotations with caps.  
- **Creator tools:** community leagues with rev share.

---

### Appendix A — Key Formulas (for Devs)
- Ownership factor: \(F_{pop}(O) = (O_{ref}/(O_{ref}+O))^{\theta}\)  
- Team points: \(\text{TeamPts}_u = \sum_i R_{i,t}\,F_{pop}(O_{i,t})\,(C_{u,i,t}/C_{ref})\)  
- Index price: \(P^{index} = P^{base}\,M_{i,t}\,G_{i,t}\) with EMA Form and popularity pressure  
- Fees: \(f_{impact}=f_0+\gamma\,\%depth\), \(f_{basis}=\min(f_{max},\eta(|basis|-\delta))\)

### Appendix B — Sample TypeScript Types
```ts
type Stake = { playerId: string; stakeCredits: number; captain?: boolean };
interface LineupCommit { roundId: string; stakes: Stake[]; sig: string; }
interface RedemptionRequest { roundId: string; prefer: { playerId: string; usd: number }[]; usdc?: number; }
```

### Appendix C — Example EIP‑712 (Lineup Commit)
```
Domain: name: "FFantasy", version: "1", chainId, verifyingContract: ContestCommit
Types: LineupCommit(staker,address user,uint256 roundId, bytes32 lineupHash, uint256 deadline)
```

---

**This plan keeps the heavy lifting off‑chain, leans on existing AMM liquidity via SDKs for instant rotations, and uses just enough on‑chain surface area to make the game provable, fair, and delightful.**

