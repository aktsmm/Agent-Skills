"""Finalize a customer Azure Update deck built from Digest slides (run after the one-update-one-slide build).
usage: python finalize_deck.py --deck <in.pptx> --featured <featured.md|json> [--profile <profile.md>] --meeting YYYY-MM-DD --out <out.pptx>
- 嬉しい点を強調（詳細スライドの 3 枚カードのうち「嬉しい点」を主役の見た目にする）
- 注目のアップデート（--featured の採点で最大 N 件）を表紙の直後に再掲
- 各セクションの先頭に扉スライド（注目のアップデート／UPDATE Points／Weekly Topics／Appendix）を入れる
- 詳細スライドの本文を、枠の余白に合わせて大きくする（同じ段の枠は同じ大きさにそろえる。用語の見出しは折り返さないよう元の大きさ）
- PowerPoint のセクションを 表紙／注目のアップデート／(目次)／UPDATE Points と Weekly Topics／Appendix／裏表紙 に設定
何度実行しても同じ結果になる（既存の注目スライドは作り直す）。

Input contract: detail slides carry speaker notes that start with 【原題】 and hold 【分類】 【掲載日】 【発表元】 【根拠】 fields;
the last slide is the ending slide. Geometry constants are tuned to that slide family; see references/finalize-and-featured.md.
--featured is a JSON file, or a Markdown file whose first ```json block is the scoring config (see assets/featured.template.md).
--profile is optional: its `profile.usedHeading` / `profile.focusHeading` sections feed the in-use and focus scoring.
"""
import argparse, copy, json, re, sys, uuid
from datetime import date
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.dml.color import RGBColor
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8'); sys.stderr.reconfigure(encoding='utf-8')
ap=argparse.ArgumentParser()
for a in ('--deck','--featured','--meeting','--out'): ap.add_argument(a,required=True)
ap.add_argument('--profile')
A=ap.parse_args()
NSA='http://schemas.openxmlformats.org/drawingml/2006/main'
NSR='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
NSP='http://schemas.openxmlformats.org/presentationml/2006/main'
P14='http://schemas.microsoft.com/office/powerpoint/2010/main'
_raw=open(A.featured,encoding='utf-8').read()
CFG=json.loads(_raw) if A.featured.lower().endswith('.json') else json.loads(re.search(r'```json\n(.*?)\n```',_raw,re.S).group(1))
MEET=date.fromisoformat(A.meeting)
# sectionOrder: weekly-first (skill default) or points-first
POINTS_FIRST=CFG.get('sectionOrder','weekly-first')=='points-first'
PROFILE_CFG=CFG.get('profile',{})

# ---------- profile ----------
prof=open(A.profile,encoding='utf-8').read() if A.profile else ''
def section(title):
    m=re.search(r'###\s*'+re.escape(title)+r'[^\n]*\n(.*?)(?=\n###|\n---|\Z)',prof,re.S); return m.group(1) if m else ''
USED=[]   # (service, regex)
for line in section(PROFILE_CFG.get('usedHeading','利用確定')).splitlines():
    c=[x.strip() for x in line.strip().strip('|').split('|')]
    if len(c)>=2 and c[0] and not c[0].startswith('-') and c[0]!='サービス':
        USED.append((c[0],c[1].strip('`').replace('、','|')))
FOCUS=[]  # (label, regex)
for line in section(PROFILE_CFG.get('focusHeading','注目している技術・領域')).splitlines():
    m=re.match(r'\s*-\s*(.+?)（照合:\s*(.+?)）',line)
    if m: FOCUS.append((m.group(1),m.group(2).replace('、','|')))

prs=Presentation(A.deck)
S=list(prs.slides)
def notes_of(s): return s.notes_slide.notes_text_frame.text if s.has_notes_slide and s.notes_slide.notes_text_frame else ''
def first_text(s):
    for sh in s.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip(): return sh.text_frame.text.strip()
    return ''
# drop previously generated featured slides (idempotent)
lst=prs.slides._sldIdLst
for sid,s in list(zip(list(lst),S)):
    if notes_of(s).startswith(('【注目のアップデート】','【セクション扉】')):
        prs.part.drop_rel(sid.get('{%s}id'%NSR)); lst.remove(sid)
