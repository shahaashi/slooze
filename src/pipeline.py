import argparse
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description="Run collection + ETL + EDA")
    parser.add_argument("--site", required=True)
    parser.add_argument("--output", default="data/output/products.jsonl")
    parser.add_argument("--max-pages", type=int, default=30)
    parser.add_argument("--max-products", type=int, default=200)
    args = parser.parse_args()

    collector_cmd = [
        sys.executable,
        "src/collector.py",
        "--site",
        args.site,
        "--max-pages",
        str(args.max_pages),
        "--max-products",
        str(args.max_products),
        "--output",
        args.output,
    ]

    etl_cmd = [
        sys.executable,
        "src/etl.py",
        "--input",
        args.output,
        "--output",
        "data/output/products.csv",
    ]

    eda_cmd = [
        sys.executable,
        "src/eda.py",
        "--input",
        "data/output/products.csv",
        "--outdir",
        "data/output",
    ]

    for cmd in [collector_cmd, etl_cmd, eda_cmd]:
        result = subprocess.run(cmd)
        if result.returncode != 0:
            raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
