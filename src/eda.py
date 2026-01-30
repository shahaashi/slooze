import argparse
import json
import os

import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt


plt.rcParams["figure.dpi"] = 120

STOPWORDS = {
    "and", "or", "the", "for", "with", "to", "of", "in", "on", "a", "an",
    "set", "pack", "piece", "pieces", "new", "best", "quality", "price",
    "by", "from", "at", "per", "all", "size", "made", "type"
}


def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def summarize(df):
    summary = {}
    summary["row_count"] = int(len(df))
    summary["unique_products"] = int(df["url"].nunique()) if "url" in df.columns else int(len(df))
    summary["missing"] = {col: int(df[col].isna().sum()) for col in df.columns}

    if "category" in df.columns:
        summary["top_categories"] = df["category"].value_counts(dropna=True).head(10).to_dict()
    if "location" in df.columns:
        summary["top_locations"] = df["location"].value_counts(dropna=True).head(10).to_dict()
    if "currency" in df.columns:
        summary["currency_counts"] = df["currency"].value_counts(dropna=True).head(10).to_dict()

    if "price_min" in df.columns:
        prices = df["price_min"].dropna()
        if len(prices) > 0:
            summary["price_min_stats"] = {
                "min": float(prices.min()),
                "max": float(prices.max()),
                "mean": float(prices.mean()),
                "median": float(prices.median()),
            }
            summary["price_buckets"] = price_buckets(prices)

    summary["top_keywords"] = top_keywords(df)

    return summary


def tokenize(text):
    if not isinstance(text, str):
        return []
    tokens = []
    for raw in text.lower().split():
        token = "".join(ch for ch in raw if ch.isalnum())
        if len(token) < 3:
            continue
        if token in STOPWORDS:
            continue
        tokens.append(token)
    return tokens


def top_keywords(df, limit=15):
    if "name" not in df.columns and "description" not in df.columns:
        return {}
    counts = {}
    cols = []
    if "name" in df.columns:
        cols.append("name")
    if "description" in df.columns:
        cols.append("description")
    for _, row in df[cols].iterrows():
        parts = [row.get(c) for c in cols]
        text = " ".join([p for p in parts if isinstance(p, str)])
        for tok in tokenize(text):
            counts[tok] = counts.get(tok, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:limit])


def price_buckets(prices):
    buckets = {
        "<=100": 0,
        "101-500": 0,
        "501-1000": 0,
        "1001-5000": 0,
        "5001-10000": 0,
        ">10000": 0,
    }
    for p in prices:
        if p <= 100:
            buckets["<=100"] += 1
        elif p <= 500:
            buckets["101-500"] += 1
        elif p <= 1000:
            buckets["501-1000"] += 1
        elif p <= 5000:
            buckets["1001-5000"] += 1
        elif p <= 10000:
            buckets["5001-10000"] += 1
        else:
            buckets[">10000"] += 1
    return buckets


def plot_price_distribution(df, outpath):
    if "price_min" not in df.columns:
        return
    prices = df["price_min"].dropna()
    if len(prices) == 0:
        return
    plt.figure(figsize=(7, 4))
    sns.histplot(prices, bins=20, kde=True)
    plt.title("Price Distribution (price_min)")
    plt.xlabel("Price")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig(outpath)
    plt.close()


def plot_top_categories(df, outpath):
    if "category" not in df.columns:
        return
    counts = df["category"].value_counts(dropna=True).head(10)
    if len(counts) == 0:
        return
    plt.figure(figsize=(7, 4))
    sns.barplot(x=counts.values, y=counts.index, orient="h")
    plt.title("Top Categories")
    plt.xlabel("Count")
    plt.ylabel("Category")
    plt.tight_layout()
    plt.savefig(outpath)
    plt.close()


