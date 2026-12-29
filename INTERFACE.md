# INTERFACE — contract between layers

The simulator has three layers: the **engine** (`engine/`) holds pool state; **agents and the runner** (`agents/`, `defenses/`, `scenarios/`) generate events; **metrics** (`metrics/`) read only the event log and never call the engine.

## 1. Conventions

| Item | Convention |
|---|---|
| token0 = `x` | the alpha token (the one dumped) |
| token1 = `y` | the quote token (USDT); all money values are in token1 |
| Price | `P` = token1 per token0; `z = √P`; `P(i) = 1.0001^i` |
| Tick | integer; `tick_spacing` defaults to 1 |
| Fee | `fee` is a rate (e.g. `0.0001`), charged on the input token and accrued to LPs through `feeGrowth` |
| Time | integer steps `t = 0, 1, 2, …`; 1 step = 1 hour; order within a step is given by column `seq` |
| Numbers | the interface uses `float`; the default engine `int_nhanh` (`engine/pool_int.py`) computes in Q64.96 integers, `engine: "float"` in the config selects `engine/pool.py` |
| Owner | `"<role>:<n>"`: `attacker:0`, `victim:k`, `farmer:k`, `bg:k` (background trades), `arb:0`, `lp:k` (benign LP), `platform` |
| Token signs | in the log, positive = into the pool, negative = out of the pool |

## 2. Engine — `engine/pool.py`

```python
class Pool:
    def __init__(self, fee, sqrt_price, tick_spacing=1, fee_weight=None, phat_rut_som=None): ...
    fee: float; sqrt_price: float; tick: int; liquidity: float   # L_active
    t: int                                                        # set by the runner every step

    def mint(owner, tick_lower, tick_upper, liquidity) -> (position_id, amount0, amount1)
    def burn(position_id, liquidity=None) -> (amount0, amount1)        # fees not included
    def collect(position_id) -> (fee0, fee1)
    def swap(owner, zero_for_one, amount_in=None, sqrt_price_limit=None) -> SwapResult   # cross-tick
    def quote_swap(zero_for_one, amount_in=None, sqrt_price_limit=None) -> SwapResult    # no state change
    def position_amounts(position_id) -> (x, y)
    def fees_owed(position_id) -> (fee0, fee1)
    def fee_balances() -> list[dict]                                   # pending fees, including withheld part
    def positions(owner=None) -> list[Position]
    def liquidity_at(tick) -> float
```

- `fee_weight`: a function `φ(w)`; fees in a tick are shared by `L_i·φ(w_i) / Σ L_j·φ(w_j)`. `None` = pro-rata as in v3.
- `phat_rut_som`: early-withdrawal penalty window (steps). Burning a position held for `τ` < window forfeits `(1 − τ/window)` of its pending fees, which go to the active liquidity (a `donate` row). `τ` counts from the mint of each position.
- `swap` stops when `amount_in` is used up, `sqrt_price_limit` is reached, or liquidity runs out.
- Every state-changing call writes one row to `pool.log`.

## 3. Agents and runner

```python
class Agent(Protocol):
    owner: str
    def act(self, t: int, pool: Pool, market: Market) -> None: ...

class Market(Protocol):
    def external_price(self, t: int) -> float: ...     # P_e(t), token1/token0

def run(config: dict, seed: int) -> EventLog            # scenarios/run.py
def run_frame(config: dict, seed: int) -> pd.DataFrame  # meta in df.attrs["meta"]
```

