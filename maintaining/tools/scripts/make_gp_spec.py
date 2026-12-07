import re, json, os
import os
S = os.environ.get('NMV_WORK', os.getcwd()).rstrip('/') + '/'   # the work folder; see ../README.md
out={}
for c in open(S+'gpcls.txt').read().split():
    src=open(S+'dec/w/%s.txt'%c).read()
    m=re.search(r'getPreset\(necesse\.engine\.util\.GameRandom\);\n(.*?)(?:\n\n|\Z)',src,re.S)
    if not m: continue
    body=m.group(1)
    # local vars v2.. assigned from getOneOf
    loc={}
    for lm in re.finditer(r'(v\d+) = \(\(\w+\)v1\.getOneOf\(this\.(\w+)\)\);',body): loc[lm.group(1)]=lm.group(2)
    nm=re.search(r'new (\w+Preset)\((.*)\)',body)
    pname=nm.group(1); args=nm.group(2)
    # split top-level args
    parts=[];d=0;cur=''
    for ch in args:
        if ch=='(' : d+=1
        if ch==')' : d-=1
        if ch==',' and d==0: parts.append(cur.strip()); cur=''; continue
        cur+=ch
    # cut trailing ).randomlyReplace...
    parts.append(cur.strip())
    seq=[]; argmap=[]
    order=[]  # order of getOneOf draws
    for lm in re.finditer(r'v1\.getOneOf\(this\.(\w+)\)',body): order.append(lm.group(1))
    for p in parts:
        g=re.search(r'getOneOf\(this\.(\w+)\)',p)
        if g: argmap.append('set:'+g.group(1))
        elif p in loc: argmap.append('set:'+loc[p])
        elif p=='v1': argmap.append('r')
        else: argmap.append(p.replace('this.',''))
    ctor=open(S+'dec/gp/%s.txt'%pname).read()
    reps=[]
    for rm in re.finditer(r'(\w+Set)\.(\w+)\.replaceWith\(v(\d+), this\)',ctor):
        reps.append([rm.group(1)+'.'+rm.group(2), int(rm.group(3))])
    out[c.replace('GenerationPreset','')]={'preset':pname,'draws':order,'args':argmap,'reps':reps,'extra':'randomlyReplace' in body}
json.dump(out,open(S+'port/gpspec.json','w'),indent=0)
for k,v in out.items(): print(k, v['preset'], v['draws'], v['args'], v['reps'], v['extra'])
