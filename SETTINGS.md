# Simulator settings

Settings shared by all experiments in the paper unless stated otherwise. Config keys refer to `scenarios/configs/co_so.json` (base scenario) and `scenarios/configs/rq1_tohop.json` (L27 design); see `INTERFACE.md` for the full list of keys.

| Component | Setting | Config keys |
|---|---|---|
| Time | 1 step = 1 hour; 240 steps; reward window 24 steps | `steps`, `subsidy_window` |
| Order within a step | background trades, farmers, victims, benign LPs (S3), attacker, arbitrageur, reward payout | — |
| External price | log-normal walk, volatility 0.002/h before the wall; pinned to the middle of the wall tick during the wall phase; 0.01/h after the dump | `vol_pre`, `vol_prep`, `vol_post` |
| Pool | `tick_spacing` = 1; fee 0.01% for RQ1, RQ2 and real-data runs, 0.25% for calibration, RQ3 and the black-box search; 5 nested background positions within ±`bg_band` around the initial price plus a thin full-range tail | `fee`, `bg_band`, `bg_n`, `bg_tail`, `L_bg` |
| Background trades | Poisson number per hour, mean 4; buy or sell with probability 1/2; log-normal size with mean 500 token1 and log-scale standard deviation 0.5 | `bg_rate`, `bg_size`, `bg_sigma` |
| Arbitrageur | at the end of every step except during the dump, swaps the pool to the external price when the relative gap in √P exceeds 1e-12; unlimited inventory (optional budget `arb_budget`) | `arb_budget` |
| Rewards | linear with cap, σ·min{v, Q}, or logarithmic, σ·Q·log2(1 + v/Q), paid on buy volume per window | `subsidy_form`, `sigma`, `Q` |
| Farmers | 3 buy-only farmers, at most Q/24 per hour | `n_farmers` |
| Victims | omniscient: Lemma 4 with V = n·Q_eff, n = 3 plus the attacker's farming accounts; adaptive: V estimated from pool-wide fees over the last 24 steps; position reset every step | `victim_type`, `c_V`, `n_victims`, `victim_delay` |
| Attacker | 60% of the wall at hour 48, 40% at hour 72; full withdrawal at hour 168; dump over 2 steps, stopped by Lemma 5; farming share s in S2; wall width w_A in S3 | `wall_schedule`, `L_A`, `t_0`, `dump_steps`, `attacker_inventory`, `c_A`, `attacker_farm_share`, `w_attacker` |
| L27 design | wall thickness L_A ∈ {2, 4, 8}·10^8; k ∈ {0.64, 0.80, 0.95}; σ ∈ {0.005, 0.01, 0.02}; Q ∈ {12, 24, 48} thousand token1; `bg_band` ∈ {0.15, 0.25, 0.40}; inventory ∈ {15, 25, 40} thousand token0; plus 3 logarithmic-reward scenarios = 30 scenarios | `rq1_tohop.json` |
| Black-box search | 100 trials per scenario, defense and victim type; 60% random and the rest local refinement; wall multiplier μ ∈ [0.25, 4] (log-uniform), withdrawal hour ∈ [96, 216], share built at hour 48 ∈ [0.2, 1], dump steps ∈ {1, 2, 4, 8}, withdrawal slices ∈ {1, 2, 5, 10} | `scenarios/tim_kiem_tan_cong.py` |
| CPMM venue | depth ∈ {1e4, 1e5, 1e6, 1e8} token1; background trade size scaled by {1, 0.3, 0.1} | `san_ngoai`, `scenarios/quet_san_ngoai.py` |
| Robustness victims and attackers | fee rules `cua_so24` (default), `ewma72`, `bo_arb`; mixed population `victim_mix`; penalty-aware victims expecting to hold 24 hours; wall capital cost κ ∈ {0, 0.5%, 1%} of wall capital over its life; hourly re-optimizing attacker | `adaptive_rule`, `victim_mix`, `victim_bao_phat`, `kappa`, `attacker_moi_gio` |
| RQ3 | 12 scenarios with k ∈ {0.10, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.64, 0.80, 0.95}; φ(w) = min{1, (w/w0)^α}, α ∈ {0.5, 1, 1.5, 2, 3}, w0 ∈ {10, 50, 200}; two benign LPs with 1,000 token1 | `phi`, `w_victim`, `lp_lanh_manh`, `scenarios/quet_gd3.py` |
| Seeds | 0–9; 10–19 held out for the black-box search | `--seeds` |
| Statistics | cluster bootstrap over scenarios then seeds, B = 2,000; paired bootstrap for defense effects | `metrics/gd2.py`, `metrics/validate.py` |
