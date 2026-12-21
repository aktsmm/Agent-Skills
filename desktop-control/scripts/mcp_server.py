# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Local MCP adapter. The operator supplies the catalog and optional staged projects."""
import argparse
import base64
import hashlib
import os
import json
from pathlib import Path
import re
import subprocess
import sys
import uuid

cli=Path(__file__).resolve().with_name('desktop.py')
versions=['2025-11-25','2025-06-18','2025-03-26','2024-11-05']
descriptions={
    'doctor':'Check local Windows prerequisites.',
    'list_plans':'List approved offline plan names. Each run captures screenshots.',
    'run_plan':'Run one approved offline Electron plan on an isolated desktop and save local evidence.',
    'get_report':'Read the last completed report for this plan in this connection.'}
reports={}
images={}
preview=None
sys.path.insert(0,str(cli.parent))
import preview_app
import folder_qa
projects=None


def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def schema(name):
    fields={'plan':dict(type='string',enum=list(plans))} if name=='run_plan' else {}
    if name in ('get_report','get_screenshot'):
        fields={'plan':dict(type='string',enum=list(plans)+(['@preview'] if preview else []))}
        if name=='get_screenshot':fields['step']=dict(type='integer',minimum=1,maximum=24)
    if name in preview_app.tools:fields=preview_app.tools[name][1]
    if projects and name in ('test_project','repair_project'):
        fields={'project':dict(type='string',enum=list(projects.apps))}
    return dict(name=name,description=descriptions[name],
                inputSchema=dict(type='object',properties=fields,required=list(fields),additionalProperties=False))


def invoke(*args):
    p=subprocess.run([sys.executable,'-X','utf8','-I','-B',cli,*args],stdin=subprocess.DEVNULL,
                     capture_output=True,timeout=150,creationflags=subprocess.CREATE_NO_WINDOW)
    data=json.loads(p.stdout)
    if p.returncode or not data.get('ok'):return dict(ok=False,error=data.get('error','failed'))
    return data


def call(name,args):
    if name not in descriptions or type(args)!=dict or set(args)!=set(schema(name)['inputSchema']['required']):
        raise ValueError()
    if name=='doctor':return invoke('doctor')
    if projects and name in folder_qa.tools:
        try:return projects.dispatch(name,args,catalog)
        except ValueError as err:
            reason=str(err)
            return dict(ok=False,error=reason if re.fullmatch('[a-z_]+',reason) else 'invalid_project')
    if name=='list_plans':return dict(ok=True,plans=list(plans))
    if name in preview_app.tools:
        if name=='inspect_app':return preview.info()
        if '@preview' in reports and not reports['@preview']['ok']:
            return dict(ok=False,error='prior_failure_review_required')
        if digest(exe)!=catalog['sha256']:return dict(ok=False,error='runtime_changed')
        case=preview.prepare(name,args,output)
        key='@preview'
    else:
        key=args['plan']
        if key not in plans and not (preview and key=='@preview' and name!='run_plan'):raise ValueError()
        if name=='get_report':return reports.get(key,dict(ok=False,error='no_run'))
        if name=='get_screenshot':
            n=args['step']
            if type(n)!=int or not 1<=n<=len(images.get(key,[])):raise ValueError()
            path,sha=images[key][n-1]
            raw=path.read_bytes()
            if len(raw)>3000000 or hashlib.sha256(raw).hexdigest()!=sha:raise ValueError()
            return dict(ok=True,step=n,sha256=sha,_png=base64.b64encode(raw).decode())
        case=plans[key]
    reports.pop(key,None)
    images.pop(key,None)
    if digest(exe)!=catalog['sha256']:return dict(ok=False,error='runtime_changed')
    if not case.get('pinned') or not Path(case['site']).is_absolute() or case.get('video',False):
        raise ValueError()
    folder=output/uuid.uuid4().hex
    folder.mkdir(parents=True)
    file=folder/'case.json'
    file.write_text(json.dumps([case]),encoding='utf8')
    reports[key]=dict(ok=False,error='outcome_unknown')
    data=invoke('journey','--electron',exe,'--allow-capture','--cases',file,'--out',folder/'run')
    base=folder/'run/0'
    if (base/'run.json').exists():
        run=json.loads((base/'run.json').read_bytes())
        data.update({k:run.get(k) for k in ('foreground_hits','closed','exited','separate')})
        data['operations']=preview_app.operations(case,run)
    if data['ok']:
        data['gallery']=str(folder/'run/0/index.html')
        trace=json.loads((base/'trace.json').read_bytes())
        data['operations']=preview_app.operations(case,run,trace['steps'])
        images[key]=[(base/f'{i}.png',s['sha256']) for i,s in enumerate(trace['steps'])]
        if key=='@preview':
            data.update(plan=key,source=str(Path(case['site'])/'index.html'))
            preview.success=True
    reports[key]=data
    return data


