# business

business case for the talent finder (`notebook/app.py`). all money is in usd, job market data is us only.

run in order, each one reads what the one before it saved in `data/`.

```
01_pasar_dan_proyeksi   dblp raw parquet + external job data  ->  data/proyeksi_topik.csv, data/posterior_pertumbuhan.csv
02_evaluasi_model       data/dblp_194k_* (git lfs)            ->  data/evaluasi_model.csv, data/uplift_bootstrap.csv
03_simulasi_revenue     bls wages (01) + hit rates (02)       ->  revenue model, markov chain, mcmc, business performance (saves nothing)
model_bisnis.md         glossary, background, b2c/b2b scheme, bmc, value proposition canvas, design thinking
project_notes.md        short summary for the slides: what the business does, goals, assumptions, main results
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
- the mcmc is a small metropolis-hastings written by hand (growth rates in 01, search uplift in 03), seed fixed, so results are the same on every run
- 03 section 2 draws the business flow: one overview graph, then step by step flows for companies, vendors and b2c
- 03 models customers as a markov chain (calon -> aktif -> berhenti), first with fixed numbers, then simulated
- every business assumption is in one table in 03 (section 1), 19 of 22 are our own guesses. change it there and rerun
- each notebook starts with a short glossary
