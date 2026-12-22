// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
'use strict'
const fs=require('node:fs'), crypto=require('node:crypto')
const cfg=JSON.parse(fs.readFileSync('job.json','utf8'))
const wait=ms=>new Promise(r=>setTimeout(r,ms))
const fail=message=>{throw new Error(message)}
const result={ok:false,frames:[]}
const finish=()=>{fs.writeFileSync('result.json',JSON.stringify(result));process.exit(result.ok?0:2)}
let socket,seq=0
async function call(method,params={}){
  const id=++seq
  return new Promise((resolve,reject)=>{
    const fn=({data})=>{
      const msg=JSON.parse(data)
      if(msg.id!==id)return
      socket.removeEventListener('message',fn)
      clearTimeout(timer)
      if(msg.error)reject(new Error('cdp_'+method))
      else resolve(msg.result)
    }
    const timer=setTimeout(()=>reject(new Error('timeout_'+method)),6500)
    socket.addEventListener('message',fn)
    socket.send(JSON.stringify({id,method,params}))
  })
}
async function inspect(){
  const res=await call('Runtime.evaluate',{expression:'('+snapshot.toString()+')('+JSON.stringify(cfg.click)+','+JSON.stringify(cfg.expect)+')',returnByValue:true})
  if(!res.result.value)fail('no_view')
  return res.result.value
}
function snapshot(click,expect){
  const visible=e=>!!(e&&e.getClientRects().length&&e.offsetWidth&&e.offsetHeight&&getComputedStyle(e).visibility!=='hidden')
  const all=s=>Array.from(document.querySelectorAll(s)).filter(visible)
  const nodes=all('[role],button,input,textarea,select').slice(0,160).map(el=>{
    const {x,y,width,height}=el.getBoundingClientRect()
    return {role:el.getAttribute('role')||el.tagName,label:(el.getAttribute('aria-label')||el.querySelector('[aria-label]')?.getAttribute('aria-label')||el.querySelector('.codicon')?.className||'').slice(0,80),rect:[x,y,width,height].map(Math.round)}
  })
  const text=document.body.innerText
  const candidates=[]
  if(click){
    for(const el of all('button,a,span,div,[role=button],[role=menuitem]')){
      if(el.closest('input,textarea,[contenteditable=true],[aria-disabled=true],:disabled'))continue
      if(el.innerText?.trim()!==click||Array.from(el.children).some(c=>c.innerText?.trim()===click))continue
      const {x,y,width,height}=el.getBoundingClientRect()
      if(el.contains(document.elementFromPoint(x+width/2,y+height/2)))candidates.push({rect:[x,y,width,height]})
    }
  }
  return {candidates,verifiedClick:!!expect&&text.includes(expect),ready:document.readyState==='complete',width:innerWidth,height:innerHeight,
    workbench:!!all('.monaco-workbench').length,dialog:!!all('[role=dialog],dialog[open],input[type=password]').length,
    search:!!all('.search-view,.search-view-container,.search-widget').length,
    explorer:!!all('.explorer-folders-view,.explorer-viewlet,.explorer-view').length,
    chat:!!all('.interactive-session,.chat-input-container,.chat-widget,.chat-view-container').length,
    copilotMenu:nodes.some(n=>n.role==='menuitem'&&n.label==='Open Chat')&&nodes.some(n=>n.role==='menuitem'&&n.label.includes('Copilot')),
    copilot:/\bCopilot\b/i.test(text),signIn:/sign in to (use|enable|access|try|github)|sign in with github/i.test(text),
    nodes}
}
async function pages(){
  const response=await fetch('http://127.0.0.1:'+cfg.port+'/json/list',{redirect:'error',signal:AbortSignal.timeout(2500)})
  return (await response.json()).filter(t=>t.type==='page')
}
async function main(){
  const targets=await pages()
  result.pageCount=targets.length
  if(targets.length!==1)fail('ambiguous_page')
  const t=targets[0],url=new URL(t.url)
  if(cfg.mode==='vscode' ? !(url.protocol==='vscode-file:'&&url.hostname==='vscode-app'&&/\/workbench(?:-dev)?\.html$/.test(url.pathname)) : url.protocol!=='file:'&&url.protocol!=='app:'||url.href.split(/[?#]/)[0]!==cfg.url)fail('unexpected_page')
  const endpoint=new URL(t.webSocketDebuggerUrl)
  if(endpoint.origin!=='ws://127.0.0.1:'+cfg.port||endpoint.pathname!=='/devtools/page/'+t.id)fail('invalid_socket')
  socket=new WebSocket(endpoint)
  await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=()=>reject(new Error('socket_failed'))})
  await wait(2300)
  for(const [i,action] of ['initial',...cfg.actions].entries()){
    const current=await pages()
    if(current.length!==1||current[0].id!==t.id||current[0].url!==t.url)fail('changed_target')
    let view=await inspect()
    if(!view.ready||cfg.mode==='vscode'&&!view.workbench)fail('not_ready')
    if(view.dialog||view.signIn)fail(view.signIn?'sign_in_required':'dialog_detected')
    if(i){
      if(action==='verifiedClick'&&view.verifiedClick)fail('already_visible')
      if(action!=='verifiedClick'&&view[action])fail('already_visible')
      const matches=action==='verifiedClick'?view.candidates:view.nodes.filter(n=>['chat','copilotMenu'].includes(action)?n.role==='button'&&n.label==='Chat':
        n.role==='tab'&&(n.label.toLowerCase().startsWith(action)||n.label.includes('codicon-'+action)))
      if(matches.length!==1)fail('selector_'+action)
      const click=async node=>{
        const [left,top,w,h]=node.rect
        const x=left+w/2,y=top+h/2
        for(const type of ['mouseMoved','mousePressed','mouseReleased']){
          await call('Input.dispatchMouseEvent',{x,y,type,button:type==='mouseMoved'?'none':'left',clickCount:1})
        }
      }
      await click(matches[0])
      if(action==='chat'){
        await wait(450)
        const menu=await inspect()
        if(menu.dialog||menu.signIn)fail('interaction_required')
        const item=menu.nodes.filter(n=>n.role==='menuitem'&&n.label==='Open Chat')
        if(item.length===1)await click(item[0])
      }
      for(let n=0;n<24;n++){
        await wait(200);view=await inspect()
        if(view.dialog||view.signIn)fail(view.signIn?'sign_in_required':'dialog_detected')
        if(view[action])break
      }
      await wait(600)
      view=await inspect()
    }
    if(view.dialog||view.signIn)fail(view.signIn?'sign_in_required':'dialog_detected')
    if(i&&action==='verifiedClick'&&!view.verifiedClick)fail('missing_expected_text')
    const end=await pages()
    if(end.length!==1||end[0].id!==t.id||end[0].url!==t.url)fail('changed_target')
    // Flush a potentially stale compositor frame on an occluded desktop.
    await call('Page.captureScreenshot',{format:'png'})
    await wait(420)
    const png=Buffer.from((await call('Page.captureScreenshot',{format:'png'})).data,'base64')
    const post=await inspect()
    if(post.dialog||post.signIn||i&&!post[action])fail('unstable_view')
    fs.writeFileSync(i+'.png',png)
    result.frames.push({action,...view,sha256:crypto.createHash('sha256').update(png).digest('hex')})
    if(i&&!view[action])fail('missing_'+action)
  }
  result.ok=true
}
main().catch(e=>{result.error=/^[\w.]+$/.test(e.message)?e.message:'driver_error'}).finally(finish)
