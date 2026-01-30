import json, re, pathlib
html = pathlib.Path("data/html_samples/indiamart_stationery.html").read_text(encoding="utf-8")
m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
data = json.loads(m.group(1))
item = data["props"]["pageProps"]["searchResponse"]["results"][0]["more_results"][0]
print(repr(item.get("smalldesc")))
print(repr(item.get("bl_product_name")))