**Order within a step:** set `pool.t` → background trades → farmers (including the attacker's farming accounts, if any) → victims → benign LPs → attacker → arbitrageur (idle during the dump) → at the end of a reward window: the platform fixes and pays rewards, with clawback if enabled → dynamic cap reads the active-tick liquidity → `step` row.

**Randomness:** root `SeedSequence([seed, crc32(scenario_id)])`, split into two streams: background trades and external price. Agents are deterministic. All random draws depend only on (scenario, seed), not on the defense or victim type, so runs with and without a defense form a counterfactual pair.

**Agents:**
- Farmers only buy; each step a farmer picks `v` (token1) to maximize `U(v) = Δreward(v) − [v − P_e·x(v)]`, with `x(v)` from `quote_swap` on the live pool.
- The arbitrageur `arb:0` moves the pool price to `P_e` at the end of each step; optional `arb_budget` caps the total token1 it spends buying.
- The omniscient victim applies Lemma 4 with `V = (n_farmers + m)·Q_eff` (m = attacker farming accounts); the adaptive victim estimates `V̂` from pool-wide fees over the previous 24 steps.
- The attacker builds the wall by `wall_schedule`, withdraws it at `t_0`, dumps over `dump_steps` steps and stops by Lemma 5.

**Main config keys** (JSON in `scenarios/configs/`): `fee`, `sigma`, `Q`, `subsidy_form` (`linear` | `log`), `subsidy_window`, `steps`, `n_farmers`, `L_bg`, `bg_band`, `bg_n`, `bg_tail`, `bg_rate`, `bg_size`, `vol_pre`, `vol_post`, `wall_schedule`, `L_A`, `w_attacker`, `t_0`, `dump_steps`, `attacker_inventory`, `c_A`, `n_victims`, `victim_type` (`omniscient` | `adaptive`), `w_victim`, `c_V`, `defense`.
Optional: `attacker_farm_share`, `phi` (`{"alpha", "w0"}`), `c_V_von`, `lp_lanh_manh`, `victim_rui_ro`, `tuong_von_co_dinh`, `san_ngoai` (`{"do_sau", "vol_prep"}`: finite-depth constant-product venue instead of the pinned price), `arb_budget`.

Robustness options (all off by default; the event log is bit-identical when they are off):
- `adaptive_rule`: fee-extrapolation rule of the adaptive victim, `cua_so24` (default, pool-wide fees over 24 steps), `ewma72` (exponentially weighted fees, 72-hour half-life) or `bo_arb` (fees excluding arbitrageur swaps).
- `victim_mix`: e.g. `{"omniscient": 1, "adaptive": 1}`, a mixed victim population entering at `victim_delay` intervals; overrides `n_victims` and `victim_type`.
- `victim_bao_phat`, `victim_giu_du_kien`: under the early-withdrawal penalty, victims expect to hold for `victim_giu_du_kien` hours and scale the fee in Lemma 4 by `min(1, τ/D)`.
- `kappa`: hourly capital cost of the wall as a share of its capital; with the penalty on, the attacker keeps the wall until the penalty window ends only if the avoided penalty exceeds the extra capital cost.
- `attacker_moi_gio`: the attacker re-optimizes every hour, withdrawing when victim liquidity stops growing and resizing the wall in 10% steps (parameters in `agents.attacker.MOI_GIO`).

Realistic-agent options (off by default, used by `scenarios/quet_tn_that.py`):
- `lp_bot`: `{"L", "w"}`, a market-making bot that re-centers a `w`-tick position around the price every hour and removes it before the attacker acts, so its liquidity is always younger than one hour.
- `victim_nhom`: the `n_victims` wallets share the deposit that Lemma 4 gives to one victim. Without it they compete, and the total deposit grows with the number of wallets.
- `victim_phan_ung`: `{"p", "d", "dong_bang", "trong_khoang"}`. After the wall is withdrawn, each wallet notices with probability `p` and leaves `d` hours later; `dong_bang` stops the other wallets from adding or removing liquidity; `trong_khoang` lets a wallet leave only while the price is still inside its range.
- `tre_xa`: hours between the withdrawal of the wall and the first dump.
- `farmer_hai_chieu`: farmers also count the fee of selling the purchased tokens back into the pool, so farming stops when the marginal reward is below `1 − (1 − fee)²` instead of `fee`. The omniscient victim uses the same threshold. Not supported together with `attacker_farm_share`.
- `arb_truoc_nn`: the arbitrageur also acts before the victims when the price has left the wall tick.
- `tuong_quay_vong`: list of `[t_mint, t_burn, share of L_A]`. On top of `wall_schedule`, the attacker mints each of these wall pieces and burns it before the withdrawal, as measured on chain (`ket_qua/that/phan_ung_lp/manh_tuong.csv`). Each piece is a new position, so its age restarts.
- `do_V_luc_rut`: `scenarios.hieu_chinh_V` measures the volume ratio in the victims' last window before the withdrawal and iterates it, instead of averaging over the whole holding time.
- `bg_tre_hep`: share of the background liquidity around the wall tick that PWR treats as young and narrow (default 0: all background is old and wide). Measured per incident in `ket_qua/that/phan_ung_lp/nen_tre_hep.csv`; the median over time is 0.56 to 1.00 of all liquidity at the wall tick.

**Defenses (`defense`):**

| Config | Defense |
|---|---|
| `{"name": "cap", "ty_le": r}` | reward cap lowered to `r·Q` |
| `{"name": "delay", "D", "don_vi", "chiet_khau", "clawback"?}` | rewards paid after `D` steps, optional clawback on a crash |
| `{"name": "warn", "he_so": h}` | victims' `c_V` multiplied by `h` |
| `{"name": "dyncap", "ty_le": r, "m": 3, "N": 24, "H": 24}` | dynamic cap when active-tick L > m × its N-step median |
| `{"name": "phat", "cua_so": D}` | early-withdrawal penalty |
| `{"name": "pwr", ...}` | rewards only for volume filled by liquidity that is old enough (`H` hours) or wide enough (`w_min` ticks) |
| `{"name": "pwrd", ...}` | `pwr` plus the liquidity-dominance alarm of `defenses/pld.py`; optional `cho` = hours a position must exist before the alarm considers it |
| `phi` in the config | width-weighted fee sharing |

## 4. Event log

`EventLog.to_frame()` → `DataFrame`; `to_csv(path)` → file.

| Column | Meaning |
|---|---|
| `t`, `seq` | step, order within the step |
| `kind` | `mint`, `burn`, `collect`, `swap`, `subsidy`, `step`, `donate` |
| `owner`, `role` | owner and the part before `:` |
| `position_id`, `tick_lower`, `tick_upper`, `liquidity` | for mint, burn, collect |
| `amount0`, `amount1` | positive = into the pool; swap input includes the fee; `subsidy`: `amount1` = reward paid (positive) |
| `fee0`, `fee1` | always ≥ 0: swap fee, fees withdrawn by `collect`, amount shared by `donate` |
| `sqrt_price_after`, `tick_after`, `liquidity_active_after` | pool state after the event |
| `external_price` | `step` rows only |

Each step has exactly one `step` row (price, `L_active`, external price). Run metadata (time anchors, wall position, pending rewards, dynamic-cap results, …) is in `df.attrs["meta"]` or a `.meta.json` file.

## 5. Metrics — `metrics/`

```python
phases(df)              # anchors t_m, t_peak, t_0, t_b and the Before / Prep / Attack / Post phases
victim_loss(df)         # victim loss per address and in total
attacker_profit(df)     # attacker gross profit
subsidy_cost(df)        # rewards paid and still pending
pool_liquidity(df)      # L_active before / after
validate_rq1(dfs)       # pass / fail table for the 13 criteria
```

`scenarios/fake_log.py` generates a synthetic log in the format of section 4 for testing `metrics/` without the engine.
