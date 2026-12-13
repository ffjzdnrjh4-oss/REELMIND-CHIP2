# usage: bench.py <repo_root> <label> : timing + peak RSS (children) of CLI calls
import sys,subprocess,time,resource,os,json
root,label=sys.argv[1:3]
D=os.environ.get('RM_BENCH_DIR','.')+'/'   # working dir with key, ids.txt, pil12.mp4 (see README); paths of the original session were scratchpad-local
env=dict(os.environ,PYTHONPATH=root)
def run(name,args):
    t=time.time()
    r=subprocess.run(['python3','-c','''
import sys,resource,runpy
sys.argv=["reelmind_chip"]+sys.argv[1:]
try:
    from reelmind_chip import cli
    (getattr(cli,"run",None) or cli.main)(sys.argv[1:])
finally:
    print("MAXRSS_KB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,file=sys.stderr)
''']+args,env=env,capture_output=True,text=True,cwd=D)
    rss=[l for l in r.stderr.splitlines() if l.startswith('MAXRSS_KB')]
    out={'name':name,'sec':round(time.time()-t,2),'rss_mb':round(int(rss[-1].split()[1])/1024) if rss else None,'rc':r.returncode,'out':r.stdout.strip().replace('\n','')[:160]}
    print(json.dumps(out),flush=True); return out
K=['--key-file',D+'key']
res=[]
if len(sys.argv)>3: only=set(sys.argv[3].split(','))
else: only=None
def want(n): return only is None or n in only
if want('embed_plain'): res.append(run('embed_plain',['embed',D+'../ws/t12.mp4',D+f'b_{label}_plain.mp4','--id','1234567']+K))
if want('embed_pilots'): res.append(run('embed_pilots',['embed',D+'../ws/t12.mp4',D+f'b_{label}_pil.mp4','--id','1234567','--pilots','0.45']+K))
if want('detect_blind'): res.append(run('detect_blind',['detect',D+'pil12.mp4']+K))
if want('detect_closed'): res.append(run('detect_closed',['detect',D+'pil12.mp4','--ids',D+'ids.txt','--canvas','720x1280']+K))
if want('detect_geometry'): res.append(run('detect_geometry',['detect',D+'pil12.mp4','--geometry','--canvas','720x1280','--sync-frames','200']+K))
if want('detect_align'): res.append(run('detect_align',['detect',D+'pil12.mp4','--align','--canvas','720x1280']+K))
json.dump(res,open(D+f'bench_{label}.json','w'),indent=1)
