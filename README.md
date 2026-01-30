# B2B Marketplace Data Collection + EDA

This project provides a small, modular pipeline to collect product data from B2B marketplaces (e.g., IndiaMART, Alibaba) and run exploratory data analysis (EDA).

Important: Always review and comply with each site's Terms of Service and robots.txt before crawling. Use low rates and reasonable page limits.

## How the Process Works (End-to-End)

1. **Collector (crawler/scraper)**  
   Uses `config/sites.yaml` to know which site and categories to crawl, then fetches listing pages, follows product and pagination links, and extracts structured fields.  
   Output: `data/output/*.jsonl` (one JSON record per line).

2. **ETL (cleaning & normalization)**  
   Reads JSONL, deduplicates, normalizes text, and parses prices into structured numeric fields.  
   Output: `data/output/products.csv`.

3. **EDA (analysis & visualization)**  
   Generates summary statistics and charts.  
   Outputs:  
   - `data/output/eda_summary.json`  
   - `data/output/eda_report.md`  
   - `data/output/figures/*.png`

## Accuracy & Reproducibility Notes

- **Consistency**: Run with the same seed URLs, max pages, and delays for reproducible results.  
- **Respectful crawling**: Default throttling reduces blocks and preserves data integrity.  
- **Site differences**: IndiaMART is supported via Next.js JSON parsing. Alibaba may return a CAPTCHA, so results can be empty without a browser-based fallback.

## Features
- Config-driven crawling (YAML site profiles)
- Respectful crawling: robots.txt support, crawl-delay, random throttling
- Structured output: JSONL + CSV
- EDA: summary stats, missingness, top categories/locations, price distribution
- Demo mode with local HTML samples (no network required)

## Project Layout
- `config/sites.yaml` Site profiles and seed URLs
- `src/collector.py` Crawler/scraper (JSONL output)
- `src/etl.py` Clean + normalize JSONL to CSV
- `src/eda.py` EDA and charts
- `data/html_samples/` Demo HTML (offline)
- `data/output/` Scraped data + EDA outputs

## Setup

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run (demo, offline)

```bash
python src/collector.py --site sample --max-pages 3 --max-products 10 --output data/output/products.jsonl
python src/etl.py --input data/output/products.jsonl --output data/output/products.csv
python src/eda.py --input data/output/products.csv --outdir data/output
```

## Run (live sites)

Edit `config/sites.yaml` and set target categories + seed URLs.

```bash
python src/collector.py --site indiamart --max-pages 50 --max-products 300 --output data/output/products.jsonl
python src/etl.py --input data/output/products.jsonl --output data/output/products.csv
python src/eda.py --input data/output/products.csv --outdir data/output
```

## Outputs
- `data/output/products.jsonl` Raw structured records
- `data/output/products.csv` Cleaned tabular data
- `data/output/eda_summary.json` Summary stats
- `data/output/eda_report.md` Human-readable insights
- `data/output/figures/*.png` Charts
  - `top_keywords.png`, `price_buckets.png` (added in EDA)

## Notes on Responsible Crawling
- Keep `--max-pages` and `--max-products` low for testing.
- Use `--respect-robots` (default: true).
- Increase delays if you see blocks or CAPTCHAs.

## Customization
- Add/edit site profiles in `config/sites.yaml`.
- Prefer JSON-LD extraction for stability. Use CSS selectors for fallback.

