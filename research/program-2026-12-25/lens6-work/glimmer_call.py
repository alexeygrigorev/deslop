import json, sys, urllib.request
prompt = open(sys.argv[1]).read()
body = json.dumps({"model": "muse-glimmer-1.5", "messages": [{"role": "user", "content": prompt}], "temperature": 0.7}).encode()
req = urllib.request.Request("http://100.94.38.85:8003/v1/chat/completions", data=body, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=600) as r:
    d = json.load(r)
sys.stdout.write(d["choices"][0]["message"]["content"])
