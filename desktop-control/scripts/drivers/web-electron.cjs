// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
const {app, BrowserWindow, session, dialog} = require('electron')
const fs = require('node:fs')
const path = require('node:path')
const base = process.cwd()
const file = name => path.join(base, name)
const wait = ms => new Promise(resolve => setTimeout(resolve, ms))
function fail(error) {
  fs.writeFileSync(file('failed'), String(error).slice(0, 160))
}
process.on('uncaughtException', fail)
process.on('unhandledRejection', fail)
dialog.showErrorBox = () => fail('host error')
app.disableHardwareAcceleration()
app.setPath('userData', file('profile'))
app.setPath('sessionData', file('profile'))
app.on('window-all-closed', () => app.quit())
let win
app.whenReady().then(async () => {
  const cfg = JSON.parse(fs.readFileSync(file('job.json'), 'utf8'))
  const ses = session.fromPartition('qa')
  ses.setPermissionRequestHandler((_, __, callback) => callback(false))
  ses.setPermissionCheckHandler(() => false)
  ses.webRequest.onBeforeRequest((details, callback) => callback({cancel: !details.url.startsWith('data:')}))
  win = new BrowserWindow({
    title: cfg.title, width: cfg.width, height: cfg.height, frame: false,
    x: 0, y: 0, resizable: false, show: false,
    webPreferences: {session: ses, sandbox: true, contextIsolation: true,
      nodeIntegration: false, devTools: false, backgroundThrottling: false}
  })
  win.on('page-title-updated', e => e.preventDefault())
  const web = win.webContents
  web.setWindowOpenHandler(() => ({action:'deny'}))
  web.on('will-navigate', event => event.preventDefault())
  win.showInactive()
  while (!fs.existsSync(file('start'))) await wait(40)
  await web.loadURL('data:text/html;charset=utf-8;base64,' + fs.readFileSync(file('ui.html')).toString('base64'))
  const evaluate = script => web.executeJavaScript(script)
  const script = fs.readFileSync(file('inspect.js'), 'utf8')
  const result = await evaluate(script)
  if (!result.ok) throw new Error(result.error)
  await wait(180)
  const frame = await web.capturePage()
  if (frame.isEmpty()) throw new Error('empty_capture')
  const pixels = frame.toBitmap()
  const colors = new Set()
  for (let i=0; i<pixels.length && colors.size<5; i+=4) colors.add(pixels.readUInt32LE(i))
  if (colors.size<5) throw new Error('blank_or_low_detail')
  const final = await evaluate(fs.readFileSync(file('verify.js'), 'utf8'))
  if (JSON.stringify(final.nodes) !== JSON.stringify(result.nodes) || !final.ok) throw new Error('unstable')
  result.version = process.versions.electron
  fs.writeFileSync(file('image.png'),frame.toPNG())
  fs.writeFileSync(file('result.json'),JSON.stringify(result))
  fs.writeFileSync(file('done'),'')
}).catch(fail)
