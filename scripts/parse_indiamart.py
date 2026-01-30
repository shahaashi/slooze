import json, re, pathlib
html = pathlib.Path("data/html_samples/indiamart_stationery.html").read_text(encoding="utf-8")
m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
print("found", bool(m))
data = json.loads(m.group(1)) if m else {}
print(list(data.keys())[:10])
props = data.get("props", {})
pageProps = props.get("pageProps", {})
print("pageProps keys", list(pageProps.keys())[:10])

def find_lists(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            find_lists(v, path + "/" + str(k))
    elif isinstance(obj, list):
        if obj and isinstance(obj[0], dict):
            keys = set(obj[0].keys())
            if any(k in keys for k in ["title", "name", "companyName", "price", "img", "url", "mcatName", "company_city", "compCity"]):
                print("list at", path, "len", len(obj), "keys", list(keys)[:12])
        for i, v in enumerate(obj[:5]):
            find_lists(v, path + f"[{i}]")

find_lists(pageProps)
