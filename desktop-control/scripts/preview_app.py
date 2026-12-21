# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Ephemeral single-file offline tests. No client-supplied file names."""
import hashlib
import json
from pathlib import Path
import re
import uuid

tools={
    'inspect_app':('Inspect unregistered offline app in the operator-provided workspace. Returns approved IDs and CSS for layout testing.',{}),
    'run_app':('Test unregistered app on an isolated desktop. Use bare element IDs. fill checks inserted length; click needs next text assertion. Use plan @preview to get report and screenshots.',
        dict(width=dict(type='integer',minimum=300,maximum=1600),height=dict(type='integer',minimum=300,maximum=1200),
             actions=dict(type='array',minItems=1,maxItems=12,items=dict(type='object',required=['op'],additionalProperties=False,
                 properties=dict(op=dict(type='string',enum=['capture','fill','click','text']),id=dict(type='string'),value=dict(type='string')))))),
    'repair_css':('Write a new isolated copy with an appended layout stylesheet and automatically replay the same actions. Use simple selectors, e.g. section{flex-wrap:wrap} button{min-width:0}. Two attempts maximum. Get fresh report and screenshot with @preview.',
        dict(css=dict(type='string',maxLength=600)))}


def operations(case,run,steps=None):
    out=[]
    progress=run.get('progress',{})
    for i,s in enumerate(case['steps'],1):
        state='unknown'
        if steps or progress:
            if steps or i<progress['step'] or (i==progress['step'] and progress.get('completed')):state='passed'
            elif i==progress['step']:state='failed_or_interrupted'
            else:state='not_run'
        row=dict(step=i,op=s['op'],selector=s.get('selector'),status=state)
        if steps:
            step=steps[i-1]
            if step['op']!=s['op']:raise ValueError()
            hit=step.get('hit') or {}
            if s['op'] in ('text','present','click'):row['observed']=hit.get('label')
            if s['op']=='valid':row['observed']=hit.get('state')
            row['warnings']=[dict(id=n['id'],flags=flags) for n in step['nodes']
                             if (flags:=[k for k in ('outside','covered','clipped','truncated','spill') if n[k]])][:15]
        out.append(row)
    return out


def safe_css(css):
    if not isinstance(css,str) or not 1<=len(css)<=600:raise ValueError()
    props={'flex','flex-wrap','flex-direction','flex-basis','flex-grow','flex-shrink','gap','min-width','width','max-width',
           'white-space','overflow-wrap','word-break','height','min-height','padding','box-sizing','grid-template-columns',
           'display','align-items','justify-content','position'}
    css=css.strip()
    rules=re.findall(r'([a-zA-Z0-9_#., \n\t>-]+)\{([^{}]+)\}',css)
    if not rules or ''.join(a+'{'+b+'}' for a,b in rules)!=css:raise ValueError()
    for sel,body in rules:
        for pair in body.strip().rstrip(';').split(';'):
            prop,val=map(str.strip,pair.split(':'))
            if prop not in props or not re.fullmatch(r'[a-z0-9.% -]+',val):raise ValueError()
            if prop=='display' and val not in ('flex','grid','block','inline-flex'):raise ValueError()
            if prop=='position' and val!='static':raise ValueError()
    return css


class Preview:
    def __init__(self,path):
        cfg=json.loads(path.read_bytes())
        self.file=path.parent/'index.html'
        self.sha=cfg['sha256']
        self.ids=cfg['controls']
        self.source=self.read()
        self.success=False
        self.attempts=0
        self.tests=0
        self.css=''

    def read(self):
        if self.file.is_symlink() or self.file.stat().st_size>1000000:raise ValueError()
        raw=self.file.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=self.sha:raise ValueError()
        return raw.decode('utf-8-sig')

    def info(self):
        return dict(ok=True,controls=self.ids,styles=re.findall(r'<style>(.*?)</style>',self.source,re.S)[:3],
                    plan='@preview',limits='CSS layout only, 2 candidates, place text immediately after each click')

    def prepare(self,name,args,output):
        if self.read()!=self.source:raise ValueError()
        if name=='repair_css':
            if not self.success or self.attempts>=2:raise ValueError()
            self.css=safe_css(args['css'])
            self.attempts+=1
        else:
            w,h=args['width'],args['height']
            if self.tests>=4 or type(w)!=int or type(h)!=int or not (300<=w<=1600 and 300<=h<=1200):raise ValueError()
            steps=[]
            if not 1<=len(args['actions'])<=12:raise ValueError()
            for a in args['actions']:
                op=a['op']
                if op=='capture':
                    steps.append(dict(op=op))
                    continue
                key=a['id']
                if op not in ('fill','click','text') or op not in self.ids[key] or not re.fullmatch('[A-Za-z][A-Za-z0-9_-]*',key):raise ValueError()
                sel='#'+key
                if op=='click':
                    steps.append(dict(op=op,selector=sel))
                else:
                    value=a['value']
                    if not isinstance(value,str) or len(value)>80:raise ValueError()
                    steps.append(dict(op=op,selector=sel,value=value))
                    if op=='fill':steps.append(dict(op='valid',selector=sel,value=True,length=len(value.encode('utf-16-le'))//2))
            if any(s['op']=='click' and (i+1==len(steps) or steps[i+1]['op']!='text') for i,s in enumerate(steps)):raise ValueError()
            self.steps,self.size=steps,[w,h]
            self.tests+=1
        self.success=False
        html=self.source
        if self.css:
            pos=html.rindex('</style>')
            html=html[:pos]+'\n'+self.css+'\n'+html[pos:]
        site=output/('preview-'+uuid.uuid4().hex)
        site.mkdir(parents=True)
        raw=html.encode()
        (site/'index.html').write_bytes(raw)
        return dict(site=str(site),pinned={'index.html':hashlib.sha256(raw).hexdigest()},size=self.size,steps=self.steps,
                    allow=['#'+key for key,ops in self.ids.items() if 'click' in ops or 'fill' in ops])
