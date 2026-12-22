# Copyright (c) yamapan (https://github.com/aktsmm)
# SPDX-License-Identifier: Apache-2.0
"""Capture a single Tk client rectangle into a top-down DIB."""
import ctypes as c
import os
import struct
import zlib
from isolated import u, k, w, H, D, proto, owner, require, name, inputdesk, close

g = c.WinDLL('gdi32',use_last_error=True)
getdc = proto(u,'GetDC',H,H)
release = proto(u,'ReleaseDC',c.c_int,H,H)
memory = proto(g,'CreateCompatibleDC',H,H)
dib = proto(g,'CreateDIBSection',H,H,H,D,c.POINTER(H),H,D)
select = proto(g,'SelectObject',H,H,H)
dispose = proto(g,'DeleteObject',w.BOOL,H)
destroy = proto(g,'DeleteDC',w.BOOL,H)
flush = proto(g,'GdiFlush',w.BOOL)
render = proto(u,'PrintWindow',w.BOOL,H,H,D)
rect = proto(u,'GetClientRect',w.BOOL,H,c.POINTER(w.RECT))
thread = proto(k,'GetCurrentThreadId',D)
desk = proto(u,'GetThreadDesktop',H,D)



def chunk(tag, data):
    return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))


def capture(hwnd, width, height):
    require(hwnd and owner(hwnd)==os.getpid(), 'wrong_owner')
    target=name(desk(thread()))
    active=inputdesk(0,False,1)
    try:
        require(active and target.startswith('DesktopControl_') and name(active)!=target,'not_isolated')
    finally:
        if active:close(active)
    return render_client(hwnd,width,height)


def render_client(hwnd,width,height,flags=1):
    bounds=w.RECT()
    require(rect(hwnd,c.byref(bounds)) and (width,height)==(bounds.right,bounds.bottom),'client_size')
    require(0<width<=4096 and 0<height<=4096,'size_limit')
    dc=getdc(hwnd)
    require(dc,'no_dc')
    mem=bmp=old=None
    try:
        mem=memory(dc)
        require(mem,'memory_dc')
        header=c.create_string_buffer(struct.pack('<IiiHHIIiiII',40,width,-height,1,32,0,0,0,0,0,0))
        pixels=H()
        bmp=dib(dc,header,0,c.byref(pixels),None,0)
        require(bmp and pixels.value,'dib_failed')
        old=select(mem,bmp)
        require(old and old!=H(-1).value,'select_failed')
        c.memset(pixels,0,width*height*4)
        ok=render(hwnd,mem,flags)  # PW_CLIENTONLY, optionally PW_RENDERFULLCONTENT
        flush()
        require(ok,'render_failed')
        raw=c.string_at(pixels,width*height*4)
    finally:
        if old and mem:select(mem,old)
        if bmp:dispose(bmp)
        if mem:destroy(mem)
        release(hwnd,dc)
    rgb=bytearray(width*height*3)
    rgb[0::3],rgb[1::3],rgb[2::3]=raw[2::4],raw[1::4],raw[0::4]
    require(len(set(rgb))>=5,'blank_or_low_detail')
    rows=b''.join(b'\0'+rgb[y*width*3:(y+1)*width*3] for y in range(height))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+
            chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b''))
