# On‑Chain Football Fantasy — v1.0 Spec
**Mode:** Market price for normal trades • Index‑anchored redemption **bands** (no TWAP) • Instant rotations enabled  
**Units:** USDC + Player Tokens on‑chain. “Credits” are **display‑only** in UI (e.g., 1 credit = $0.10).  
**Outcome:** Winners redeem round payouts into **any player tokens or USDC**, while anti‑concentration and performance indexing keep the meta skillful and diverse.

---

## 1) Scoring Mechanism
### 1.1 Raw Football Actions → Points (per player \(i\), round \(t\))
Baseline (adapt to league rules; defaults below are FPL‑like):

**Minutes**  
• 1–59 mins: +1  
• ≥60 mins: +2

**Attacking**  
• Goal (FWD): +4  
• Goal (MID): +5  
• Goal (DEF): +6  
• Assist (all): +3  
• Penalty won: +2 (if not the taker)  
• Penalty missed: −2  
• Shot on target (optional micro‑stat): +0.5

**Defending**  
• Clean sheet (GK/DEF ≥60’): +4  
• Every 2 goals conceded (GK/DEF): −1  
• Save (GK): +1 per 3 saves  
• Penalty save (GK): +5

**Discipline**  
• Yellow: −1  
• Red: −3  
• Own goal: −2

> Extendable: key passes, tackles, interceptions, xG/xA
deltas, MOTM, etc., with conservative weights to avoid stat‑padding.

### 1.2 Ownership‑Adjusted Effective Points (anti‑concentration inside scoring)
Let:  
• \(R_{i,t}\) = sum of raw points above.  
• \(O_{i,t}\) = **ownership share** in this round (credits staked on player \(i\) ÷ total credits staked across all players). Snapshot is taken at lineup lock.  
• Popularity factor (smooth penalty):
\[
F_{\text{pop}}(O) = \left(\frac{O_{\text{ref}}}{O_{\text{ref}} + O}\right)^{\theta}\,,\quad O_{\text{ref}}\in[10\%,15\%],\; \theta\in[1.2,1.8]
\]

**Effective points:**  
\[ E_{i,t} = R_{i,t}\times F_{\text{pop}}(O_{i,t}) \]

> Optional “Discovery Boost”: If \(O_{i,t} < O_{\text{disc}}\) (e.g., 8%) **and** player finishes top‑5 by position, add +\(b\%\) to \(E_{i,t}\) (one‑time for this round).

### 1.3 Capital‑Weighted Team Points (price‑neutral fairness)
Players have different token prices; scoring should scale with **capital at risk**, not raw token count.

• Let UI “credits” convert 10 credits = $1 (configurable).  
• \(C_{u,i,t}\) = **credits staked** by user \(u\) on player \(i\) at **lock** (derived from tokens × market price at lock).  
• \(C_{\text{ref}}\) = reference credits per player (default **100 credits** = $10).  

**User’s contribution from player \(i\):**  
\[ P_{u,i,t} = E_{i,t} \times \frac{C_{u,i,t}}{C_{\text{ref}}} \]

**Total team points:**  
\[ \text{TeamPts}_u = \sum_{i\in \text{user’s 1–11}} P_{u,i,t} \]

> Intuition: doubling capital on a player doubles your contribution; points per dollar are consistent across players regardless of token price.

---

## 2) Credits (UI/UX only)
• **Display only.** No on‑chain credit token. 1 credit = $0.10 (configurable).  
• Portfolio build shows **player prices and stakes in credits**, while the transaction executes USDC↔player swaps on DEX.  
• Leaderboards, entries, and payouts are displayed in credits for readability (and can be toggled to fiat).

---

## 3) Payout Structure — Distribution & Settlement (No‑TWAP, Instant)
### 3.1 Round Pot & Shares
• **Prize Pot (credits)** = sum of all entries for the round (less protocol fee).  
• User’s share: \( S_u = \text{TeamPts}_u / \sum_v \text{TeamPts}_v \).  
• **Winnings (USD)** = \( S_u \times \text{Prize Pot (USD)} \).

### 3.2 rPT (Round Payout Token)
• Mint **non‑transferable rPT** to each winner equal to their USD winnings (internally also shown as credits).  
• rPT is redeemable for **24h** (configurable). If unclaimed, auto‑allocation applies.

### 3.3 Redemption Choices (Instant)
**A) Take Player Tokens**  
• User selects any players. Router first **internally nets** against the **Losers’ Basket** inventory; residual is **instantly swapped** on DEX (best route / private RFQ).  

**B) Take USDC**  
• rPT burns for USDC at best on‑chain quotes, respecting slippage limits.

**Auto‑allocation fallback:** If user takes no action in window, they receive a **pro‑rata basket** of tokens most used by losers this round (priced at time of auto‑allocation).

---

