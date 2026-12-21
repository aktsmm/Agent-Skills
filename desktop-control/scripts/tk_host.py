# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Cooperative Tk test host. Only for explicitly trusted offline UI factories."""
import ctypes as c
import os
from pathlib import Path
import re
import runpy
import sys
import time
import tkinter as tk
from tkinter import ttk

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sessions import read, save, validate
import isolated as win
from isolated import H, D, P, w, require, proto

folder = Path(sys.argv[1]).resolve(strict=True)
config = read(folder/'bootstrap.json')
token = config['desktop']
require(re.fullmatch('DesktopControl_[a-f0-9]{32}', token), 'bad_desktop')
tid = proto(win.k, 'GetCurrentThreadId', D)()
desk = proto(win.u, 'GetThreadDesktop', H, D)(tid)
require(desk and win.name(desk) == token, 'wrong_desktop')
stop = proto(win.k, 'OpenEventW', H, D, w.BOOL, P)(0x100000, False, 'Local\\'+token+'_stop')
require(stop, 'no_supervisor')
ancestor = proto(win.u, 'GetAncestor', H, H, D)
errors = []
profile = folder/'profile'
profile.mkdir()
for key in ('APPDATA','LOCALAPPDATA','USERPROFILE','HOME','TEMP','TMP'):
    os.environ[key] = str(profile)


def offline(event, args):
    # Defense in depth for accidental callbacks, not a security sandbox.
    if event in ('socket.connect','socket.getaddrinfo','socket.bind','socket.sendto',
                 'subprocess.Popen','os.system','os.startfile','os.spawn','os.exec'):
        errors.append('external_operation')
        raise RuntimeError('external_operation')


def guard():
    require(not errors, 'callback_failed')
    require(win.wait(stop, 0) == 258, 'stopped')
    active = win.inputdesk(0, False, 1)
    require(active, 'unknown_desktop')
    try:
        require(win.name(active) != token, 'desktop_active')
    finally:
        win.close(active)


def secured(widget):
    return isinstance(widget,(tk.Entry,ttk.Entry,tk.Spinbox,ttk.Spinbox)) and bool(widget.cget('show'))


def inventory(for_capture=False):
    todo = list(root.winfo_children())
    found = {}
    while todo:
        node = todo.pop()
        require(len(found) < 500, 'tree_limit')
        if isinstance(node, tk.Toplevel):
            require(not node.winfo_ismapped(), 'unexpected_dialog')
            continue
        if secured(node):
            require(not for_capture,'protected_widget')
            continue
        # ScrolledText.__str__ names its enclosing frame, not its own Tcl path.
        ident = aliases.get(node, node._w)
        require(ident not in found, 'duplicate_id')
        found[ident] = node
        todo.extend(node.winfo_children())
    return found


def state(node):
    return str(node.cget('state')) if 'state' in node.keys() else 'normal'


def actions(node):
    if isinstance(node, (tk.Checkbutton,ttk.Checkbutton)):
        return ['toggle']
    if isinstance(node, (tk.Button,ttk.Button,tk.Radiobutton,ttk.Radiobutton)):
        return ['click']
    if isinstance(node, (tk.Label,ttk.Label)) and node.bind('<Button-1>'):
        return ['click']
    if isinstance(node, ttk.Combobox):
        return ['select']
    if isinstance(node, (tk.Entry,ttk.Entry,tk.Text)):
        return ['input']
    return []


def describe(key, node):
    caption = ''
    if isinstance(node,(tk.Button,ttk.Button,tk.Checkbutton,ttk.Checkbutton,tk.Radiobutton,ttk.Radiobutton)):
        caption = str(node.cget('text'))[:80]
    return dict(id=key, role=node.winfo_class(), name=caption, state=state(node),
                visible=bool(node.winfo_ismapped()), actions=actions(node),
                size=[node.winfo_width(),node.winfo_height()],
                requested=[node.winfo_reqwidth(),node.winfo_reqheight()],
                manager=node.winfo_manager(),
                parent=aliases.get(node.master,node.master._w),
                xy=[node.winfo_rootx()-root.winfo_rootx(),node.winfo_rooty()-root.winfo_rooty()])


def value(node, field):
    if field == 'visible':
        return 'true' if node.winfo_ismapped() else 'false'
    if field == 'state':
        return state(node)
    require(not field, 'unknown_field')
    if isinstance(node, (tk.Checkbutton,ttk.Checkbutton)):
        current = str(node.getvar(node.cget('variable')))
        if current == str(node.cget('onvalue')):
            return 'On'
        require(current == str(node.cget('offvalue')), 'unknown_toggle')
        return 'Off'
    if isinstance(node, tk.Text):
        return node.get('1.0','end-1c')
    if isinstance(node, (tk.Entry,ttk.Entry)):
        return node.get()
    require('text' in node.keys(), 'no_value')
    return str(node.cget('text'))


def writable(node, op):
    require(node.winfo_ismapped() and state(node) != 'disabled', 'unavailable')
    if isinstance(node,ttk.Widget):
        require(not node.instate(['disabled']), 'disabled')
    require(op in actions(node), 'unsupported_action')
    if op == 'input':
        require(state(node) == 'normal', 'read_only')


def write(node, op, expected):
    if op == 'input':
        start = '1.0' if isinstance(node,tk.Text) else 0
        node.delete(start, 'end')
        guard()
        node.insert(start, expected)
    elif op == 'toggle':
        if value(node,'') != expected:
            node.invoke()
    elif op == 'select':
        items = list(node.cget('values'))
        require(items.count(expected) == 1, 'ambiguous_selection')
        node.current(items.index(expected))
        node.event_generate('<<ComboboxSelected>>')
    elif isinstance(node,(tk.Label,ttk.Label)):
        node.event_generate('<Button-1>', x=2, y=2)
    else:
        node.invoke()


