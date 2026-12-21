# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Review-only inventory, HTML boundary scenarios and matched regression traces."""
import argparse
from collections import Counter
from html.parser import HTMLParser
import json
import re
from pathlib import Path
from sessions import read,require,save


class Inputs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=='input' and d.get('type','text')=='text' and not {'disabled','readonly','pattern'} & d.keys():
            self.fields.append(d)


def generate(src,allowed):
    text=src.read_text(encoding='utf-8-sig')
    inventory=[dict(line=i,attributes=re.findall(r'\b(?:onClick|onSubmit|onChange|aria-label|data-testid|title|id)=',line))
               for i,line in enumerate(text.splitlines(),1) if re.search(r'\b(?:onClick|onSubmit|onChange|aria-label|data-testid|title|id)=',line)]
    cases=[]
    if src.name=='index.html':
        parser=Inputs()
        parser.feed(text)
        for d in parser.fields:
            key=d.get('id','')
            if not re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',key) or key not in allowed:continue
            hi=int(d.get('maxlength',127))
            lo=int(d.get('minlength',0))
            require(0<=lo<=hi<=127,'unsupported_bounds')
            steps=[]
            for n in sorted({0,1,max(0,lo-1),lo,hi-1,hi,hi+1}-{ -1 }):
                actual=min(n,hi)
                ok=actual>=lo if actual else 'required' not in d
                steps.extend([dict(op='fill',selector='#'+key,value='試'*n),
                              dict(op='valid',selector='#'+key,value=ok,length=actual)])
            cases.append(dict(site=str(src.parent.resolve()),size=[600,400],allow=['#'+key],steps=steps))
    require({c['allow'][0][1:] for c in cases}==set(allowed),'unknown_input')
    return inventory,cases


def findings(s):
    for n in s['nodes']:
        key=n['role']+' '+(n['id'] or (n['label'] or '?').split('\n')[0])
        for issue in ('truncated','spill','clipped'):
            if n[issue]:yield issue+' '+key
        if n['role']=='BUTTON' and min(n['box'][2:])<24:yield 'review-size '+key
        if n['outside']:yield 'review-viewport '+key
        elif n['covered']:yield 'review-cover '+key


def compare(a,b):
    x,y=[read(p/'trace.json') for p in (a,b)]
    require(x['plan']==y['plan'] and x['version']==y['version'] and len(x['steps'])==len(y['steps']),'different_scenario')
    rows=[]
    for i,(u,v) in enumerate(zip(x['steps'],y['steps'])):
        require(all(u[k]==v[k] for k in ('op','size','pixels','scale')),'different_viewport')
        old,new=Counter(findings(u)),Counter(findings(v))
        rows.append(dict(step=i+1,changed=u['sha256']!=v['sha256'],resolved=list((old-new).elements()),
                         added=list((new-old).elements()),remaining=list((old&new).elements())))
    return rows


def main(argv):
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path)
    p.add_argument('--allow-input',action='append',default=[])
    p.add_argument('--compare',nargs=2,type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(argv)
    require(bool(a.source)!=bool(a.compare),'choose_mode')
    a.out.mkdir(parents=True)
    if a.source:
        inventory,cases=generate(a.source,a.allow_input)
        save(a.out/'inventory.json',inventory)
        save(a.out/'cases.json',cases)
        print(json.dumps(dict(lines=len(inventory),cases=len(cases))))
    else:
        rows=compare(*a.compare)
        save(a.out/'diff.json',rows)
        print(json.dumps(dict(steps=len(rows),added=sum(len(s['added']) for s in rows),resolved=sum(len(s['resolved']) for s in rows))))
    return 0
