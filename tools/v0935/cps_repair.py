from pathlib import Path
import re, shutil, time

def repair(root):
 count=0
 for base in (root/'tools/site-overlay',root/'build/current/build/site',root/'build/current/site'):
  for q in base.rglob('modesview.js'):
   if q.parent.name != 'editor': continue
   s=q.read_text(); a='const rows = st.fields.map((spec) => {'
   b='const specs = typeof st.fields === "function" ? st.fields() : st.fields;\n\t\tif (!Array.isArray(specs)) throw new TypeError("Invalid settings fields for " + k.id);\n\t\tconst rows = specs.map((spec) => {'
   if a in s: q.write_text(s.replace(a,b))
   elif b not in s: raise RuntimeError('Unknown settings renderer: '+str(q))
  for q in base.rglob('app.js'):
   if q.parent.name != 'editor': continue
   s=q.read_text(); t=re.sub(r'modesview\.js(?:\?v=[\w.-]+)?', 'modesview.js?v=0935', s)
   # Remove experimental control: recovery firmware does not implement this policy.
   t=re.sub(r'^\s*field\("hhWatchPolicy",[^\n]*\n','\n',t,flags=re.M)
   if 'const hhSafeSection =' not in t:
    a='function radioTab() {'
    if a not in t: continue
    t=t.replace(a,a+'''
 const hhSafeSection = (name, render) => {
  try { return render() ?? []; }
  catch (e) {
   console.error("HandiHam Radio settings: " + name, e);
   return [h("p", {class: "small ed-err", role: "alert"}, name + " unavailable: " + String(e.message || e))];
  }
 };
''',1)
    t=t.replace('...modeSettingsPart(api(), features()), ...keyringPart(api(), features())','...hhSafeSection("Protocol settings", () => modeSettingsPart(api(), features())), ...hhSafeSection("Keyring", () => keyringPart(api(), features()))')
    t=t.replace('bootImageField(g),','...hhSafeSection("Boot image", () => [bootImageField(g)]),')
   if t!=s:
    shutil.copy2(q,q.with_name(q.name+'.pre0919-'+str(time.time_ns())))
    q.write_text(t); count+=1
  for q in base.rglob('kv.js'):
   if q.parent.name!='codeplug': continue
   s=q.read_text(); t=re.sub(r'^\s*\{ name: "hhWatchPolicy",[^\n]*\n','\n',s,flags=re.M)
   if t!=s: q.write_text(t)
 print('CPS recovery: patched',count,'editor copies; existing unknown settings retained by KV writer.')

