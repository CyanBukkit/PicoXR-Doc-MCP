import sys
import json
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

d=json.load(open('G:/Ai_Agent/pico-mcp-server/data/pico_docs_index.json', encoding='utf-8'))
print('Total docs:', len(d))
cats = {}
for x in d:
    c = x['category']
    cats[c] = cats.get(c,0)+1
for c,n in sorted(cats.items(), key=lambda x:-x[1]):
    print('  %s: %d' % (c, n))