S=list(prs.slides)
COVER,END=S[0],S[-1]
NSR_ID='{%s}id'%NSR
SID={id(sl._element):sid.get('id') for sid,sl in zip(list(prs.slides._sldIdLst),S)}
SECT={}
_ext=prs.part._element.find('{%s}extLst'%NSP)
if _ext is not None:
    for sec in _ext.iter('{%s}section'%P14):
        for x in sec.iter('{%s}sldId'%P14): SECT[x.get('id')]=sec.get('name')
TOC=[s for s in S if first_text(s).startswith('目次')]
POINTS=[s for s in S if first_text(s).startswith('UPDATE Points')]
DETAIL=[s for s in S if notes_of(s).startswith('【原題】')]
if not DETAIL: sys.exit('No detail slides found: speaker notes must start with 【原題】 (see Input contract).')

def label_shape(s,labels):
    for sh in s.shapes:
        if sh.has_text_frame and sh.text_frame.paragraphs and sh.text_frame.paragraphs[0].text.strip() in labels and len(sh.text_frame.paragraphs)>1: return sh
def bg_of(s,tsh):
    best=None
    for sh in s.shapes:
        if sh is tsh or (sh.has_text_frame and sh.text_frame.text.strip()): continue
        if sh.left<=tsh.left and sh.top<=tsh.top and sh.left+sh.width>=tsh.left+tsh.width and sh.top+sh.height>=tsh.top+tsh.height:
            if best is None or sh.width*sh.height<best.width*best.height: best=sh
    return best
def stamp_of(s):
    c=[sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip() and sh.top>6100000 and sh.left>8400000]
    return c[0] if c else None
def at(s,x,y):
    for sh in s.shapes:
        if sh.left==x and sh.top==y: return sh
def field(t,k):
    m=re.search(r'【'+k+r'】\n(.*?)(?=\n【|\Z)',t,re.S); return m.group(1).strip() if m else ''

# ---------- 1. 嬉しい点の強調 ----------
def style_card(bg,fill,line,w):
    sp=bg._element.spPr
    for e in sp.findall('{%s}solidFill'%NSA)+sp.findall('{%s}ln'%NSA): sp.remove(e)
    f=etree.SubElement(sp,'{%s}solidFill'%NSA); etree.SubElement(f,'{%s}srgbClr'%NSA,val=fill)
    ln=etree.SubElement(sp,'{%s}ln'%NSA,w=str(w)); lf=etree.SubElement(ln,'{%s}solidFill'%NSA); etree.SubElement(lf,'{%s}srgbClr'%NSA,val=line)
    etree.SubElement(ln,'{%s}prstDash'%NSA,val='solid')
def set_runs(par,size=None,bold=None,color=None,text=None):
    rs=par.runs
    if text is not None and rs:
        rs[0].text=text
        for r in rs[1:]: r._r.getparent().remove(r._r)
        rs=par.runs
    for r in rs:
        if size: r.font.size=Pt(size)
        if bold is not None: r.font.bold=bold
        if color: r.font.color.rgb=RGBColor.from_string(color)
def wlen(s): return sum(0.55 if ord(c)<256 else 1.0 for c in s)
emph=0
for s in DETAIL:
    who_t=label_shape(s,('誰に関係するか',)); ben_t=label_shape(s,('嬉しい点','お客様にとって嬉しい点'))
    if not (who_t and ben_t): continue   # 廃止スライド（変わること）は対象外
    bb,wb=bg_of(s,ben_t),bg_of(s,who_t)
    if bb is not None: style_card(bb,'FFF4D6','E8A100',28575)
    if wb is not None: style_card(wb,'FFFFFF','C9D4E6',15875)
    p0,p1=ben_t.text_frame.paragraphs[0],ben_t.text_frame.paragraphs[1]
    set_runs(p0,size=10,bold=True,color='9A5B00',text='お客様にとって嬉しい点')
    v=' '.join(p.text for p in ben_t.text_frame.paragraphs[1:])
    for p in ben_t.text_frame.paragraphs[1:]: set_runs(p,size=13 if wlen(v)<=44 else 12,bold=True,color='0B2A4A')
    for p in who_t.text_frame.paragraphs[1:]: set_runs(p,bold=False)
    emph+=1

# ---------- 1.5 文字を余白に合わせて大きくする ----------
import math
CARD_LABELS=('誰に関係するか','嬉しい点','お客様にとって嬉しい点','対応の要否','変わること（嬉しくない変更）')
def ins(sh,k,default):
    v=sh.text_frame._txBody.bodyPr.get(k); return int(v)/12700 if v is not None else default
