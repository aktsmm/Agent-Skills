# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Read-only OCR of previously captured, hash-verified app frames."""
import argparse, csv, hashlib, io, json, re, subprocess
from pathlib import Path
from sessions import read,require

def main(argv):
    p=argparse.ArgumentParser()
    p.add_argument('--run',required=True,type=Path)
    p.add_argument('--frame',type=int,required=True)
    p.add_argument('--ocr',type=Path,required=True)
    p.add_argument('--lang',default='eng')
    p.add_argument('--find',required=True)
    a=p.parse_args(argv)
    run=read(a.run/'run.json')
    require(run['ok'] and run['closed'] and run['separate'] and not run['foreground_hits']
            and not run['forced_exits'],'unverified_run')
    require(0<=a.frame<run['frames'] and re.fullmatch('[a-zA-Z0-9_+]{1,32}',a.lang),'invalid_request')
    frame=read(a.run/'inspection.json')['frames'][a.frame]
    data=(a.run/(str(a.frame)+'.png')).read_bytes()
    require(hashlib.sha256(data).hexdigest()==frame['sha256'],'image_changed')
    exe=a.ocr.resolve(strict=True)
    require(exe.name.lower()=='tesseract.exe','need_tesseract')
    target=a.find.casefold().split()
    require(target and len(target)<=16,'bad_phrase')
    result=subprocess.run([str(exe),'stdin','stdout','-l',a.lang,'--psm','11','tsv'],
        input=data,capture_output=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW,cwd=exe.parent)
    require(result.returncode==0,'ocr_failed')
    lines={}
    for row in csv.DictReader(io.StringIO(result.stdout.decode('utf8')),delimiter='\t',quoting=csv.QUOTE_NONE):
        if row['level']=='5':
            key=tuple(row[k] for k in ('block_num','par_num','line_num'))
            lines.setdefault(key,[]).append(row)
    hits=[]
    for line in lines.values():
        for i in range(len(line)-len(target)+1):
            part=line[i:i+len(target)]
            if [r['text'].casefold() for r in part]!=target:continue
            x=min(int(r['left']) for r in part)
            y=min(int(r['top']) for r in part)
            w=max(int(r['left'])+int(r['width']) for r in part)-x
            h=max(int(r['top'])+int(r['height']) for r in part)-y
            hits.append(dict(rect=[x,y,w,h],confidence=min(float(r['conf']) for r in part)))
    ok=len(hits)==1 and hits[0]['confidence']>=60
    print(json.dumps(dict(ok=ok,frame=a.frame,sha256=frame['sha256'],candidates=hits,action='review_only')))
    return 0 if ok else 3
