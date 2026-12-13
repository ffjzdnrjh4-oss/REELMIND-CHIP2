import sys,json,subprocess
D='/tmp/claude-0/s/548794169035/scratchpad/ov/'
outs=[]
for root in (D+'base_wt','/home/user/reelmind-chip2'):
    r=subprocess.run(['python3','-m','reelmind_chip','detect',D+'pil12.mp4','--key-file',D+'key','--ids',D+'ids.txt','--canvas','720x1280'],env={'PYTHONPATH':root,'PATH':'/usr/local/bin:/usr/bin:/bin'},capture_output=True,text=True,cwd=D)
    outs.append(json.loads(r.stdout))
print(outs[0]==outs[1]); print(outs[1])
