#!/usr/bin/env python3
from pathlib import Path
import re, shutil, time
ROOT=Path.home()/'DM32-HandyHam'
OLD=' const box=h("fieldset",{style:"grid-column:1/-1;border:1px solid var(--line, #777);border-radius:7px;padding:12px;margin:5px 0;min-width:0"},h("legend",{},"CAP "+i));'
NEW=''' const box=h("details",{style:"grid-column:1/-1;border:1px solid currentColor;border-radius:6px;padding:10px 12px;margin:4px 0;min-width:0"});
 const summary=h("summary",{style:"cursor:pointer;font-weight:600;padding:4px 0"});
 const content=h("div",{style:"padding:10px 0 2px"});
 box.append(summary,content);
 box.open=hhOpenRics.has(id);
 box.addEventListener("toggle",()=>{if(box.open)hhOpenRics.add(id);else hhOpenRics.delete(id);});'''
def patch(s):
 if 'const hhOpenRics = new Set();' in s:return s
 assert s.count(OLD)==1,'Expected CAP layout'
 s=s.replace('function hhCapPanel(', 'const hhOpenRics = new Set();\nfunction hhCapPanel(',1).replace(OLD,NEW)
 s=s.replace(' const save=()=>{if(valid())update(num.value===""?-1:Number(num.value),packed());};',''' const summarize=()=>{summary.textContent="CAP "+i+" — "+(num.value===""?"Unused":num.value+" · "+(hhAlertNames[alert]??"Unknown sound")+" · Repeat "+(repeat?"on":"off"));};
 const save=()=>{summarize();if(valid())update(num.value===""?-1:Number(num.value),packed());};
 num.addEventListener("input",summarize);''')
 s=s.replace(' box.append(h("div",{style:"display:flex;align-items:center;gap:10px;flex-wrap:wrap"}',' content.append(h("div",{style:"display:flex;align-items:center;gap:10px;flex-wrap:wrap"}')
 s=s.replace(' return {box,valid,number:',' summarize();\n return {box,valid,number:')
 assert 'content.append(h("div"' in s and 'summarize();\n return {box' in s
 return s

def apply(root):
 bases=(root/'tools/site-overlay',root/'build/current/build/site',root/'build/current/site')
 changes={}
 count=0
 for base in bases:
  for name in ('app.js','views.js'):
   for p in base.rglob(name):
    if p.parent.name!='editor':continue
    s=p.read_text()
    if 'function hhCapPanel(' not in s:continue
    count+=1
    new=patch(s)
    if new!=s:changes[p]=new
  for p in list(base.rglob('*.html'))+list(base.rglob('*.js')):
   s=changes.get(p) or p.read_text()
   n=re.sub(r'(editor/app|views)\.js(?:\?v=[\w.-]+)?',r'\1.js?v=0935-ric1',s)
   if n!=s:changes[p]=n
 if not count:raise SystemExit('No v0928 CAP panels found. Install v0928 first.')
 stamp=time.strftime('%Y%m%d-%H%M%S')
 for p,s in changes.items():
  shutil.copy2(p,p.with_name(p.name+'.pre-ric1-'+stamp));p.write_text(s)
 print(f'CAP collapse installed: {count} CPS files, {len(changes)} updated. No firmware change.')
if __name__=='__main__':apply(ROOT)
