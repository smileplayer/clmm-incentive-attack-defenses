# CLMM incentive-attack simulator

Multi-agent simulator for the paper *Counterfactual Evaluation of Defenses against Incentive-Induced Liquidity Attacks in Concentrated Liquidity Market Makers via Multi-Agent Simulation*.

It models one Uniswap-v3-style pool with a volume reward program, reward farmers, a wall attacker, strategic victim LPs, an arbitrageur and background traders, and measures the attacker's profit against a plain-sale counterfactual under seven defenses.

## Layout

```
engine/          cross-tick CLMM engine (per-tick state; Q64.96 integer arithmetic by default, `engine="float"` for the float version; optional width-weighted fees and early-withdrawal penalty)
agents/          farmers, victims (omniscient / adaptive), attacker, arbitrageur, market-making bot, LPs with endogenous width, external CPMM venue
defenses/        reward cap, delayed rewards and clawback, risk warning, dynamic cap, early-withdrawal penalty
scenarios/       scenario runner, experiment sweeps, configs/ (co_so.json = base scenario, rq1_tohop.json = L27 design)
metrics/         phases, the four metrics (victim loss, attacker profit, reward cost, pool liquidity), validation, wall detector
tests/           pytest suite
du_lieu_bai_goc/ incident and control-pool tables from the original study's artifact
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

Every sweep writes results incrementally into `ket_qua/`, skips runs that already exist, and (except `quet_tn_that`) accepts `--nhanh` for a quick small run. **A short command appends every missing run of the full grid to the published CSV; pass `--out <new file>` unless you want that.**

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
| Incidents with the wall path measured on chain (8 incidents) | `python -m scenarios.quet_vu_that --min --seeds 3 --tham_so swap --c_V_gop --theo_lu --dong_sau --pwr --tuong_that --do_h 10`, then the same command without `--do_h` (`--chia i/n` to split, `--gop` to merge) |
| Same, with the corrected price-exit time and the measured liquidity before the wall (`_v2`) | the command above plus `--moc_ben --nen_truoc`; add `--farmer_hai_chieu` for the run where farmers also pay the fee of the sell leg |
| Realistic-agent grid (10 victim wallets, market-making bot, wall paths of the same 8 incidents) | `python -m scenarios.quet_tn_that --kieu that --seeds 6 --out F.csv --do_h 12`, then the same command without `--do_h` (`--chia i/n` to split, `--gop` to merge); table: `python ket_qua/gd2/doc_tn_that.py F.csv`. Sensitivity kinds: `that_tb` (victims fixed at Lu's `t_b` instead of `t_oot`), `that_bot1`, `that_nen03`, `that_giu_som`, `that_canh_tranh` |

`--do_h n` measures once, on `n` processes, how the fee volume seen by the victims at withdrawal differs from the volume assumed by Lemma 4, and stores the ratios in `<out>_h.json` for the other processes.

The commands in the table above reproduce the conference version and still run as written. Since 26 December 2026 five sweeps have a journal baseline (`scenarios/nen_chuan.py`): `quet_gd2` with `--F`, `--F_pwr`, `--ne`, `--tdsc`, `--tdsc_wid`, `--tdsc_H`, `--tdsc_heso` or `--tdsc_nn`, `tim_kiem_tan_cong` with `--khong_gian ngan` or `dai`, `quet_rho`, `quet_vu_that` and `quet_tn_that`. Called without any base flag, they use that baseline and print the flags they filled in; a command that names at least one base flag runs exactly as written, and `--nen cu` gives the earlier defaults.

A single scenario: `python -m scenarios.run` with a config from `scenarios/configs/`.

## Real-data scripts

The real-data checks (wall detector on the 29 recorded incidents, engine replay of real swaps) use two tables from the online appendix of Lu et al. (USENIX Security 2026, doi:10.5281/zenodo.20422858), copied into `du_lieu_bai_goc/`. Downloading BSC logs needs an archive RPC endpoint; put its URL in the environment variable `BSC_RPC_URL` (or pass `--rpc`) and its key, if it needs one, in `BSC_RPC_KEY`. Raw event logs and downloaded chain logs (several GB) are not included; the scripts regenerate them.
