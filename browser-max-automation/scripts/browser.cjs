// Node 22+. Local, pre-authorized CDP target. No activation or automatic replay.
'use strict'
const fs = require('node:fs')
const {isAbsolute} = require('node:path')
const {setTimeout: sleep} = require('node:timers/promises')
const fail = code => { throw new Error(code) }
const check = (ok, code) => { if (!ok) fail(code) }
const actions = new Set(['inspect','find','read','wait','verify','click','fill','select','upload','capture'])
function parse(raw) {
  const data = Array.isArray(raw) ? raw : raw.steps
  check(Array.isArray(data) && data.length, 'steps_required')
  return data.map(v => {
    const s = typeof v === 'string' ? {action:'click',target:v} : v
    check(s && actions.has(s.action), 'bad_action')
    check(Object.keys(s).every(k=>['action','target','value','prior','expect','within','alternative','file','timeout','clip'].includes(k)), 'unknown_option')
    for (const key of ['target','expect','within','alternative','file'])
      if (key in s) check(typeof s[key]==='string' && s[key].trim(), 'empty_'+key)
    if (['find','click','fill','select','upload'].includes(s.action)) check(s.target,'target_required')
    if (['verify','wait'].includes(s.action)) check(s.expect,'expect_required')
    if (['fill','select'].includes(s.action)) check(typeof s.value==='string','value_required')
    if (s.timeout!==undefined) check(Number.isFinite(s.timeout)&&s.timeout>0 && s.timeout<=60000,'bad_timeout')
    if (s.action==='upload') check(isAbsolute(s.file)&&fs.statSync(s.file).isFile(),'bad_attachment')
    if (s.action==='capture') {
      check(isAbsolute(s.file)&&!fs.existsSync(s.file),'new_capture_path_required')
      if (s.clip) check(['x','y','width','height'].every(k=>Number.isFinite(s.clip[k]) && s.clip[k]>=(['x','y'].includes(k)?0:1)), 'bad_clip')
    }
    return s
  })
}
async function connect(t) {
  check(/^http:\/\/(127\.0\.0\.1|localhost|\[::1\]):\d+\/?$/.test(t.endpoint),'local_endpoint_required')
  check(t.target_id && t.url && /^(https?|file):/.test(t.url),'missing_binding')
  const root=new URL(t.endpoint)
  const res=await fetch(new URL('/json/list',root),{signal:AbortSignal.timeout(4000),redirect:'error'})
  check(res.ok,'endpoint_unavailable')
  const hits=(await res.json()).filter(x=>x.type==='page' && x.id===t.target_id && x.url===t.url && (!t.title||x.title===t.title))
  check(hits.length===1,'binding_mismatch')
  const url=new URL(hits[0].webSocketDebuggerUrl)
  check(url.protocol==='ws:' && url.host===root.host && url.pathname==='/devtools/page/'+t.target_id,'socket_mismatch')
  const socket=new WebSocket(url)
  let id=0
  const calls=new Map()
  socket.onmessage=e=>{
    const v=JSON.parse(e.data)
    if(calls.has(v.id)) calls.get(v.id)(v)
  }
  await new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>{socket.close();reject(Error('socket_timeout'))},4000)
    socket.onopen=()=>{clearTimeout(timer);resolve()}
    socket.onerror=()=>{clearTimeout(timer);reject(Error('connection_failed'))}
  })
  function call(method,params={}){
    return new Promise((resolve,reject)=>{
      const seq=++id
      const timer=setTimeout(()=>{calls.delete(seq);reject(Error('timeout_'+method))},6000)
      calls.set(seq,r=>{
        clearTimeout(timer);calls.delete(seq)
        if (r.error) reject(Error('failed_'+method))
        else resolve(r.result)
      })
      socket.send(JSON.stringify({id:seq,method,params}))
    })
  }
  return {call,close:()=>socket.close()}
}
// Runs in a separate JS world. Only rendered text and the requested control are inspected.
function observe(q) {
  const norm=x=>(x||'').replace(/\s+/g,' ').trim()
  const visible=e=>e.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}) && e.getClientRects().length>0
  const name=e=>norm(e.getAttribute('aria-label') || (e.labels?.[0] && [...e.labels[0].childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent).join(' ')) || e.innerText || e.placeholder || e.title || (e.type==='submit'?e.value:''))
  if(location.href!==q.url || (q.title && document.title!==q.title)) return {error:'target_changed'}
  if(document.querySelector('input[type=password],input[autocomplete=one-time-code]') && [...document.querySelectorAll('input[type=password],input[autocomplete=one-time-code]')].some(visible))return {error:'authentication_surface'}
  if(!document.body)return {pending:true}
  const scopes=q.within?[...document.querySelectorAll(q.within)].filter(visible):[document.body]
  if(scopes.length!==1)return scopes.length?{error:'ambiguous_scope'}:{pending:true}
  const root=scopes[0]
  const controls=[...root.querySelectorAll('button,a[href],input,textarea,select,[role=button],[role=tab],[role=link],[role=checkbox]')].filter(visible)
  const text=norm(root.innerText)
  const info={text,alert:[...document.querySelectorAll('[role=alert],dialog[open],[aria-modal=true]')].filter(visible).map(e=>norm(e.innerText)).join(' '),busy:!!root.querySelector('[aria-busy=true]')}
  if(q.list)info.controls=controls.slice(0,35).map(e=>[e.localName,name(e).slice(0,70),e.matches(':disabled,[aria-disabled=true]')?'disabled':'ready'])
  if(!q.target)return info
  const match=n=>controls.filter(e=>name(e)===norm(n))
  let set=match(q.target)
  if(!set.length && q.alternative){set=match(q.alternative);info.alternate=true}
  if(set.length>1)return {error:'ambiguous_target'}
  if(!set.length)return info
  const el=set[0]
  if(el.closest(':disabled,[aria-disabled=true],[inert]'))return info
  const r=el.getBoundingClientRect(), x=r.x+r.width/2,y=r.y+r.height/2
  if(!el.contains(document.elementFromPoint(x,y)))return info
  const control={x,y,tag:el.localName,type:el.type,focused:document.activeElement===el}
  if(q.action==='fill'){
    if(!(el.localName==='textarea'||(el.localName==='input'&&['text','search','email','tel','url'].includes(el.type)))||el.readOnly)return {error:'unsupported_input'}
    control.matches=el.value===q.value;control.before=el.value===q.prior
  }
  if(q.action==='select'){
    if(el.localName!=='select'||el.multiple)return {error:'unsupported_select'}
    const choices=[...el.options].filter(o=>!o.matches(':disabled'))
    const opts=choices.filter(o=>norm(o.label)===q.value)
    if(opts.length!==1)return {error:'option_not_unique'}
    control.distance=choices.indexOf(opts[0])-choices.indexOf(el.selectedOptions[0])
    control.matches=opts[0].selected
  }
  if(q.action==='upload'){
    if(el.type!=='file')return {error:'file_input_required'}
    if(q.node)return el
    control.files=el.files.length;control.matches=el.files.length===1 && el.files[0].name===q.filename && el.files[0].size===q.size
  }
  if(q.listen)el.addEventListener('click',ev=>{
    if(ev.isTrusted && ev.composedPath().includes(el))globalThis.lastDelivery=q.listen
  },{capture:true,once:true})
  return {...info,control}
}
async function run(t,plan,progress=false) {
  const steps=parse(plan), log=[]
  const conn=await connect(t), call=conn.call
  let sent=false, index=0
  const started=performance.now()
  const heartbeat=progress && setInterval(()=>{
    const seconds=Math.floor((performance.now()-started)/1000)
    console.error(JSON.stringify({phase:'waiting',completed:log.length,total:steps.length,seconds}))
  },30000)
  try {
    const {frameTree}=await call('Page.getFrameTree')
    const {executionContextId:contextId}=await call('Page.createIsolatedWorld',{frameId:frameTree.frame.id,worldName:'bound-observer'})
    async function view(s={},node=false){
      const q={url:t.url,title:t.title,target:s.target,within:s.within,alternative:s.alternative,action:s.action,value:s.value,prior:s.prior??'',listen:s.listen,list:s.action==='inspect',node}
      if(s.action==='upload'){
        q.filename=require('node:path').basename(s.file);q.size=fs.statSync(s.file).size
      }
      const expression='('+observe.toString()+')('+JSON.stringify(q)+')'
      const r=await call('Runtime.evaluate',{expression,contextId,returnByValue:!node})
      check(!r.exceptionDetails,'observation_failed')
      if(node){check(r.result.subtype==='node','file_target_changed');return r.result.objectId}
      const v=r.result.value
      check(v&&!v.error,v?.error||'no_view')
      return v
    }
    async function wait(s,test,reason){
      const end=Date.now()+(s.timeout||3800)
      do{
        const v=await view(s)
        if(!v.pending && test(v))return v
        await sleep(90)
      }while(Date.now()<end)
      fail(reason)
    }
    const ready=v=>!v.busy
    const point=async s=>{
      const a=await wait(s,v=>ready(v)&&v.control,'not_actionable')
      await sleep(65)
      const b=await view({...s,listen:s.action==='click'?index:undefined})
      check(b.control && !b.busy && a.control.x===b.control.x && a.control.y===b.control.y && a.alternate===b.alternate,'unstable_target')
      return b
    }
    const key=async (key,code,modifiers=0)=>{
      for (const type of ['rawKeyDown','keyUp'])await call('Input.dispatchKeyEvent',{key,type,windowsVirtualKeyCode:code,modifiers})
    }
    const mouse=async ({x,y})=>{
      for(const type of ['mousePressed','mouseReleased'])await call('Input.dispatchMouseEvent',{type,button:'left',x,y,clickCount:1})
    }
    const snippet=(txt,expect)=>{
      const offset=expect?Math.max(0,txt.indexOf(expect)-125):Math.max(0,txt.length-500)
      return txt.slice(offset,offset+500)
    }
    for(const s of steps){
      sent=false
      const a=s.action
      const item={step:++index,action:a}
      const match=v=>!s.expect||v.text.includes(s.expect)
      if(['inspect','read','wait','verify','capture'].includes(a)){
        const v=await wait(s,v=>match(v)&&(!s.target||v.control),'assertion_unmet')
        if(a==='capture'){
          const opt=s.clip?{clip:{...s.clip,scale:1}}:{}
          const shot=await call('Page.captureScreenshot',{format:'png',...opt})
          await view()
          fs.writeFileSync(s.file,Buffer.from(shot.data,'base64'),{flag:'wx'})
        }else{
          item.text=snippet(v.text,s.expect)
          if(v.controls)item.controls=v.controls
        }
        item.status=s.expect?'VERIFIED':'OBSERVED'
      }else{
        const before=await point(s), el=before.control
        if(before.alternate)item.route='alternative'
        if(a==='find')item.status='VERIFIED'
        else if(a==='click'){
          check(!before.alert,'check_alert')
          if(s.expect)check(!match(before),'already_visible')
          sent=true
          await mouse(el)
          const delivery=await call('Runtime.evaluate',{contextId,expression:'globalThis.lastDelivery==='+index,returnByValue:true})
          check(delivery.result.value===true,'delivery_unknown')
          let prior='',since=0
          const after=await wait({within:s.within,timeout:s.timeout},v=>{
            check(!v.alert||v.alert===before.alert,'new_alert')
            check(!/(?:\berror\b|\bfailed\b|access denied|エラー|失敗|拒否)/i.test(v.text.replace(before.text,'')),'check_error')
            if(v.text!==prior){prior=v.text;since=Date.now()}
            return ready(v)&&match(v)&&v.text!==before.text && Date.now()-since>=(index===steps.length?650:240)
          },'unconfirmed_click')
          item.status=s.expect?'VERIFIED':'CHANGED'
          item.text=snippet(after.text,s.expect)
        }else{
          if(!el.matches){
            if(a==='upload'){
              check(el.files===0,'attachment_exists')
              const objectId=await view(s,true)
              sent=true
              await call('DOM.setFileInputFiles',{objectId,files:[s.file]})
            }else{
              if(a==='fill')check(el.before,'prior_mismatch')
              sent=true
              if(a==='fill')await mouse(el)
              else {
                const {result}=await call('Runtime.evaluate',{contextId,expression:'document.elementFromPoint('+el.x+','+el.y+')'})
                check(result.objectId,'select_missing')
                await call('DOM.focus',{objectId:result.objectId})
              }
              const focused=async()=>{
                const v=await view(s)
                check(v.control?.focused,'focus_changed')
                return v.control
              }
              const field=await focused()
              if(a==='fill'){
                check(field.before,'prior_changed')
                if(s.prior){await key('a',65,2);check((await focused()).before,'value_changed')}
                if(s.value)await call('Input.insertText',{text:s.value})
                else await key('Backspace',8)
              }else{
                let dist=field.distance
                while(dist){
                  await key(dist>0?'ArrowDown':'ArrowUp',dist>0?40:38)
                  const v=await focused()
                  check(Math.abs(v.distance)<Math.abs(dist),'selection_not_advanced')
                  dist=v.distance
                }
              }
            }
          }
          await wait(s,v=>v.control?.matches&&match(v),'unverified_field')
          item.status='VERIFIED'
        }
      }
      log.push(item)
      sent=false
    }
    return {route:'CDP',steps:log}
  }catch(e){
    return {steps:log,at:index,error:e.message,unconfirmed:sent,doNotReplay:sent||log.some(v=>['click','fill','select','upload'].includes(v.action))}
  }finally{if(heartbeat)clearInterval(heartbeat);conn.close()}
}
module.exports={run,parse}
if(require.main===module){
  const [file,...args]=process.argv.slice(2)
  if(!file||file==='--help')console.log('node browser.cjs binding.json [--clicks LABEL ... | --plan JSON_FILE | --stdin] (default inspect). Binding: endpoint,target_id,url,title?. Plan: array of {action,target?,value?,expect?,within?,timeout?}. Actions: '+[...actions].join(', '))
  else Promise.resolve().then(()=>{
    const read=f=>JSON.parse(fs.readFileSync(f,'utf8').replace(/^\uFEFF/,''))
    const t=read(file)
    const plan=!args.length?[{action:'inspect'}]:args[0]==='--clicks'?args.slice(1):args[0]==='--plan'?read(args[1]):args[0]==='--stdin'?read(0):fail('bad_arguments')
    return run(t.web||t,plan,true)
  }).then(r=>{console.log(JSON.stringify(r));if(r.error)process.exitCode=1}).catch(e=>{console.log(JSON.stringify({error:e.code||e.message,started:false}));process.exitCode=1})
}
