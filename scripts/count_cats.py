import json
from collections import Counter
cats = Counter()
with open('data/output/indiamart.jsonl','r',encoding='utf-8') as f:
    for line in f:
        if line.strip():
            cats[json.loads(line).get('category')] += 1
print(cats)
