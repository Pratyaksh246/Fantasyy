# UI Design System — On‑Chain Fantasy Football (v1.0)
**Goal:** A world‑class, sticky interface that feels fast, legible, and premium. Dark‑first, finance‑grade polish, with lively micro‑interactions and clarity under pressure (live match flow). Built with **Next.js + Tailwind + shadcn/ui + Framer Motion + lucide-react + Recharts**.

---

## 1) Brand Personality & Principles
- **Confident & clear:** data‑dense but never noisy.  
- **Sport × Markets:** athletic energy + trading discipline.  
- **Trust first:** consistent affordances, predictable motion, auditable states.  
- **Color as meaning:** never purely decorative for status; semantic hues only.  
- **Delight in micro:** subtle motion, haptics (PWA), and celebratory moments on wins.

---

## 2) Color System (Dark‑first)
> Targets WCAG AA contrast. Provide a light theme later; design tokens below include both.

### 2.1 Neutrals (Dark)
- **bg.base** `#0B0D10` (page background)  
- **bg.sunken** `#0F1117` (cards/rows)  
- **bg.raised** `#12151E` (hovered/active surfaces)  
- **line.soft** `rgba(255,255,255,0.06)` (1px borders)  
- **line.bold** `rgba(255,255,255,0.12)`  
- **text.high** `#E6EDF3`  
- **text.med** `#9BA4B5`  
- **text.dim** `#6F7787`

### 2.2 Brand / Accent
- **primary** `#00E6A8` (electric mint)  
- **primary.600** `#00C792` • **700** `#00AA80`  
- **blue** `#4BA3FF`  
- **gradient.brand**: `linear-gradient(135deg, #00E6A8 0%, #4BA3FF 100%)`

### 2.3 Semantics
- **success** `#16C784` • bg `#0E2A22` • border `#194D3D`  
- **warning** `#F59E0B` • bg `#2B210B` • border `#5C4412`  
- **danger** `#EF4444` • bg `#311012` • border `#5E2023`  
- **info** `#60A5FA` • bg `#0E1C30` • border `#1C3660`

### 2.4 Basis Badges
- **cheap**: text `#7CF9C2`, bg `#0E2A22`, border `#1B4F3F`  
- **rich**: text `#FCA5A5`, bg `#2C1213`, border `#5C2428`

### 2.5 Elevation & Shadows
- **elev.1**: `0 1px 0 0 rgba(255,255,255,0.02), 0 6px 24px rgba(0,0,0,0.40)`  
- **elev.2**: `0 1px 0 0 rgba(255,255,255,0.04), 0 10px 32px rgba(0,0,0,0.55)`  
- **glass**: background blur `8px` + overlay `rgba(255,255,255,0.03)`

### 2.6 Light Theme (tokens)
- **bg.base** `#F6F7F9`, **bg.sunken** `#FFFFFF`, **text.high** `#0E1116`, **text.med** `#4B5563`, **text.dim** `#6B7280`, **line.soft** `rgba(17,24,39,0.08)`.

---

## 3) Type System
- **Font families:**  
  - UI: **Inter** (fallback: system-ui) with **tabular numbers** enabled for stats  
  - Headlines (optional flair): **Space Grotesk**  
  - Code/figures: **JetBrains Mono** (tiny use)
- **Weights:** 400/500/600/700 (avoid 800+).  
- **Line-height:** 1.2 for headings, 1.5 for body.

### 3.1 Scale (rem)
- **Display** 48 / 40 / 32  
- **H1** 28 (700)  
- **H2** 24 (600)  
- **H3** 20 (600)  
- **Body** 16 (400/500)  
- **Caption** 13 (500)  
- **Micro** 11 (600, uppercase tracking 0.06em)

### 3.2 Numeric formatting
- Use **tabular-nums** for scores, prices, shares.  
- Always include **units** (CR, USD, %).  
- Colorize deltas: green ↑, red ↓, gray →.

---

## 4) Spacing, Radii, Grid
- **Grid:** 12‑column, max content width 1280px, gutters 24px.  
- **Spacing scale (px):** 4, 8, 12, 16, 20, 24, 28, 32, 40, 48, 56, 64.  
- **Radii:** sm 8, md 12, lg 16, xl 20, **2xl 24** (default cards).  
- **Hit targets:** ≥ 40×40px.

---

## 5) Motion & Feedback
- **Durations:** 120ms (taps), 180ms (hover/expand), 240ms (modal/panel), 320–420ms (page).  
- **Easings:**  
  - Enter: `cubic-bezier(.22,.9,.32,1)`  
  - Exit: `cubic-bezier(.4,0,.2,1)`  
- **Micro‑interactions:**  
  - Goal event: pulse + confetti burst (8–12 particles), 800ms.  
  - Value bump: spring `{mass:0.7, stiffness:220, damping:18}`.  
  - Press states: 2px translate‑y, shadow deepen.

---

## 6) Iconography & Illustration
- **Icons:** **lucide-react** (stroke 1.75). Sizes 16/18/20/24.  
- **Empty states:** minimal 2‑tone spot illustrations in brand gradient.  
- **Avatars:** circular, subtle border `line.soft`, fallback initials with gradient.