def est_h(sh,f,width_pt):
    h=0
    for p in sh.text_frame.paragraphs:
        sizes=[r.font.size.pt for r in p.runs if r.font.size] or [12]
        sz=max(sizes)*f; txt=p.text
        if not txt.strip(): h+=sz*0.6; continue
        w=sum(0.55 if ord(c)<256 else 1.0 for c in txt)*sz+ (sz*1.2 if p._p.find('{%s}pPr/{%s}buChar'%(NSA,NSA)) is not None or txt.startswith('•') else sz*0.8)
        h+=math.ceil(w/max(width_pt,1))*sz*1.22+sz*0.2
    return h
def lines_of(txt,sz,width_pt): return math.ceil(sum(0.62 if ord(c)<256 else 1.0 for c in txt)*sz/max(width_pt*0.9,1))
def fit_factor(sh,box_h,cap):
    sizes=[r.font.size.pt for p in sh.text_frame.paragraphs for r in p.runs if r.font.size]
    if not sizes: return 1.0
    width_pt=(sh.width/12700-ins(sh,'lIns',7.2)-ins(sh,'rIns',7.2))*0.97
    avail=box_h/12700-ins(sh,'tIns',3.6)-ins(sh,'bIns',3.6)
    terms=[p for p in sh.text_frame.paragraphs if '〔' in p.text]
    def ok(f):
        if max(sizes)*f>cap or est_h(sh,f,width_pt)>avail: return False
        for p in terms:   # 用語の見出し行は 1 行に収める
            sz=max([r.font.size.pt for r in p.runs if r.font.size] or [12])
            if lines_of(p.text,sz,width_pt)==1 and lines_of(p.text,sz*f,width_pt)>1: return False
        return True
    f=1.0
    while ok(f+0.05): f+=0.05
    return f
def apply_factor(sh,f,skip_terms=False):
    for p in sh.text_frame.paragraphs:
        if skip_terms and '〔' in p.text: continue
        for r in p.runs:
            if r.font.size: r.font.size=Pt(round(r.font.size.pt*f*2)/2)
grown=0
for s in DETAIL:
    cand=[]
    for sh in list(s.shapes):
        if not sh.has_text_frame or not sh.text_frame.text.strip(): continue
        if sh.top<1250000 or sh.top>=6090000: continue
        ps=sh.text_frame.paragraphs; first=ps[0].text.strip()
        if first in CARD_LABELS:
            # カード: 見出しはそのまま、本文を枠いっぱいまで（最大 15pt）
            lab=ps[0].runs[0].font.size.pt if ps[0].runs and ps[0].runs[0].font.size else 9
            width_pt=sh.width/12700-ins(sh,'lIns',7.2)-ins(sh,'rIns',7.2)
            avail=sh.height/12700-ins(sh,'tIns',3.6)-ins(sh,'bIns',3.6)-lab*1.3
            cur=max([r.font.size.pt for p in ps[1:] for r in p.runs if r.font.size] or [11.5])
            best=cur; sz=cur
            while sz+0.5<=15:
                sz+=0.5; txt=' '.join(p.text for p in ps[1:])
                lines=math.ceil(sum(0.55 if ord(c)<256 else 1.0 for c in txt)*sz/(width_pt*0.93))
                if lines*sz*1.25<=avail: best=sz
                else: break
            if best>cur:
                for p in ps[1:]:
                    for r in p.runs: r.font.size=Pt(best)
                grown+=1
            continue
        if len(ps)==1 and len(first)<=16 and '\n' not in sh.text_frame.text: continue   # 見出し
        cont=bg_of(s,sh)
        if cont is not None:
            bottom=cont.top+cont.height-45720
            if bottom>sh.top+sh.height: sh.height=bottom-sh.top
        sh.text_frame._txBody.bodyPr.set('anchor','t')
        gloss=any('〔' in p.text for p in ps)
        cand.append((sh,fit_factor(sh,sh.height,15 if gloss else 17),max([r.font.size.pt for p in ps for r in p.runs if r.font.size] or [0]),gloss))
    # 同じ段に並ぶ枠（仕組み・設定の流れ／前提・違い・使いどころ）は同じ大きさにそろえる
    rows={}
    for sh,fa,base,gloss in cand:
        if gloss:
            # 用語ミニ解説: 見出し（用語〔種類〕）は折り返さないよう元の大きさのまま、説明文だけ大きくする（最大 14.5pt）
            descs=[r.font.size.pt for p in sh.text_frame.paragraphs if '〔' not in p.text for r in p.runs if r.font.size]
            if descs:
                b=max(descs); tgt=min(14.5,b*fa)
                if tgt>b: apply_factor(sh,tgt/b,skip_terms=True); grown+=1
            continue
        key=sh.height if sh.height>0 else 0
        rows.setdefault(('r',round(sh.top/200000) if sh.width<3000000 else 'wide',key if sh.width<3000000 else 0),[]).append((sh,fa,base))
    for grp in rows.values():
        target=min(base*fa for sh,fa,base in grp if base) if any(b for _,_,b in grp) else 0
        for sh,fa,base in grp:
            if base and target>base:
                apply_factor(sh,target/base); grown+=1