## 4) Swap Options — Tokens ↔ USDC ↔ Other Tokens
• **Anytime (outside locked lineups):** users can rotate **player→USDC** or **player→player** via the Router using DEX liquidity.
• **During redemption:** rPT → chosen players or USDC in one click; **no TWAP**, instant fills, private execution when available.

Guards (see §10) ensure fills are sane without imposing delays.

---

## 5) How Users Receive Tokens From Other Players (Losers → Winners)
**Losers’ Basket:** At result finalization, each losing lineup contributes a small **pro‑rata share** of the tokens they used into a per‑round basket (contract controlled).  
**Internal Netting:** When winners claim player tokens, the Router **first draws from the Basket** for those tickers, reducing market impact and gas; remaining notional (if any) is swapped on DEX instantly.  
**Accounting:** Basket contributions are proportional to loser’s stake on each player at lock.

---

## 6) Index Pricing (Performance × Popularity) vs. Market
Your platform publishes a **Performance Index Price** per player after each round, used for UX and risk guards—but **market price (DEX)** drives executions except for soft fees.

### 6.1 Form Multiplier (match → index)
Per player \(i\):
1) **Z‑score** within position (rolling \(W\) matches, e.g., 8–10):  
\( Z_{i,t} = (R_{i,t} - \mu_{pos,t}) / \sigma_{pos,t} \)
2) **Streak** of consecutive above‑median performances:  
\( \text{Streak}_{i,t} \in [0,3] \)
3) **Bounded Form:**  
\( \text{Form}_{i,t} = \text{clip}(1 + \alpha Z_{i,t} + \beta\,\text{Streak}_{i,t},\;0.7,\;1.4) \)  
4) **EMA smoothing:**  
\( M_{i,t} = (1-\lambda) M_{i,t-1} + \lambda\,\text{Form}_{i,t} \)

### 6.2 Popularity Pressure (slow, gentle)
\( G_{i,t} = \text{clip}(1 - \kappa (O_{i,t} - O_{target}),\;0.85,\;1.15) \)

### 6.3 Index Price
\( P^{index}_{i,t} = P^{base}_i \times M_{i,t} \times G_{i,t} \)

**UI shows:** Market Price (DEX), Index Price, and **Basis** = (Market − Index)/Index with badge (🟢 cheap / 🔴 rich).  
**Executions:** Use **market price**; index only informs small, **soft fees** when out of band (see §10.2).

---

## 7) Anti‑Concentration (Core)
• Ownership‑adjusted scoring \(F_{pop}\) in §1.2 already penalizes herd picks.  
• **Captain Congestion Decay (optional):** if a player is captain for >\(C_{cap}\)% of lineups (e.g., 25%), captain multiplier decays from 2.0× → 1.6× via a smooth curve.

---

## 8) Team Size & Weighting (1 to 11 Players)
• Users select **1–11 players** per lineup; all‑in on one player is allowed.  
• **Weighting basis:** **credits staked at lock** per player (derived from tokens × market price).  
• Team points scale linearly with stake via \(C_{u,i,t}/C_{ref}\) in §1.3.

> Alternative (not recommended): raw token‑count weighting can bias toward low price tokens. Capital‑weighted scoring avoids this.

---

## 9) Anti‑Herding Instruments (Auxiliary)
Use any subset in addition to §1.2:
1) **Popularity Funding:** periodic tiny funding where over‑owned players pay credits to under‑owned holders, proportional to \(O_{i,t} - O_{target}\).  
2) **Scout Quests:** bonus credits/SP for finishing ≥top‑25% with ≥2 players under 10% ownership.  
3) **Concavity on stake (soft):** score contribution \(\propto \sqrt{\text{stake}}\) to reduce pure YOLO edge (keep optional; default off).  
4) **Fixture & fatigue tags:** UI flags back‑to‑back fixtures or travel to surface contrarian edges without changing math.

---

## 10) Abuse & Fairness Guards (No‑TWAP)
1) **Lock & Snapshot:** lineups lock 10 min pre‑kickoff; capture \(O_{i,t}\) and stake values.  
2) **Stats Finalization:** settle 15 min after official stats post; allow correction window for obvious data errors.  
3) **Private Execution / RFQ:** submit swaps via private relays or intent solvers to reduce MEV; still instant UX.  
4) **Impact‑based Dynamic Fee:**  
\( f_{impact} = f_0 + \gamma \cdot \%\text{depthUsed} \)  
(e.g., eating 10% of pool depth adds +40–60 bps).  
5) **Out‑of‑Band Basis Fee (soft guard):** if |basis| > δ, add  
\( f_{basis} = \min(f_{max},\; \eta\cdot(|\text{basis}|-\delta)) \).  
No block; just slightly pricier to trade extreme dislocations.  
6) **Per‑block Notional Cap (soft):** limit protocol‑routed net notional per player per block (e.g., ≤15% visible depth); overflow reverts with a retry‑next‑block hint.  
7) **Commit–Reveal (light):** winners optionally commit selections; router reveals & settles within the same claim window to curb copycatting.  
8) **Cooldown on Auto‑Allocated Tokens:** 30–60 min before immediate sell to prevent cascade dumps from AFK winners.  
9) **Sybil / Wash‑play flags:** heuristics on correlated wallets, mirrored lineups, or circular rotations; throttle rewards pending review.

