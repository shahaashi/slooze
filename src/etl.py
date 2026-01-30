import argparse
import json
import os

import pandas as pd

from collector import normalize_text, parse_price


FIELDS = [
    "source",
    "category",
    "name",
    "raw_price",
    "price_min",
    "price_max",
    "currency",
    "unit",
    "supplier",
    "location",
    "rating",
    "num_reviews",
    "url",
    "image_url",
    "description",
    "sku",
    "brand",
    "scraped_at",
    "source_url",
]


def load_jsonl(path):
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            records.append(json.loads(line))
    return records


def normalize_record(record):
    out = {k: record.get(k) for k in FIELDS}

    if not out.get("raw_price") and record.get("price"):
        out["raw_price"] = record.get("price")

    if out.get("raw_price") and (out.get("price_min") is None or out.get("price_max") is None):
        price_min, price_max, currency, unit = parse_price(out.get("raw_price"))
        out["price_min"] = price_min
        out["price_max"] = price_max
        out["currency"] = out.get("currency") or currency
        out["unit"] = out.get("unit") or unit

    for key in ["name", "supplier", "location", "description", "brand", "sku", "url"]:
        out[key] = normalize_text(out.get(key))

    return out


def dedupe_records(records):
    seen = set()
    deduped = []
    for record in records:
        url = record.get("url") or record.get("source_url")
        key = url or f"{record.get('name')}::{record.get('supplier')}"
        if key in seen:
            continue
        seen.add(key)
        deduped.append(record)
    return deduped


def ensure_output_dir(path):
    outdir = os.path.dirname(path)
    if outdir and not os.path.exists(outdir):
        os.makedirs(outdir, exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description="ETL: Normalize JSONL to CSV")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default="data/output/products.csv")
    args = parser.parse_args()

    records = load_jsonl(args.input)
    records = [normalize_record(r) for r in records]
    records = dedupe_records(records)

    df = pd.DataFrame(records, columns=FIELDS)
    ensure_output_dir(args.output)
    df.to_csv(args.output, index=False)


if __name__ == "__main__":
    main()