---

## 7) Tailwind Theme Tokens (excerpt)
```ts
// tailwind.config.ts
export default {
  darkMode: ['class'],
  theme: {
    extend: {
      colors: {
        bg: { base: '#0B0D10', sunken: '#0F1117', raised: '#12151E' },
        line: { soft: 'rgba(255,255,255,0.06)', bold: 'rgba(255,255,255,0.12)' },
        text: { high: '#E6EDF3', med: '#9BA4B5', dim: '#6F7787' },
        brand: { DEFAULT: '#00E6A8', 600:'#00C792', 700:'#00AA80' },
        blue: '#4BA3FF',
        success: '#16C784', warning: '#F59E0B', danger: '#EF4444', info:'#60A5FA',
        basis: { cheap: '#7CF9C2', rich: '#FCA5A5' }
      },
      borderRadius: { 'xl': '20px', '2xl': '24px' },
      boxShadow: {
        elev1: '0 1px 0 0 rgba(255,255,255,0.02), 0 6px 24px rgba(0,0,0,0.40)',
        elev2: '0 1px 0 0 rgba(255,255,255,0.04), 0 10px 32px rgba(0,0,0,0.55)'
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui'],
        alt: ['Space Grotesk','Inter','system-ui']
      }
    }
  }
}
```

---

## 8) App Shell & Page Layouts
### 8.1 Global Shell
- **Topbar (64px):** left logo, center round status (CREATED/LOCKED/LIVE/CLAIM), right: search, notifications, wallet connect (balance + avatar).  
- **Left Rail (280px):** Explore, Build Lineup, Live Hub, Results & Redemption, Portfolio, Leagues, Scout, Settings. Active item pill with brand gradient hairline.  
- **Content:** 12‑col grid, 24px gutters, sticky sub‑header for context filters.

### 8.2 Explore (Market Overview)
- **Hero strip:** Next round countdown, CTA “Build Lineup”.  
- **Player grid (cards):** sort by Basis (cheap first), Ownership, Form, Price.  
- **Filters:** position tabs, team dropdown, price slider, “<10% owned” toggle.

### 8.3 Build Lineup
- **Two‑pane layout:**  
  - **Left (grid):** Player cards (add/captain).  
  - **Right (drawer 360px):** Selected 1–11 list w/ stake sliders, captain toggle, all‑in button, totals (credits, projected TeamPts), lock CTA.  
- **Lock banner:** sticky bar with rules and T‑10min countdown.

### 8.4 Live Hub
- **Scoreboard:** my TeamPts vs field; rank chip; deltas.  
- **Event ticker:** goals, cards, CS risk alerts.  
- **My players table:** columns: Player, Stake (credits), R, F_pop, **E**, Contribution.  
- **Quick actions:** rotate % exposure (opens swap).

### 8.5 Results & Redemption
- **rPT summary card:** winnings (USD + credits), claim timer, priority bucket label.  
- **Redeem tabs:** **Tokens** (picker with Cheap/Rich sort) • **USDC** (amount input).  
- **Receipt:** shows market price, index, basis, impact/basis fees, basket share.

### 8.6 Portfolio
- **Holdings table:** Token, Qty, Avg Cost, Price, PnL, % Portfolio.  
- **Charts:** donut of allocation; time‑series of equity curve.  
- **Actions:** sell %, buy %, rotate to target.

### 8.7 Scout (Analytics)
- **Low‑ownership heatmap:** form vs ownership scatter; quadrant callouts.  
- **Streak table:** rolling Z‑scores; discovery badges.

---

## 9) Components (spec & states)
### 9.1 Buttons
- **Primary:** brand gradient bg, text.high, radius 16, shadow elev1. Hover: brighten 6%, press: translateY(2px), shadow deepen.  
- **Secondary:** bg.raised + line.soft border; hover bg to `#141824`.  
- **Tertiary (ghost):** transparent, text.med → text.high on hover.  
- **Icon button:** 40×40, circular, subtle border.

### 9.2 Inputs
- **Text/number:** bg.sunken, 1px line.soft, radius 12, focus ring `rgba(0,230,168,0.5)` 2px outside + inner border brighten.  
- **Select/Combobox:** search‑first, virtualized lists, checkmarks, keyboardable.  
- **Slider (stake):**  
  - Track: bg `#1A1F2A`  
  - Fill: brand gradient  
  - Thumb: 16px, glow `rgba(0,230,168,0.35)`  
  - Tooltip: live credits & %; snap to sensible increments.

### 9.3 Cards
- Radius 24 (2xl), elev1, internal padding 16/20.  
- Header: title + micro actions (⋯ menu, favorite).  
- Divider lines using `line.soft`.

### 9.4 Player Card (key spec)
- **Top:** avatar 40px + name + team chip + position pill.  
- **Price row:** Market `$12.34` • Index `$12.10` • **Basis pill** (🟢Cheap −2.0%).  
- **Meters:** Ownership bar (0–100%) with color stop at O_ref; Form sparkline 10 games.  
- **Actions:** + Add (primary small) • Captain toggle (star) • Quick stake presets (25/50/100 credits).  
- **Hover:** lift (shadow), slight scale 1.01, show secondary stats (minutes projections, injury flag).