class Batch:
    def __init__(self, req):
        self.req = req
        self.results = []
        self.before = {}
        self.pending = False
        self.deadline = None
        self.index = 0

    def verify(self):
        guard()
        r = self.req
        hwnd = ancestor(root.winfo_id(), 2)
        require(r['desktop']==token and r['pid']==os.getpid() and hwnd==r['main']
                and win.owner(hwnd)==os.getpid() and root.title()==r['title'], 'wrong_window')
        windows = [h for h in win.windows(desk,os.getpid())
                   if win.klass(h) not in ('UAC_InputIndicatorOverlayWnd','UAC Input Indicator')]
        require(windows == [hwnd] and not root.grab_current(), 'unexpected_window')

    def finish(self, error=None):
        image=None
        if not error and self.req.get('capture'):
            from window_png import capture
            import hashlib
            require(config.get('capture'),'capture_denied')
            self.verify()
            inventory(for_capture=True)
            width,height=root.winfo_width(),root.winfo_height()
            x,y=root.winfo_rootx(),root.winfo_rooty()
            require(0<=x and 0<=y and x+width<=root.winfo_screenwidth()
                    and y+height<=root.winfo_screenheight(),'client_offscreen')
            png=capture(self.req['main'],width,height)
            self.verify()
            inventory(for_capture=True)
            require((width,height)==(root.winfo_width(),root.winfo_height()),'resized')
            (folder/(self.req['key']+'.png')).write_bytes(png)
            image=dict(width=width,height=height,origin=[x,y],sha256=hashlib.sha256(png).hexdigest(),method='PrintWindow-client')
        save(folder/(self.req['key']+'.json'),
             dict(ok=error is None, error=error, driver='tkinter', image=image, step=self.index,
                  unconfirmed=self.pending, results=self.results))
        if not error:
            root.after(40, poll)

    def advance(self):
        try:
            self.verify()
            if not self.results and self.deadline is None:
                validate(self.req['steps'],config['allow'],tk=True)
                for item in self.req['steps']:
                    require(item['window']=='main' and item['op'] not in ('window','expand','scroll'), 'unsupported_step')
            if len(self.results)==len(self.req['steps']):
                require(not self.pending, 'unconfirmed')
                return self.finish()
            self.index = len(self.results)+1
            step = self.req['steps'][self.index-1]
            op = step['op']
            nodes = inventory()
            data = None
            if op in ('observe','capabilities'):
                data = [describe(key,n) for key,n in nodes.items()]
            else:
                selector = step['id']
                key, _, field = selector.partition('#')
                require(key in nodes, 'unknown_or_protected')
                node = nodes[key]
                expected = step.get('value')
                if op in ('read','diff','assert','wait_for'):
                    actual = value(node,field)
                    if op == 'read':
                        require(len(actual)<=1024,'read_limit')
                        self.before[selector]=actual
                        data=actual
                    elif op == 'diff':
                        require(selector in self.before, 'missing_baseline')
                        data={'changed':actual!=self.before[selector]}
                    elif actual!=expected:
                        require(op=='wait_for', 'assert_failed')
                        if self.deadline is None:
                            self.deadline=time.monotonic()+3
                        require(time.monotonic()<self.deadline, 'wait_timeout')
                        return root.after(50,self.advance)
                    else:
                        data=True
                        self.pending=False
                else:
                    require(not field and 'main:'+op+':'+selector in config['allow'], 'not_allowed')
                    self.verify()
                    writable(node,op)
                    self.pending=True
                    write(node,op,expected)
                    guard()
                    if op!='click':
                        require(value(node,'')==expected,'write_unverified')
                        self.pending=False
            self.results.append(dict(step=self.index,op=op,id=step.get('id'),data=data))
            self.deadline=None
            if self.req.get('capture'):
                self.finish()
            else:
                root.after(35,self.advance)
        except Exception as ex:
            self.finish(str(ex) if type(ex)==RuntimeError and re.fullmatch('[a-z_]+',str(ex))
                        else type(ex).__name__)


def poll():
    path = folder/'tk-request.json'
    if not path.exists():
        root.after(40,poll)
        return
    req = read(path)
    path.unlink()
    require(re.fullmatch('[a-f0-9]{32}',req['key']), 'bad_key')
    Batch(req).advance()


def online():
    guard()
    save(folder/'online.json',dict(pid=os.getpid(),size=[root.winfo_width(),root.winfo_height()]))
    poll()


guard()
sys.addaudithook(offline)
built = runpy.run_path(config['factory'])['build']()
root, named = built if isinstance(built,tuple) else (built,{})
require(isinstance(root,tk.Tk), 'invalid_root')
aliases = {}
for alias, control in named.items():
    require(re.fullmatch(r'[\w-]{1,80}', alias) and control not in aliases
            and isinstance(control,tk.Widget) and control.winfo_toplevel() is root, 'bad_alias')
    aliases[control]=alias
root.report_callback_exception=lambda *_: errors.append('callback_failed')
root.protocol('WM_DELETE_WINDOW',root.destroy)
if config.get('size'):
    # Resizing around the original origin can put part of the client outside
    # the desktop and leave unpainted strips in PrintWindow output.
    root.geometry(config['size']+('+0+0' if config.get('capture') else ''))
root.after(100,online)
root.mainloop()