def plot_top_locations(df, outpath):
    if "location" not in df.columns:
        return
    counts = df["location"].value_counts(dropna=True).head(10)
    if len(counts) == 0:
        return
    plt.figure(figsize=(7, 4))
    sns.barplot(x=counts.values, y=counts.index, orient="h")
    plt.title("Top Locations")
    plt.xlabel("Count")
    plt.ylabel("Location")
    plt.tight_layout()
    plt.savefig(outpath)
    plt.close()


def plot_top_keywords(summary, outpath):
    keywords = summary.get("top_keywords", {})
    if not keywords:
        return
    items = list(keywords.items())
    labels = [k for k, _ in items][::-1]
    values = [v for _, v in items][::-1]
    plt.figure(figsize=(7, 4))
    sns.barplot(x=values, y=labels, orient="h")
    plt.title("Top Keywords (name + description)")
    plt.xlabel("Count")
    plt.ylabel("Keyword")
    plt.tight_layout()
    plt.savefig(outpath)
    plt.close()


def plot_price_buckets(summary, outpath):
    buckets = summary.get("price_buckets", {})
    if not buckets:
        return
    labels = list(buckets.keys())
    values = list(buckets.values())
    plt.figure(figsize=(7, 4))
    sns.barplot(x=labels, y=values)
    plt.title("Price Buckets (price_min)")
    plt.xlabel("Bucket")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig(outpath)
    plt.close()


def build_report(summary):
    lines = []
    lines.append("# EDA Report")
    lines.append("")
    lines.append(f"Total records: {summary.get('row_count', 0)}")
    lines.append(f"Unique products: {summary.get('unique_products', 0)}")
    lines.append("")

    missing = summary.get("missing", {})
    if missing:
        lines.append("## Missing Values")
        for k, v in missing.items():
            lines.append(f"- {k}: {v}")
        lines.append("")

    if summary.get("top_categories"):
        lines.append("## Top Categories")
        for k, v in summary["top_categories"].items():
            lines.append(f"- {k}: {v}")
        lines.append("")

    if summary.get("top_locations"):
        lines.append("## Top Locations")
        for k, v in summary["top_locations"].items():
            lines.append(f"- {k}: {v}")
        lines.append("")

    if summary.get("price_min_stats"):
        stats = summary["price_min_stats"]
        lines.append("## Price (price_min) Summary")
        lines.append(f"- min: {stats['min']}")
        lines.append(f"- max: {stats['max']}")
        lines.append(f"- mean: {stats['mean']}")
        lines.append(f"- median: {stats['median']}")
        lines.append("")

    if summary.get("price_buckets"):
        lines.append("## Price Buckets (price_min)")
        for k, v in summary["price_buckets"].items():
            lines.append(f"- {k}: {v}")
        lines.append("")

    if summary.get("top_keywords"):
        lines.append("## Top Keywords")
        for k, v in summary["top_keywords"].items():
            lines.append(f"- {k}: {v}")
        lines.append("")

    lines.append("## Notes")
    lines.append("- Validate outliers and extreme prices in source data.")
    lines.append("- Normalize locations for regional clustering when scaling.")
    lines.append("- Check for duplicated supplier/product pairs across listings.")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="EDA for scraped products")
    parser.add_argument("--input", required=True)
    parser.add_argument("--outdir", default="data/output")
    args = parser.parse_args()

    df = pd.read_csv(args.input)

    outdir = args.outdir
    figdir = os.path.join(outdir, "figures")
    ensure_dir(figdir)

    summary = summarize(df)

    with open(os.path.join(outdir, "eda_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    report = build_report(summary)
    with open(os.path.join(outdir, "eda_report.md"), "w", encoding="utf-8") as f:
        f.write(report)

    plot_price_distribution(df, os.path.join(figdir, "price_distribution.png"))
    plot_top_categories(df, os.path.join(figdir, "top_categories.png"))
    plot_top_locations(df, os.path.join(figdir, "top_locations.png"))
    plot_top_keywords(summary, os.path.join(figdir, "top_keywords.png"))
    plot_price_buckets(summary, os.path.join(figdir, "price_buckets.png"))


if __name__ == "__main__":
    main()