### 9.5 Tables
- 56px rows, zebra via subtle bg.raise; sticky header; right‑aligned numbers with tabular‑nums.  
- Sorting indicators; multi‑select; compact density toggle.

### 9.6 Badges & Chips
- **Basis:** cheap/rich styles in §2.4.  
- **Status:** CREATED/LOCKED/LIVE/CLAIM pill colors (info/success/warning).  
- **Captain:** star chip with brand ring.

### 9.7 Overlays
- **Modal:** 680px max, elev2, focus trap, ESC close; enter/exit 240ms.  
- **Drawer:** right 360px; snap‑open; backdrop `rgba(0,0,0,0.4)`.

### 9.8 Feedback
- **Toasts:** top‑right; 4s; success/err variants; include action link.  
- **Skeletons:** shimmer gradient on avatar, text rows, charts.  
- **Empty states:** illustration + one primary CTA + secondary doc link.

---

## 10) Charts (Recharts)
- **No heavy grid:** thin grid lines `rgba(255,255,255,0.06)`.  
- **Axes:** small ticks (Caption), `text.med`; rotate labels at mobile.  
- **Colors:** use brand gradient for primary, neutrals for comparison.  
- **Tooltips:** compact, rounded 12, bg.raised, border line.soft; values in tabular‑nums.  
- **Animations:** 240ms ease for enters; spring bump on goal events.

---

## 11) Accessibility & Internationalization
- Minimum contrast 4.5:1 for text; 3:1 for large text & icons.  
- Polyglot strings; RTL‑ready layout mirroring.  
- Full keyboard nav; visible focus ring `#4BA3FF` outer + `#00E6A8` inner.  
- Reduce‑motion media query: disable parallax and large transitions.

---

## 12) Responsive Rules
- **sm (<640):** single‑column; bottom tab bar; lineup drawer becomes full‑screen sheet.  
- **md (641–1024):** two‑column; cards 2‑wide; left rail collapses to icons.  
- **lg (1025–1440):** default layouts.  
- **xl+ (1440+):** increase gutters to 32; denser tables (more columns).

---

## 13) State & Error Patterns
- **Lock states:** disable stake sliders; show “Locked” ribbon.  
- **Network errors:** inline retry, keep user inputs; banner if provider degraded.  
- **Graceful empty:** never dead‑end; provide a primary path forward.

---

## 14) Copy & Microtext
- Use plain language; avoid jargon.  
- Show **units** and **fees** wherever value moves.  
- Micro copy examples:  
  - Basis pill: “Cheap −1.6% vs index”  
  - Redemption: “Includes 0.22% impact fee; 0.05% basis fee (out‑of‑band).”

---

## 15) Component Inventory (build order)
- Buttons (all variants)  
- Inputs (text/number/select/slider)  
- Badge & Pill components (basis, status, captain)  
- Card + PlayerCard  
- Tables + DataToolbar (filters/sort/export)  
- Drawer + Modal + Toast  
- Charts (Sparkline, Area, Donut)  
- App Shell (Topbar, Rail, PageHeader)  
- Live Ticker (virtualized list)  
- Redemption Widget (rPT summary, picker)

---

## 16) Designer‑to‑Dev Handoff
- Tokens as **CSS variables** and Tailwind theme.  
- Figma library mirroring tokens; component variants for all states.  
- Snapshot specs: spacing, radii, focus, motion, and accessibility audits.

---

## 17) Example CSS Variables (root)
```css
:root {
  --bg-base:#0B0D10; --bg-sunken:#0F1117; --bg-raised:#12151E;
  --text-high:#E6EDF3; --text-med:#9BA4B5; --text-dim:#6F7787;
  --line-soft:rgba(255,255,255,0.06); --line-bold:rgba(255,255,255,0.12);
  --brand:#00E6A8; --brand-600:#00C792; --brand-700:#00AA80; --blue:#4BA3FF;
  --success:#16C784; --warning:#F59E0B; --danger:#EF4444; --info:#60A5FA;
}
```

---

## 18) Visual QA Checklist
- Baseline grid alignment (8‑pt / 4‑pt)  
- Contrast checks for every state  
- Tab order & focus ring visibility  
- Loading states for all async actions  
- Zero layout shift on live updates (reserve space)  
- Mobile hit targets ≥ 40px

---

## 19) “Don’t‑Leave” Delight
- Win confetti tuned to score magnitude; collectible badges fly‑in  
- Sound cues (optional) with subtlety; respect mute & reduce‑motion  
- Persistent draft states; instant‑apply filters; undo for destructive actions  
- Seasonal theming: cups/derbies skin the hero strip (color‑safe)

---

**This system gives devs exact tokens, motion, and component blueprints.** Build the primitives (buttons/inputs/cards) first, then PlayerCard, Lineup Drawer, Live Ticker, and Redemption. Keep color/spacing strictly on tokens so future brand evolutions are a one‑file change.

