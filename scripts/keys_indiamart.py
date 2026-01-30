import json, re, pathlib
html = pathlib.Path("data/html_samples/indiamart_stationery.html").read_text(encoding="utf-8")
m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
data = json.loads(m.group(1))
results = data["props"]["pageProps"]["searchResponse"]["results"]
mr = results[0]["more_results"][0]
print(sorted(mr.keys())[:60])
