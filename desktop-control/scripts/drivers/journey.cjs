// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
const {app,BrowserWindow,session,dialog} = require('electron')
const fs=require('node:fs'), path=require('node:path')
const cfg=JSON.parse(fs.readFileSync('job.json','utf8'))
const wait=ms=>new Promise(r=>setTimeout(r,ms))
const origin='https://offline.invalid'
const fail=err=>fs.writeFileSync('failed',String(err.message||err).slice(0,100))
process.on('uncaughtException',fail)
process.on('unhandledRejection',fail)
dialog.showErrorBox=()=>fail('host_error')
app.disableHardwareAcceleration()
app.setPath('userData',path.resolve('profile'))
app.setPath('sessionData',path.resolve('profile'))
app.commandLine.appendSwitch('force-device-scale-factor',String(cfg.scale))
app.on('window-all-closed',()=>app.quit())
let win
function probe(selector) {
  if (document.querySelector('input[type=password i],iframe,object,embed')) return {protected:true}
  const all=[...document.querySelectorAll(selector)]
  const nodes=all.filter(el=>el.getClientRects().length && getComputedStyle(el).visibility==='visible')
  return {size:[innerWidth,innerHeight],documentWidth:document.documentElement.scrollWidth,nodes:nodes.slice(0,150).map(el=>{
    const r=el.getBoundingClientRect(), x=Math.floor(r.left+r.width/2),y=Math.floor(r.top+r.height/2)
    const style=getComputedStyle(el)
    const parent=el.parentElement?.getBoundingClientRect()
    return {role:el.getAttribute('role')||el.tagName,id:el.id,
      parentBox:parent?[parent.left,parent.top,parent.width,parent.height].map(Math.round):null,
      label:(el.getAttribute('aria-label')||el.title||el.innerText||el.placeholder||'').slice(0,80),
      x,y,box:[r.left,r.top,r.width,r.height].map(Math.round),disabled:!!el.disabled,
      outside:r.left<-.5||r.right>innerWidth+.5||r.top<-.5||r.bottom>innerHeight+.5,
      clipped:style.overflowX==='hidden' && el.scrollWidth>el.clientWidth+1,
      truncated:el.tagName==='BUTTON' && [...el.querySelectorAll('div,span')].some(item=>
        item.textContent.trim() && getComputedStyle(item).overflowX==='hidden' && item.scrollWidth>item.clientWidth+1),
      spill:el.tagName==='BUTTON' && [...el.querySelectorAll('div,span')].some(item=>{
        const box=item.getBoundingClientRect()
        return box.width>0 && item.textContent.trim() && (box.right>r.right+1||box.left<r.left-1)
      }),
      covered:!el.contains(document.elementFromPoint(x,y))}
  })}
}
app.whenReady().then(async()=>{
  const ses=session.fromPartition('qa')
  ses.setPermissionRequestHandler((w,p,cb)=>cb(false))
  ses.setPermissionCheckHandler(()=>false)
  ses.on('will-download',e=>e.preventDefault())
  ses.webRequest.onBeforeRequest((d,cb)=>cb({cancel:!d.url.startsWith(origin+'/')&&!d.url.startsWith('data:')}))
  const mime={html:'text/html',css:'text/css',js:'text/javascript',png:'image/png',svg:'image/svg+xml',woff2:'font/woff2'}
  ses.protocol.handle('https',req=>{
    const url=new URL(req.url)
    const key=url.pathname==='/'?'index.html':url.pathname.slice(1)
    if(url.origin!==origin||req.method!=='GET'||!cfg.assets.includes(key))return new Response('',{status:403})
    return new Response(fs.readFileSync(path.join('site',key)),{headers:{
      'Content-Type':mime[key.split('.').pop()]+(/\.(html|css|js)$/i.test(key)?'; charset=utf-8':''),
      'Content-Security-Policy':"default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; connect-src 'none'"
    }})
  })
  win=new BrowserWindow({title:cfg.title,width:cfg.width,height:cfg.height,x:0,y:0,frame:false,
    show:false,resizable:false,webPreferences:{session:ses,nodeIntegration:false,sandbox:true,
      contextIsolation:true,devTools:false,backgroundThrottling:false,disableDialogs:true,spellcheck:false}})
  const web=win.webContents
  win.on('page-title-updated',e=>e.preventDefault())
  web.setWindowOpenHandler(()=>({action:'deny'}))
  web.on('will-navigate',e=>e.preventDefault())
  win.showInactive()
  while (!fs.existsSync('start')) await wait(40)
  await win.loadURL(origin+'/')
  win.setContentSize(cfg.width,cfg.height)
  const observe=async sel=>{
    const info=await web.executeJavaScript('('+probe.toString()+')('+JSON.stringify(sel)+')')
    if(info.protected||web.getURL()!==origin+'/')throw Error('protected_or_navigated')
    return info
  }
  const controls='button,input,textarea,select,canvas,[role=dialog],[data-qa]'
  const steps=[]
  const frames=[]
  let active=true
  async function snapshot(){
    const info=await observe(controls)
    const img=await web.capturePage()
    if(img.isEmpty())throw Error('empty_frame')
    const pixels=img.toBitmap(),colors=new Set()
    for(let i=0;i<pixels.length&&colors.size<5;i+=4)colors.add(pixels.readUInt32LE(i))
    if(colors.size<5)throw Error('blank_frame')
    return {img,info}
  }
  await wait(500)
  const video=async()=>{
    while(active && frames.length<160){
      const {img}=await snapshot()
      const name='v'+frames.length+'.png'
      fs.writeFileSync(name,img.toPNG())
      frames.push({name,time:Date.now()})
      await wait(160)
    }
  }
  const recording=cfg.video?video():Promise.resolve()
  for (let i=0;i<cfg.steps.length;i++){
    const s=cfg.steps[i]
    fs.writeFileSync('progress.json',JSON.stringify({step:i+1}))
    let hit=null
    if(s.op!=='capture'){
      const deadline=Date.now()+3500
      do {
        const {nodes}=await observe(s.selector)
        if(nodes.length>1)throw Error('ambiguous_'+i)
        hit=nodes[0]
        if(s.op==='absent'?!hit:hit && (s.op!=='text'||hit.label===s.value))break
        if(Date.now()>deadline)throw Error('assertion_'+i)
        await wait(70)
      }while(true)
      if(s.op==='reveal'){
        await web.executeJavaScript('document.querySelector('+JSON.stringify(s.selector)+').scrollIntoView({block:"center",behavior:"instant"})')
        await wait(300)
        const shown=await observe(s.selector)
        if(shown.nodes.length!==1||shown.nodes[0].outside||shown.nodes[0].covered)throw Error('not_reachable_'+i)
        hit=shown.nodes[0]
      }
      if(s.op==='fill'||s.op==='valid'){
        if(hit.disabled||hit.outside||hit.covered)throw Error('not_editable_'+i)
        const state=await web.executeJavaScript('('+function(sel,op,value){
          const el=document.querySelector(sel)
          if(!(el instanceof HTMLTextAreaElement || (el instanceof HTMLInputElement && el.type==='text'))||el.readOnly||el.disabled)return null
          if(op==='fill'){
            el.focus()
            el.select()
            document.execCommand('delete')
          }
          return {valid:el.validity.valid,length:el.value.length,focused:document.activeElement===el}
        }.toString()+')('+JSON.stringify(s.selector)+','+JSON.stringify(s.op)+')')
        if(!state||!state.focused)throw Error('unfocused_'+i)
        if(s.op==='fill' && s.value)await web.insertText(s.value)
        if(s.op==='valid' && (state.valid!==s.value||state.length!==s.length))throw Error('validation_'+i)
        hit.state=state
      }
      if(s.op==='click'||s.op==='pixel'){
        if(hit.disabled||hit.outside||hit.covered)throw Error('not_clickable_'+i)
        let {x,y}=hit
        if(s.op==='pixel'){
          const {img,info}=await snapshot()
          const raw=img.toBitmap(), dims=img.getSize()
          const width=Math.round(Math.sqrt(raw.length/4*dims.width/dims.height))
          const height=raw.length/4/width
          if(!Number.isInteger(height))throw Error('pixel_scale')
          const color=parseInt(s.value,16)
          const [l,t,w,h]=hit.box
          let n=0,sx=0,sy=0
          for(let j=0;j<height;j++)for(let k=0;k<width;k++){
            if((raw.readUInt32LE(4*(j*width+k))&0xffffff)!==color)continue
            const a=k*info.size[0]/width,b=j*info.size[1]/height
            if(a>=l&&a<l+w&&b>=t&&b<t+h){sx+=a;sy+=b;n++}
          }
          if(n<16)throw Error('marker_missing')
          x=Math.round(sx/n);y=Math.round(sy/n)
          const pos=4*(Math.round(y*height/info.size[1])*width+Math.round(x*width/info.size[0]))
          if((raw.readUInt32LE(pos)&0xffffff)!==color)throw Error('ambiguous_marker')
          hit.point=[x,y]
        }
        if(!await web.executeJavaScript('document.querySelector('+JSON.stringify(s.selector)+').contains(document.elementFromPoint('+x+','+y+'))'))throw Error('occluded')
        for(const type of ['mouseDown','mouseUp'])web.sendInputEvent({type,x,y,button:'left',clickCount:1})
      }
    }
    await wait(230)
    const {img,info}=await snapshot()
    fs.writeFileSync(i+'.png',img.toPNG())
    steps.push({op:s.op,hit,...info,scale:await web.executeJavaScript('devicePixelRatio')})
    fs.writeFileSync('progress.json',JSON.stringify({step:i+1,completed:true}))
  }
  active=false
  await recording
  fs.writeFileSync('result.json',JSON.stringify({steps,frames,version:process.versions.electron}))
  fs.writeFileSync('done','')
}).catch(fail)
