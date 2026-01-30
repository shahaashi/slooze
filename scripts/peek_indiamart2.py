import json, re, pathlib
html = pathlib.Path("data/html_samples/indiamart_stationery.html").read_text(encoding="utf-8")
m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
data = json.loads(m.group(1))
mr = data["props"]["pageProps"]["searchResponse"]["results"][0]["more_results"][0]
for k in ["title","title_url","desktop_title_url","companyname","city","itemprice","itemcurrency","large_image","image","address","district","state"]:
    print(k, mr.get(k))
