import sys, json, urllib.request
prompt = open(sys.argv[1]).read()
body = {"model":"muse-glimmer-1.5","messages":[{"role":"user","content":prompt}],"temperature":0.7,"max_tokens":4096}
req = urllib.request.Request("http://100.94.38.85:8003/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type":"application/json"})
with urllib.request.urlopen(req, timeout=600) as r:
    data = json.load(r)
sys.stdout.write(data["choices"][0]["message"].get("content") or "")