# ---------- 2. 採点 ----------
STATUSES=('GA','Preview','廃止','アナウンス')
def info(s):
    t=notes_of(s); cl=field(t,'分類'); sh_=list(s.shapes)
    st=next((x.text_frame.text.strip() for x in sh_ if x.has_text_frame and x.text_frame.text.strip() in STATUSES and x.top<800000),'')
    m=re.match(r'(.*?)（(.*?)）／(.*)',cl)
    if m: cat,st2,pl=m.groups(); st=st or st2
    else:
        foot=next((p.text for x in sh_ if x.has_text_frame for p in x.text_frame.paragraphs if p.text.startswith('分類')),'')
        cat=re.sub(r'^分類[:：]\s*','',foot).split('｜')[0].strip() or 'その他'
        pl='Appendix' if SECT.get(SID.get(id(s._element)),'').startswith('Appendix') else ('本編・非表示' if s._element.get('show')=='0' else '本編')
    hidden=s._element.get('show')=='0'
    g=3 if pl.startswith('Appendix') else (2 if ('非表示' in pl or hidden) else (0 if st=='廃止' else 1))
    stamp=stamp_of(s); region=stamp.text_frame.paragraphs[0].text if stamp else ''
    ben=label_shape(s,('嬉しい点','お客様にとって嬉しい点')); who=label_shape(s,('誰に関係するか',))
    tx=lambda x:(' '.join(p.text for p in x.text_frame.paragraphs[1:]) if x else '')
    sub=sh_[1].text_frame.text if len(sh_)>1 and sh_[1].has_text_frame else ''
    posted=field(t,'掲載日') or field(t,'発表日時 UTC')[:10]
    body=' '.join(x.text_frame.text for x in sh_ if x.has_text_frame)
    return dict(slide=s,title=sh_[0].text_frame.text,cat=cat,status=st,g=g,region=region,
        posted=posted,orig=field(t,'原題'),id=(field(t,'発表元').split('=')[-1]),
        benefit=tx(ben),who=tx(who),
        text=' '.join([field(t,'原題'),sh_[0].text_frame.text,sub,tx(ben),tx(who)]),
        datesrc=(stamp.text_frame.text if stamp else '')+' '+t,
        mech=tx(ben)+' '+sub,evidence=field(t,'根拠')+' '+t)
J_FULL=tuple(CFG.get('japanFullPrefixes',('東日本・西日本','日本含む','東日本・西日本を含む','グローバル','リージョンに依存しない','全リージョンが対象','サービス：東日本・西日本')))
J_HALF=tuple(CFG.get('japanHalfPrefixes',('東日本','西日本','サービス：東日本','サービス：西日本')))
J_NONE=tuple(CFG.get('japanUnavailablePrefixes',('日本：未提供','日本リージョン未対応')))
def score(d):
    pts=[]; r=d['region']; jp=0
    if r.startswith(J_FULL): jp=2
    elif r.startswith(J_HALF): jp=1
    if d['status']=='廃止':
        svc=[n for n,rx in USED if re.search(rx,d['orig']+' '+d['title'],re.I)]
        m=re.search(r'(\d{4})[/年-](\d{1,2})[/月-](\d{1,2})',d['datesrc'])
        within=False
        if m:
            end=date(int(m.group(1)),int(m.group(2)),int(m.group(3))); within=(end-MEET).days<=365
        if not (svc and within): return None,[]
        pts.append(('利用確定サービスの廃止（'+'・'.join(svc)+'）で 1 年以内に終了',4))
    else:
        if d['status']=='Preview' and r.startswith(J_NONE): return None,[]
        if CFG.get('excludeTitle') and re.search(CFG['excludeTitle'],d['title']) and not re.search('日本',d['title']): return None,[]
        if d['status']=='GA': pts.append(('GA',2))
        elif d['status']=='アナウンス': pts.append(('お知らせ',1))
        elif jp: pts.append(('Preview（日本で試せる）',1))
    if jp: pts.append(('日本ですぐ使える（'+r+'）',jp))
    svc=[n for n,rx in USED if re.search(rx,d['text'],re.I)]
    if svc and d['status']!='廃止': pts.append(('利用中サービス（'+'・'.join(svc)+'）',2))
    tr=[x['name'] for x in CFG['trends'] if re.search(x['re'],d['text'],re.I)]
    if tr: pts.append(('世の中のトレンド：'+tr[0],CFG.get('trendPoints',2)))
    if re.search(CFG['official'],d['evidence']+' '+d['text']): pts.append(('公式ブログ・Ignite で発表',1))
    fo=[n for n,rx in FOCUS if re.search(rx,d['text'],re.I)]
    if fo: pts.append(('定例で話題のテーマ（'+fo[0]+'）',2))
    if re.search(CFG['noAction'],d['mech']): pts.append(('何もしなくても効く・既定の動作',1))
    return sum(p for _,p in pts),pts
