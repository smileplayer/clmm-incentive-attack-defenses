# CLMM incentive-attack simulator

Multi-agent simulator for the paper *Counterfactual Evaluation of Defenses against Incentive-Induced Liquidity Attacks in Concentrated Liquidity Market Makers via Multi-Agent Simulation*.

It models one Uniswap-v3-style pool with a volume reward program, reward farmers, a wall attacker, strategic victim LPs, an arbitrageur and background traders, and measures the attacker's profit against a plain-sale counterfactual under seven defenses.

## Layout

```
engine/          cross-tick CLMM engine (per-tick state, float arithmetic, optional width-weighted fees and early-withdrawal penalty)
agents/          farmers, victims (omniscient / adaptive), attacker, arbitrageur, LPs with endogenous width, external CPMM venue
defenses/        reward cap, delayed rewards and clawback, risk warning, dynamic cap, early-withdrawal penalty
scenarios/       scenario runner, experiment sweeps, configs/ (co_so.json = base scenario, rq1_tohop.json = L27 design)
metrics/         phases, the four metrics (victim loss, attacker profit, reward cost, pool liquidity), validation, wall detector
plots/           figure scripts
tests/           pytest suite
ket_qua/         summary CSV tables behind the tables and figures of the paper
INTERFACE.md     contract between engine, agents and metrics (event-log schema, config keys)
SETTINGS.md      all simulator settings used in the paper
```

File names, identifiers, command-line help and CSV column names are in Vietnamese. Common words: *ket_qua* = results, *vu* = scenario/incident, *bien phap* (bp) = defense, *nan nhan* = victim, *ke tan cong* = attacker, *tuong* = wall, *quet* = sweep, *nhanh* = quick.

## Setup

Python 3.11 or newer.

```bash
pip install -r requirements.txt
python -m pytest -q
```

## Reproducing the experiments

Every sweep writes results incrementally into `ket_qua/`, skips runs that already exist, and accepts `--nhanh` for a quick small run.

| Paper part | Command |
|---|---|
| RQ1 validation (30 scenarios × 10 seeds) | `python -m scenarios.batch` |
| RQ2 defense grid | `python -m scenarios.quet_gd2` |
| RQ2, attacker re-chooses the wall | `python -m scenarios.tim_kiem_tan_cong --n_thu 100` |
| RQ2, several victims / finite arbitrage capital | `python -m scenarios.quet_nhieu_nan_nhan`, `python -m scenarios.quet_arb_von` |
| Sensitivity: price drift, external CPMM venue | `python -m scenarios.quet_neo_gia`, `python -m scenarios.quet_san_ngoai` |
| RQ2, alternative adaptive victims | `python -m scenarios.quet_gd2 --luat ewma72` (also `bo_arb`, `tron`); table: `--so_luat <rule>` |
| RQ2, penalty-aware victims and wall capital cost | `python -m scenarios.quet_gd2 --phat_b7`; table: `--so_phat_b7` |
| RQ2, attacker re-optimizing every hour | `python -m scenarios.quet_gd2 --moi_gio`; table: `--so_moi_gio` |
| CPMM-venue version of the defense table | `MP_BIEN_THE=f001 python -m scenarios.quet_san_ngoai --out ket_qua/gd2/tomtat_san_f001.csv`, then `python -m metrics.bang_san` |
| Incident-calibrated scenarios (10 seeds) | `python -m scenarios.quet_vu_that --min --seeds 10` (`--chia i/n` to split, `--gop` to merge), then `python -m metrics.tom_tat_vu_that --vao ket_qua/that/kich_ban_vu_min.csv` |
| Out-of-sample checks and loss scale | `python -m metrics.ngoai_mau_rq1`, `python -m metrics.quy_mo_vu --vao ket_qua/that/kich_ban_vu_min.csv` |
| RQ3 width-weighted fee sharing (12 scenarios) | `python -m scenarios.quet_gd3 --seeds 10` (`--w_A` for the wider wall, `--bien_the f001` for the 0.01% fee); tables: `python -m metrics.chay_gd3` |
| Figures | `python -m plots.ve_rq3_wA --ra hinh/rq3_wA.pdf` |

A single scenario: `python -m scenarios.run` with a config from `scenarios/configs/`.

## Real-data scripts

The real-data checks (wall detector on the 29 recorded incidents, engine replay of real swaps) need two tables from the online appendix of Lu et al. (USENIX Security 2026, doi:10.5281/zenodo.20422858). Download `manual-validation-events-table.md` and `non-incentivized-pool-aliases.md` into `du_lieu_bai_goc/`. Downloading BSC logs needs an archive RPC endpoint; put its key in the environment variable `BSC_RPC_KEY`. Raw event logs and downloaded chain logs (several GB) are not included; the scripts regenerate them.

## License

TODO: choose a license before making the repository public.
