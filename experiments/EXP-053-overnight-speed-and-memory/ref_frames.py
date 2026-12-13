# usage: ref_frames.py <repo_root> <out.json> ; hashes embedded luma of the first 60 frames (pilots 0 and 0.6)
import sys,json,hashlib,time
root,out=sys.argv[1:3]
sys.path.insert(0,root)
from reelmind_chip import cli,video_io,payload
S='/tmp/claude-0/s/548794169035/scratchpad/ws/t12.mp4'
key=open('/tmp/claude-0/s/548794169035/scratchpad/ov/key').readline().strip()
info=video_io.probe(S); p=cli._params(info,key,8.0,0.05,10,'mid'); bits=payload.pack(1234567)
res={}
for pil in (0.0,0.6):
    h=hashlib.sha256(); t=time.time()
    for i,(y,u,v) in enumerate(video_io.read_frames(S,None,2.0)):
        h.update(cli._embed_luma(y,i,bits,p,key,pil,12).tobytes())
    res[str(pil)]={'sha':h.hexdigest(),'sec':round(time.time()-t,2),'frames':i+1}
json.dump(res,open(out,'w'),indent=1); print(res)