def bpw_cps(root):
 import re
 rows=[('bpwEnabled',0x20,'bool',1,0,1),('bpwFrequency',0x21,'uint',4,400000000,480000000),('bpwBaud',0x22,'uint',2,1200,2400),('bpwAll',0x23,'bool',1,0,1),('bpwRepeat',0x24,'bool',1,0,1),('bpwVolume',0x25,'uint',1,0,100),('bpwSmart',0x26,'bool',1,0,1)]
 rows += [('bpwCap'+str(i+1),0x30+i,'uint',4,0,2097152) for i in range(10)]
 rows += [('bpwAlert'+str(i+1),0x40+i,'uint',1,0,9) for i in range(10)]
 for base in (root/'tools/site-overlay',root/'build/current/build/site',root/'build/current/site'):
  for q in base.rglob('kv.js'):
   if q.parent.name!='codeplug': continue
   s=q.read_text()
   if 'name: "bpwEnabled"' not in s:
    a='export const KEYS = ['
    assert s.count(a)==1
    s=s.replace(a,a+'\n'+'\n'.join('  { name: "%s", key: 0x%04x, type: "%s", size: %s, min: %s, max: %s },'%r for r in rows))
    q.write_text(s)
  for q in base.rglob('app.js'):
   if q.parent.name!='editor': continue
   s=q.read_text()
   if 'Background Pager Watch (BPW)' not in s:
    a='const parts = [\n\t\th("div", { class: "form-grid ed-radio-form" },'
    assert s.count(a)==1
    s=s.replace(a,'''const bpwSelect = (key,label,values,def) => {
      const sel=h("select",{id:"g-"+key},...values.map(([v,l])=>h("option",{value:String(v)},l)));
      sel.value=String(g[key] ?? def);
      sel.addEventListener("change",()=>change(t("editor.undo.edit"),()=>{S.model.general={...S.model.general,[key]:typeof def==="boolean"?sel.value==="true":Number(sel.value)};}));
      return h("div",{class:"form-row"},h("label",{for:"g-"+key},label),sel);
    };
    const toggle=(key,label,def)=>bpwSelect(key,label,[[true,"Enabled"],[false,"Disabled"]],def);
    const freq=h("input",{id:"bpw-mhz",type:"number",step:"0.00001",min:400,max:480,value:(g.bpwFrequency??439987500)/1000000});
    freq.addEventListener("change",()=>{const hz=Math.round(Number(freq.value)*1000000);if(hz>=400000000&&hz<=480000000)change(t("editor.undo.edit"),()=>{S.model.general={...S.model.general,bpwFrequency:hz};});else freq.value=(g.bpwFrequency??439987500)/1000000;});
    const capRows=Array.from({length:10},(_,i)=>{
      const k="bpwCap"+(i+1), v=g[k]??2097152;
      const input=h("input",{id:k,type:"number",min:0,max:2097151,value:v===2097152?"":v});
      input.addEventListener("change",()=>{const n=input.value===""?2097152:Number(input.value);if(Number.isInteger(n)&&n>=0&&n<=2097152)change(t("editor.undo.edit"),()=>{S.model.general={...S.model.general,[k]:n};});else input.value=v===2097152?"":v;});
      return [h("div",{class:"form-row"},h("label",{for:k},"CAP/RIC "+(i+1)),input),bpwSelect("bpwAlert"+(i+1),"Alert "+(i+1),Array.from({length:10},(_,j)=>[j,"Tone "+(j+1)]),0)];
    }).flat();
    const parts = [
      h("h3",{},"Background Pager Watch (BPW)"),
      h("p",{},"Radio-wide independent paging. Enabling BPW disables dual watch. Blank CAP codes are unused."),
      h("div",{class:"form-grid ed-radio-form"},
        toggle("bpwEnabled","Background Pager Watch",false),
        h("div",{class:"form-row"},h("label",{for:"bpw-mhz"},"Pager frequency (MHz)"),freq),
        bpwSelect("bpwBaud","Baud",[[1200,"1200"],[2400,"2400"]],1200),
        toggle("bpwAll","Receive all CAP codes",false),
        toggle("bpwRepeat","Repeat alert",false),
        toggle("bpwSmart","Protect active FM conversation",true),
        bpwSelect("bpwVolume","Alert volume",[[0,"Off"],[30,"30%"],[60,"60%"],[100,"100%"]],100),
        ...capRows),
      h("div", { class: "form-grid ed-radio-form" },''')
    q.write_text(s)
  for q in base.rglob('*.js'):
   s=q.read_text()
   t=re.sub(r'kv\.js(?:\?v=[\w.-]+)?','kv.js?v=0935',s)
   if t!=s:q.write_text(t)
 for base in (root/'tools/site-overlay',root/'build/current/build/site',root/'build/current/site'):
  for q in base.rglob('*.html'):
   s=q.read_text(); t=re.sub(r'(editor/app\.js)(?:\?v=[\w.-]+)?',r'\1?v=0935',s)
   if t!=s:q.write_text(t)

def team_cps(root):
 import re
 for base in (root/'tools/site-overlay',root/'build/current/build/site',root/'build/current/site'):
  for q in base.rglob('kv.js'):
   if q.parent.name!='codeplug': continue
   s=q.read_text()
   if 'name: "teamTrackEnabled"' not in s:
    rows=['  { name: "teamTrackEnabled", key: 0x0050, type: "bool", size: 1, min: 0, max: 1 },']
    rows += ['  { name: "teamTrackChannel%d", key: 0x%04x, type: "uint", size: 2, min: 0, max: 65535 },'%(i+1,0x51+i) for i in range(10)]
    s=s.replace('export const KEYS = [','export const KEYS = [\n'+'\n'.join(rows));q.write_text(s)
  for q in base.rglob('app.js'):
   if q.parent.name!='editor': continue
   s=q.read_text()
   if 'TeamTrack — channel permissions' in s: continue
   a='h("h3",{},"Background Pager Watch (BPW)"),'
   if s.count(a)!=1: raise RuntimeError('Missing BPW layout: '+str(q))
   s=s.replace(a,'''h("h3",{},"TeamTrack — channel permissions"),
      h("p",{},"Choose up to ten stored analog amateur simplex channels. TeamTrack RF reporting is blocked on all other channels while enabled. Personal radio service convenience modes are receive-only."),
      h("div",{class:"form-grid ed-radio-form"},
        toggle("teamTrackEnabled","Enable TeamTrack",false),
        ...Array.from({length:10},(_,i)=>bpwSelect("teamTrackChannel"+(i+1),"Allowed channel "+(i+1),[[0,"None"],...S.model.channels.filter(c=>Number.isInteger(c.number)&&c.number>0 && c.rxHz===c.txHz && c.mode==="fm" && !c.rxOnly && ((c.rxHz>=144000000&&c.rxHz<=148000000)||(c.rxHz>=420000000&&c.rxHz<=450000000)) && ((c.txHz>=144000000&&c.txHz<=148000000)||(c.txHz>=420000000&&c.txHz<=450000000))).map(c=>[c.number,c.number+" — "+c.name])],0))),
      '''+a)
   q.write_text(s)
