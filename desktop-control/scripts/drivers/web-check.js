// Copyright (c) yamapan (https://github.com/aktsmm)
// SPDX-License-Identifier: Apache-2.0
function check(plan) {
  function need(ok, code) { if (!ok) throw new Error(code) }
  function inspect() {
    need(!document.querySelector('input[type=password i],iframe,object,embed,dialog[open]'), 'protected_view')
    const nodes = []
    const items = document.querySelectorAll('button,input,select,textarea,a[href],[data-qa]')
    need(items.length && items.length <= 250, 'control_count')
    for (const item of items) {
      const id = item.id
      need(id && document.querySelectorAll('#'+CSS.escape(id)).length===1,'unique_ids_required')
      const r = item.getBoundingClientRect()
      const css = getComputedStyle(item)
      const visible = !!(r.width && r.height && css.visibility==='visible' && +css.opacity)
      const role = item.tagName==='BUTTON' ? 'Button' : item.tagName
      const name = role==='Button' ? item.innerText.slice(0,80) : id
      const size = [Math.round(r.width), Math.round(r.height)]
      const xy = [Math.round(r.left), Math.round(r.top)]
      const clipped = visible && !item.matches('input,select,textarea') &&
        (item.scrollWidth>item.clientWidth+1 || item.scrollHeight>item.clientHeight+1)
      const center = document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)
      const covered = visible && item.matches('input,button,textarea,select,a') &&
        r.left>=0 && r.right<=innerWidth && r.top>=0 && r.bottom<=innerHeight && !item.contains(center)
      nodes.push({id,role,name,visible,xy,size,requested:[1,1],actions:['inspect'],parent:'.',clipped,covered})
    }
    return nodes
  }
  try {
    inspect()
    const steps = []
    for (const {op,id,value} of plan) {
      const el = document.getElementById(id)
      need(el && !el.disabled && el.getClientRects().length, 'unavailable')
      if (op==='input') {
        need(el.matches('input[type=text],input:not([type]),textarea') && !el.readOnly, 'invalid_input')
        el.value=value
        el.dispatchEvent(new Event('input',{bubbles:true}))
        need(el.value===value,'input_failed')
      } else if (op==='click') {
        need(el.matches('button,input[type=checkbox]'),'invalid_click')
        el.click()
      } else {
        need(op==='assert' && (el.matches('input,textarea') ? el.value : el.innerText)===value, 'assert_failed')
      }
      steps.push({op,id})
      inspect()
    }
    return {ok:true,steps,nodes:inspect(),size:[innerWidth,innerHeight]}
  } catch (e) { return {ok:false,error:e.message} }
}
