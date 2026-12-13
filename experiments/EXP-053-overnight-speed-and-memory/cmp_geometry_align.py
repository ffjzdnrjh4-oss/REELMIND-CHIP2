import sys,json,subprocess
D='/tmp/claude-0/s/548794169035/scratchpad/ov/'
res={}
for lab,root in (('base',D+'base_wt'),('new','/home/user/reelmind-chip2')):
    for name,args in (('geo',['--geometry','--canvas','720x1280','--sync-frames','200']),('geo_ids',['--geometry','--canvas','720x1280','--ids',D+'ids.txt']),('align',['--align','--canvas','720x1280'])):
        r=subprocess.run(['python3','-m','reelmind_chip','detect',D+'pil12.mp4','--key-file',D+'key']+args,env={'PYTHONPATH':root,'PATH':'/usr/local/bin:/usr/bin:/bin'},capture_output=True,text=True,cwd=D)
        res[(lab,name)]=json.loads(r.stdout)
for name in ('geo','geo_ids','align'):
    print(name,res[('base',name)]==res[('new',name)])