cands=[]
for s in DETAIL:
    d=info(s)
    if d['g']>1: continue
    sc,pts=score(d)
    if sc is None: continue
    d['score'],d['pts']=sc,pts; cands.append(d)
cands.sort(key=lambda d:(-(d['status']=='廃止'),-d['score'],d['status']!='GA',''.join(chr(0x10FFFF-ord(c)) for c in d['posted'])))
pick=[]; per={}
for d in cands:
    if len(pick)>=CFG['max']: break
    if per.get(d['cat'],0)>=CFG['perCategory']: continue
    pick.append(d); per[d['cat']]=per.get(d['cat'],0)+1

# ---------- 3. 再掲スライド ----------
from pptx.opc.packuri import PackURI
def _rename(part,kind):
    names=[str(p.partname) for p in prs.part.package.iter_parts() if p is not part]
    n=1
    while f'/ppt/{kind}s/{kind}{n}.xml' in names: n+=1
    part.partname=PackURI(f'/ppt/{kind}s/{kind}{n}.xml')
def dup(src):
    new=prs.slides.add_slide(src.slide_layout)
    _rename(new.part,'slide')
    for shp in list(new.shapes): shp._element.getparent().remove(shp._element)
    for el in src.shapes._spTree.iterchildren():
        if el.tag.split('}')[1] in ('sp','grpSp','cxnSp','pic','graphicFrame'): new.shapes._spTree.append(copy.deepcopy(el))
    for h in new._element.iter('{%s}hlinkClick'%NSA):
        rid=h.get('{%s}id'%NSR)
        if rid and rid in src.part.rels:
            h.set('{%s}id'%NSR,new.part.relate_to(src.part.rels[rid].target_ref,RT.HYPERLINK,is_external=True))
    return new
CIRC='①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮'
featured=[]
for k,d in enumerate(pick):
    s=dup(d['slide']); s._element.attrib.pop('show',None)
    tb=s.shapes.add_textbox(Emu(320040),Emu(18288),Emu(4572000),Emu(201168))
    tf=tb.text_frame; tf.margin_top=tf.margin_bottom=0
    r=tf.paragraphs[0].add_run(); r.text=f'注目のアップデート {CIRC[k]}'
    r.font.size=Pt(10); r.font.bold=True; r.font.color.rgb=RGBColor.from_string('9A5B00')
    why='\n'.join(f'・{n}（+{p}）' for n,p in d['pts'])
    ns=s.notes_slide; _rename(ns.part,'notesSlide'); sp=ns._element.cSld.spTree; sp.getparent().replace(sp,copy.deepcopy(d['slide'].notes_slide._element.cSld.spTree))
    s.notes_slide.notes_text_frame.text=(f"【注目のアップデート】{k+1}/{len(pick)}（本編と同じ内容の再掲）\n【注目に選んだ理由】合計 {d['score']} 点\n{why}\n"+notes_of(d['slide']))
    featured.append(s)

