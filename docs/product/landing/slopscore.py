import subprocess,sys,os
def score(text,name='v.md'):
    p=os.path.join(os.path.dirname(os.path.abspath(__file__)),name)
    open(p,'w',encoding='utf-8').write(text)
    r=subprocess.run(f'scp -q "{p}" pgx2:/tmp/{name} && ssh -o BatchMode=yes pgx2 "cd ~/deslop/stylint && .venv/bin/stylint --slop --slop-threshold 0.35 /tmp/{name} | grep -E \'slop-score|slop-trigger\'"',shell=True,capture_output=True,text=True)
    return r.stdout.strip()+r.stderr[:200]
