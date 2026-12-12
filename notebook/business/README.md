# business

business case for the talent finder (`notebook/app.py`). all money is in usd, job market data is us only.

run in order, each one reads what the one before it saved in `data/`.

```
01_pasar_dan_proyeksi   dblp raw parquet + external job data  ->  data/posterior_pertumbuhan.csv, data/proyeksi_topik.csv
02_evaluasi_model       data/dblp_194k_* (git lfs)            ->  data/uplift_bootstrap.csv, data/evaluasi_model.csv
03_simulasi_revenue     csv files from 01 and 02              ->  revenue, npv, cost-benefit (saves nothing)
model_bisnis.md         background, b2c/b2b scheme, bmc, value proposition canvas, design thinking
```

before running:

```sh
uv sync
git lfs install && git lfs pull   # only needed for 02
```

## external data

small csv snapshots in `data/`, downloaded 13 december 2026. the notebooks only download a file again if it is missing.

- `jolts_information.csv`, `jolts_information_hires_rate.csv`: job openings and hires rate, information sector (bls jolts via fred)
- `indeed_sector_us.csv`, `indeed_total_us.csv`: indeed job postings index, monthly average (indeed hiring lab, cc by 4.0)
- `indeed_ai_share_us.csv`: share of postings that mention ai (indeed hiring lab, cc by 4.0)
- `bls_oews_2025.csv`: employment and median wage for 8 computer occupations (bls oews may 2025)

## notes

- topics come from title keywords and only cover 34.6% of papers, so they show trends, not totals
- the mcmc is a small metropolis-hastings written by hand, seed fixed, so results are the same on every run
- every business assumption is in one dict in 03 (section 2). change it there and rerun