# ---------- 3.5 セクション扉 ----------
def divider(title,sub,hidden=False):
    s=dup(END); sh=[x for x in s.shapes if x.has_text_frame][0]
    bg=END._element.cSld.find('{%s}bg'%NSP)
    if bg is not None:
        old=s._element.cSld.find('{%s}bg'%NSP)
        if old is not None: s._element.cSld.remove(old)
        s._element.cSld.insert(0,copy.deepcopy(bg))
    set_runs(sh.text_frame.paragraphs[0],text=title)
    tb=s.shapes.add_textbox(Emu(sh.left),Emu(sh.top+sh.height+91440),Emu(sh.width),Emu(640080))
    r=tb.text_frame.paragraphs[0].add_run(); r.text=sub; r.font.size=Pt(20); r.font.color.rgb=RGBColor.from_string('FFFFFF')
    tb.text_frame.word_wrap=True
    ns=s.notes_slide; _rename(ns.part,'notesSlide'); sp=ns._element.cSld.spTree; sp.getparent().replace(sp,copy.deepcopy(END.notes_slide._element.cSld.spTree))
    s.notes_slide.notes_text_frame.text=f'【セクション扉】{title}'
    if hidden: s._element.set('show','0')
    else: s._element.attrib.pop('show',None)
    return s
WK=[s for s in DETAIL if info(s)['g']<3]; AP=[s for s in DETAIL if info(s)['g']==3]
D_FEAT=divider('注目のアップデート',f'今月とくにお伝えしたいアップデート（{len(featured)} 件）')
D_PTS=divider('UPDATE Points',f'今月のアップデート一覧（全 {len(DETAIL)} 件）')
D_WK=divider('Weekly Topics','アップデートの詳細')
D_AP=divider('Appendix','参考情報',hidden=True) if AP else None

# ---------- 4. 並べ替えとセクション ----------
lst=prs.slides._sldIdLst; ids=list(lst)
idmap={id(sl._element):sid for sid,sl in zip(ids,list(prs.slides))}
groups=[('表紙',[COVER]),('注目のアップデート',[D_FEAT]+featured)]+([('目次',TOC)] if TOC else [])
_pts=('UPDATE Points',[D_PTS]+POINTS); _wk=('Weekly Topics',[D_WK]+WK)
groups+=[_pts,_wk] if POINTS_FIRST else [_wk,_pts]
groups+=([('Appendix',[D_AP]+AP)] if AP else [])+[('裏表紙',[END])]
order=[idmap[id(s._element)] for _,g in groups for s in g]
assert len(order)==len(ids) and len(set(map(id,order)))==len(ids), (len(order),len(ids))
for sid in ids: lst.remove(sid)
for sid in order: lst.append(sid)
pres=prs.part._element
ext=pres.find('{%s}extLst'%NSP)
if ext is None: ext=etree.SubElement(pres,'{%s}extLst'%NSP)
for e in ext.findall('{%s}ext'%NSP):
    if e.get('uri')=='{521415D9-36F7-43E2-AB2F-B90AF26B5E84}': ext.remove(e)
e=etree.SubElement(ext,'{%s}ext'%NSP,uri='{521415D9-36F7-43E2-AB2F-B90AF26B5E84}')
sl=etree.SubElement(e,'{%s}sectionLst'%P14,nsmap={'p14':P14})
for name,g in groups:
    sec=etree.SubElement(sl,'{%s}section'%P14,name=name,id='{%s}'%str(uuid.uuid4()).upper())
    il=etree.SubElement(sec,'{%s}sldIdLst'%P14)
    for s in g: etree.SubElement(il,'{%s}sldId'%P14,id=idmap[id(s._element)].get('id'))
ext.getparent().remove(ext); pres.append(ext)   # extLst must be last

# ---------- 5. 表紙ノート ----------
cn=COVER.notes_slide.notes_text_frame
base=re.sub(r'\n?【注目のアップデート】.*','',cn.text,flags=re.S)
cn.text=base+'\n【注目のアップデート】選定基準は注目のアップデートの設定ファイル。\n'+'\n'.join(f"{CIRC[k]} {d['title']}（{d['status']}・{d['score']} 点）" for k,d in enumerate(pick))
prs.save(A.out)
print(json.dumps(dict(emphasized=emph,grown=grown,featured=[(d['id'],d['title'],d['status'],d['cat'],d['score'],[n for n,_ in d['pts']]) for d in pick],
    top10=[(d['title'],d['score'],d['cat']) for d in cands[:12]],used=USED,focus=FOCUS,sections=[(n,len(g)) for n,g in groups]),ensure_ascii=False,indent=0))
