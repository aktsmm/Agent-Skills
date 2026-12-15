#!/usr/bin/env node
// Prints one JSON line: { playwright: bool, browser: bool, webgl: bool, renderer: string, detail: string }. Used by check_env.py.
import { loadPlaywright, launchBrowser } from './_browser.mjs';

const out = { playwright: false, browser: false, webgl: false, renderer: '', detail: '' };
try {
  loadPlaywright();
  out.playwright = true;
  try {
    const b = await launchBrowser([], { webgl: false });
    out.browser = true;
    await b.close();
    try {
      const bgl = await launchBrowser([], { webgl: true });
      const pg = await bgl.newPage();
      const glInfo = await pg.evaluate(() => {
        const c = document.createElement('canvas');
        const gl = c.getContext('webgl2');
        if (!gl) return { ok: false, r: '' };
        const dbg = gl.getExtension('WEBGL_debug_renderer_info');
        return { ok: !gl.isContextLost(), r: dbg ? String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) || '') : 'webgl2' };
      });
      out.webgl = glInfo.ok;
      out.renderer = glInfo.r;
      await bgl.close();
    } catch {}
  }
  catch (e) { out.detail = e.message.split('\n')[0]; }
} catch (e) { out.detail = e.message; }
console.log(JSON.stringify(out));