---

## 11) Parameters (v1 Defaults)
**Scoring:**  
• \(O_{ref}=15\%\), \(\theta=1.4\)  
• \(C_{ref}=100\) credits ($10)  

**Index:**  
• Window \(W=10\) matches; \(\alpha=0.08\), \(\beta=0.05\), \(\lambda=0.30\)  
• Popularity target \(O_{target}=15\%\); \(\kappa=0.4\); bounds [0.85, 1.15]

**Guards:**  
• Basis band δ: 1–2% (deep), 3–5% (mid), 6–10% (illiquid)  
• \(f_0=0.30\%\); \(f_{max}=0.75\%\); \(\gamma\) s.t. 10% depth ⇒ +0.4–0.6%  
• Keeper rebate: 2–5 bps when moving price back inside δ  
• Claim window: 24h; priority buckets for top 1%, 5%, 20%, rest

---

## 12) Fee Structure
**Protocol game fee:** **0.30%** of the **round’s total staked notional** (the prize pot), taken **before** payout.  
**Execution fees:** dynamic **impact fee** and **basis fee** (when applicable). Split: % to LP rebates/keepers, % to protocol treasury.  
**Secondary swaps (outside redemption):** standard DEX fees + any Router impact fee if using private liquidity.

---

## 13) UX That Drives Daily Engagement
1) **Market vs Index cards:** show both prices + Basis badge (🟢 cheap / 🔴 rich) and an “Arb This” button during redemption.  
2) **Rotation Wizard:** after results, suggest swaps from “rich→cheap” and “over‑owned→under‑owned,” pre‑filled with the user’s rPT or tokens.  
3) **Ownership Meter:** per player: current \(O_{i,t}\), projected \(F_{pop}\) impact, and captain congestion warning.  
4) **Scout Tab:** low‑ownership, high‑Form picks (top Z‑scores under 10% O).  
5) **Live Match Hub:** real‑time raw points (\(R\)), effective points (\(E\)), and portfolio delta; push alerts for goals, clean sheet risks, cards.  
6) **Leagues & Guilds:** pooled entries with internal splits, chat, and side‑quests.  
7) **Badges & Seasons:** XP tiers for contrarian wins, streaked top‑25% finishes, clean‑sheet parlays, etc. Non‑financial rewards to broaden appeal.  
8) **Calendar & Fixtures:** highlight congested schedules, travel, and injuries directly on player cards.  
9) **One‑tap Hedging:** quick sell % of a player or buy a counter pick when volatility spikes.  
10) **Post‑Round Highlights:** who moved the basis the most, biggest discovery wins, captain over‑crowding recap.

---

## 14) Smart‑Contract Modules (minimal viable set)
- **ContestManager**: create rounds, accept entries, lock lineups, snapshot ownership & stakes, read stats, compute shares.
- **StatsOracle**: posts raw per‑match stats → computes \(R_{i,t}\); robust to revisions.
- **IndexOracle**: posts \(P^{index}_{i,t}\) (Form + Popularity pressure parameters).  
- **PayoutEngine**: mints rPT per user (USD value of winnings), manages claim window, auto‑allocation.  
- **LosersBasket**: collects per‑round token contributions from losing lineups.  
- **SettlementRouter**: internal netting; instant swaps via private RFQ/aggregators; applies **impact fee** and **basis fee**; enforces per‑block notional caps.

---

## 15) Data & Integrity
- **Official data sources** (league‑licensed or reputable) with multi‑source reconciliation to prevent manipulation.  
- **Finalization policy** with explicit error codes for manual overrides on obvious stat anomalies.  
- **Audit & transparency:** publish per‑round ownership histograms, index inputs (Form/Popularity), and fee revenues.

---

## 16) Walkthrough Example (abridged)
1) User deposits $100 → UI shows 1,000 credits.  
2) Picks 5 players, stakes 200 credits each (derived from current DEX prices).  
3) Lock. Post‑match, their \(\text{TeamPts}_u\) = 1,480; global total = 20,000 ⇒ share 7.4%.  
4) Prize pot = $98,000 (after 0.3% fee). Winnings = $7,252 in rPT.  
5) User redeems instantly: 60% into two “cheap vs index” defenders, 40% USDC. Router first nets against Losers’ Basket, then fills remainder on DEX (private).  
6) UI shows new holdings; badges awarded for contrarian success.

---

### Notes & Options
- If you later want stricter parity, add per‑player Vaults quoting around the index; today we rely on market price and **soft** guards only.  
- Credits can be resurrected on‑chain in future if you need transferable loyalty/credit economies; for v1 they’re strictly UI.

---

**End of Spec v1.0**