def serve():
    ready=False
    initialized=False
    for line in sys.stdin.buffer:
        msg={}
        try:
            msg=json.loads(line)
            if not isinstance(msg,dict) or msg.get('jsonrpc')!='2.0':raise ValueError()
            method=msg['method']
            params=msg.get('params',{})
            if 'id' not in msg:
                if method=='notifications/initialized' and initialized:ready=True
                continue
            if method=='initialize' and not initialized:
                v=params['protocolVersion']
                result=dict(protocolVersion=v if v in versions else versions[0],capabilities={'tools':{}},
                            serverInfo=dict(name='desktop-control',version='1.0.0'))
                initialized=True
            elif method=='ping':result={}
            elif ready and method=='tools/list':result=dict(tools=[schema(k) for k in descriptions])
            elif ready and method=='tools/call':
                try:data=call(params['name'],params.get('arguments',{}))
                except subprocess.TimeoutExpired:data=dict(ok=False,error='timeout_outcome_unknown')
                except (KeyError,ValueError,TypeError):data=dict(ok=False,error='invalid_plan_or_arguments')
                except Exception:data=dict(ok=False,error='local_failure')
                png=data.pop('_png',None)
                result=dict(isError=not data['ok'],content=[dict(type='text',text=json.dumps(data))])
                if png:result['content'].append(dict(type='image',mimeType='image/png',data=png))
            else:raise LookupError()
            reply=dict(result=result)
        except json.JSONDecodeError:reply=dict(error=dict(code=-32700,message='Parse error'))
        except LookupError:reply=dict(error=dict(code=-32601,message='Unknown method or missing initialization'))
        except Exception:reply=dict(error=dict(code=-32600,message='Invalid request'))
        print(json.dumps(dict(jsonrpc='2.0',id=msg.get('id') if isinstance(msg,dict) else None,**reply)),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--catalog',required=True,type=Path)
    catalog=json.loads(parser.parse_args().catalog.read_bytes())
    plans=catalog['plans']
    exe=Path(catalog['electron'])
    output=Path(catalog['output'])
    if not (exe.is_absolute() and output.is_absolute() and plans and
            all(re.fullmatch('[a-z0-9_-]{1,48}',k) for k in plans)):raise ValueError('invalid_catalog')
    descriptions['get_screenshot']='Return one PNG from the latest successful run on this connection, step is one-based.'
    if os.getenv('DESKTOP_CONTROL_PREVIEW'):
        preview=preview_app.Preview(Path(os.environ['DESKTOP_CONTROL_PREVIEW']))
        descriptions.update({k:v[0] for k,v in preview_app.tools.items()})
    if os.getenv('DESKTOP_CONTROL_PROJECTS'):
        projects=folder_qa.Projects(Path(os.environ['DESKTOP_CONTROL_PROJECTS']))
        descriptions.update(folder_qa.tools)
    serve()
