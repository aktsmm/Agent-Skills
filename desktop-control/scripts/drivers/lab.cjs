// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
'use strict'
const vscode = require('vscode')
const fs = require('node:fs')
const file = n => require('node:path').join(__dirname, n)
const signal = n => fs.writeFileSync(file(n), '', {flag:'wx'})
const run = vscode.commands.executeCommand
const clean = () => !vscode.workspace.workspaceFolders && !vscode.workspace.workspaceFile &&
  !vscode.window.visibleTextEditors.length
exports.activate = async () => {
  try {
    if (!clean()) return signal('unexpected_content')
    if (fs.existsSync(file('github.json'))) return await github()
    if (fs.existsSync(file('cli.json'))) return await cliRoute()
    const signed = (await vscode.authentication.getAccounts('github')).length
    if (signed !== 1) return signal(signed ? 'ambiguous_account' : 'sign_in_required')
    signal('account')
    await run('workbench.action.chat.open')
    await run('workbench.action.chat.newChat')
    signal('opened')
    for(let i=0;i<300;i++){
      await new Promise(r=>setTimeout(r,100))
      if (!fs.existsSync(file('send.json'))) continue
      const {a,b} = JSON.parse(fs.readFileSync(file('send.json')))
      if (![a,b].every(x=>Number.isInteger(x)&&x>=10000&&x<=39999) ||
          !clean() || (await vscode.authentication.getAccounts('github')).length!==1)
        return signal('context_changed')
      signal('dispatch')
      await run('workbench.action.chat.open',{mode:'ask',query:
        'What is '+a+' + '+b+'? Reply only with the five digits. No tools.'})
      signal('returned')
      return
    }
  } catch { signal('command_failed') }
}

async function cliRoute(){
  const cfg=JSON.parse(fs.readFileSync(file('cli.json')))
  let query, invoked=false, output
  async function ask(prompt){
    if(!query || prompt.trim()!==query || invoked || !clean())return signal('context_changed')
    invoked=true
    signal('dispatch')
    const args=['--trust-folder','--sync-session=off','--no-ask-user','--no-auto-update',
      '--no-custom-instructions','--no-color','--silent','--available-tools','--deny-tool','shell','write','url','--disable-builtin-mcps',
      ...['computer-use',...cfg.servers].flatMap(s=>['--disable-mcp-server',s]),'-p',query]
    const value=await new Promise(resolve=>{
      require('node:child_process').execFile(cfg.exe,args,{cwd:file('empty'),windowsHide:true,
        env:Object.fromEntries(Object.entries(process.env).filter(([k])=>!/^(VSCODE|ELECTRON|GIT_|NODE_)/i.test(k))),
        timeout:50000,maxBuffer:65536},(err,stdout,stderr)=>{
          if(err){
            const hints=(stderr+' '+stdout).match(/unknown option|unauthenticated|not logged in|sign in|invalid argument|unrecognized|not trusted|unknown tool|denied|not found|timeout|invalid tool|EPERM|EACCES|ENOENT|failed to parse|invalid value/gi)
            fs.writeFileSync(file('failure.json'),JSON.stringify({code:err.code,hints:hints?.slice(0,5)}))
          }
          resolve(err?null:stdout.trim())
        }).stdin.end()
    })
    if(value===null)return signal('cli_failed')
    if(!/^\d{5}$/.test(value))return signal('invalid_response')
    fs.writeFileSync(file('actual'),value,{flag:'wx'})
    return value
  }
  fs.mkdirSync(file('empty'))
  {
    await run('workbench.action.closeAuxiliaryBar')
    const emitter=new vscode.EventEmitter()
    const terminal=vscode.window.createTerminal({name:'GitHub Copilot CLI',isTransient:true,pty:{
      onDidWrite:emitter.event,open:()=>{output=s=>emitter.fire(s+'\r\n');output('GitHub Copilot CLI | one-shot query')},
      close:()=>{output=null}}})
    terminal.show()

  }
  signal('opened')
  for(let i=0;i<300;i++){
    await new Promise(r=>setTimeout(r,100))
    if(!fs.existsSync(file('send.json')))continue
    const {a,b}=JSON.parse(fs.readFileSync(file('send.json')))
    if(![a,b].every(x=>Number.isInteger(x)&&x>=10000&&x<=39999))return signal('context_changed')
    query='What is '+a+' + '+b+'? Reply only with the five digits. No tools.'
    {
      output('> '+query)
      const answer=await ask(query)
      if(answer)output(answer)
    }
    return
  }
}

async function github(){
  const cfg=JSON.parse(fs.readFileSync(file('github.json')))
  await run('workbench.action.closeAuxiliaryBar')
  if(!clean())return signal('context_changed')
  const emitter=new vscode.EventEmitter()
  const terminal=vscode.window.createTerminal({name:'GitHub CLI',isTransient:true,pty:{
    onDidWrite:emitter.event,close:()=>{},open:()=>{
      if(!clean())return signal('context_changed')
      const args=['api','--hostname','github.com','--method','GET','user','--jq','.type']
      emitter.fire('> gh '+args.join(' ')+'\r\n')
      const env=Object.fromEntries(Object.entries(process.env).filter(([k])=>
        /^(PATH|APPDATA|LOCALAPPDATA|USERPROFILE|SYSTEMROOT|TEMP|TMP|WINDIR|PROGRAMDATA)$/i.test(k)))
      Object.assign(env,{GH_PROMPT_DISABLED:'1',GH_NO_UPDATE_NOTIFIER:'1',GH_NO_EXTENSION_UPDATE_NOTIFIER:'1'})
      signal('dispatch')
      require('node:child_process').execFile(cfg.exe,args,{cwd:__dirname,env,windowsHide:true,timeout:17000,maxBuffer:8192},
        (err,stdout)=>{
          if(err)return signal('cli_failed')
          if(!clean()||stdout.trim()!=='User')return signal('invalid_response')
          emitter.fire(stdout.trim()+'\r\n')
          signal('verified')
          signal('opened')
        }).stdin.end()
    }}})
  terminal.show()
}
