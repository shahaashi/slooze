import json, re, pathlib
html = pathlib.Path("data/html_samples/indiamart_stationery.html").read_text(encoding="utf-8")
m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
data = json.loads(m.group(1))
results = data["props"]["pageProps"]["searchResponse"]["results"]
print("results", len(results))
first = results[0]
print("keys", list(first.keys())[:25])
# print some fields
for k in ["title","title_url","desktop_title_url","companyname","city_id","companyalias","smalldesc","large_image","usrpcatflname","pcatflname","price"]:
    if k in first:
        print(k, ":", str(first.get(k))[:200])
# check more_results
mr = first.get("more_results")
if mr:
    print("more_results len", len(mr), "keys", list(mr[0].keys())[:20])
    for k in ["title","title_url","desktop_title_url","companyname","company_city","city_id","large_image","price","smalldesc"]:
        if k in mr[0]:
            print("mr", k, ":", str(mr[0].get(k))[:200])
