import re
def firmware(root):
 p=root/'core/radio/radio_sm.c';s=p.read_text()
 def edit(a,b):
  nonlocal s
  assert s.count(a)==1,a
  s=s.replace(a,b)
 edit('static uint8_t pager_alerts[10];','''static uint8_t pager_alerts[10];
 // Legacy 0..9 uses the shared repeat setting; 0x80 marks an individual repeat choice.
 static bool pager_alert_valid(unsigned v) {
  return v<=9u || ((v & ~0xcfu)==0u && (v & 0x80u) && (v & 15u)<=9u);
 }''')
 edit('if (b[5] > 9) valid = false;','if (!pager_alert_valid(b[5])) valid = false;')
 edit('|| b[j+4] > 9) valid = false;','|| !pager_alert_valid(b[j+4])) valid = false;')
 edit('bpw_alert[i]<=9?bpw_alert[i]:0','pager_alert_valid(bpw_alert[i])?bpw_alert[i]:0')
 edit('pager_last_alert = alert < 10 ? alert : 0;','pager_last_alert = (alert & 15u) < 10 ? (alert & 15u) : 0;')
 edit('pager_repeating = pager_repeat;','pager_repeating = (alert & 0x80u) ? (alert & 0x40u)!=0 : pager_repeat;')
 # Silent messages must not inherit repeating audio from a previous message; global volume remains untouched.
 p.write_text(s)

PANEL_JS=r'''
// Accessible per-CAP controls; numbered radio choices are mutually exclusive.
const hhAlertNames=["Triple pulse","Two-tone warble","Rapid pulses","Low-high","Double long","Rising call","Descending call","Long tone","Short-short-long","Alternating urgent"];
function hhChoices(id,title,values,selected,update) {
 const group=h("fieldset",{style:"border:0;padding:0;margin:8px 0;min-width:0"},h("legend",{},title));
 const grid=h("div",{style:"display:flex;flex-wrap:wrap;gap:8px 16px"});
 for(const [v,label] of values) {
  const opt=h("input",{type:"radio",name:id,value:v});opt.checked=selected===v;
  opt.addEventListener("change",()=>{if(opt.checked)update(v);});
  grid.append(h("label",{style:"display:inline-flex;align-items:center;gap:6px"},opt,label));
 }
 group.append(grid);return group;
}
function hhCapPanel(prefix,i,cap,encoded,legacyRepeat,update,required=false) {
 const id=prefix+"-"+i;
 const box=h("fieldset",{style:"grid-column:1/-1;border:1px solid var(--line, #777);border-radius:7px;padding:12px;margin:5px 0;min-width:0"},h("legend",{},"CAP "+i));
 const num=h("input",{id:id+"-number",type:"number",min:0,max:2097151,step:1,value:cap<0||cap>2097151?"":cap,required});
 const valid=()=>num.value===""?!required:Number.isInteger(Number(num.value))&&Number(num.value)>=0&&Number(num.value)<=2097151;
 let alert=encoded&15, repeat=(encoded&128)?!!(encoded&64):!!legacyRepeat;
 const packed=()=>128|(repeat?64:0)|alert;
 const save=()=>{if(valid())update(num.value===""?-1:Number(num.value),packed());};
 num.addEventListener("change",save);
 const check=h("input",{type:"checkbox"});check.checked=repeat;
 check.addEventListener("change",()=>{repeat=check.checked;save();});
 box.append(h("div",{style:"display:flex;align-items:center;gap:10px;flex-wrap:wrap"},h("label",{for:id+"-number"},"CAP/RIC number"),num),hhChoices(id+"-sound","Alert sound",hhAlertNames.map((n,j)=>[j,(j+1)+". "+n]),alert,v=>{alert=v;save();}),h("label",{style:"display:flex;align-items:center;gap:8px"},check,"Repeat until inbox read"));
 return {box,valid,number:()=>num.value===""?-1:Number(num.value),packed};
}
'''
def cps(root):
 for base in (root/'tools/site-overlay',root/'build/current/build/site',root/'build/current/site'):
  for q in base.rglob('mode_pocsag.js'):
   if q.parent.name!='codeplug':continue
   s=q.read_text()
   a='const alertOK=v=>Number.isInteger(v)&&v>=0&&v<10;'
   b='const alertOK=v=>Number.isInteger(v)&&((v>=0&&v<10)||(v>=128&&v<=207&&(v&~0xcf)===0&&(v&15)<10));'
   if a in s:s=s.replace(a,b)
   elif b not in s:raise RuntimeError(str(q))
   q.write_text(s)
  for q in base.rglob('kv.js'):
   if q.parent.name!='codeplug':continue
   s=q.read_text();s=re.sub(r'(name: "bpwAlert\d+"[^\n]*max: )9\b',r'\g<1>207',s);q.write_text(s)
  for q in base.rglob('views.js'):
   if q.parent.name!='editor':continue
   s=q.read_text()
   if 'function hhCapPanel(' not in s:
    a='export function channelForm('
    assert s.count(a)==1
    s=s.replace(a,PANEL_JS+'\n'+a)
    a='\t\tfor (const spec of mod.fields()) {'
    b=r'''		if(k.id===11) {
			let panels=[], pane, volume, all, fast, fallbackRepeat;
			const render=(w)=>{
				pane=h("div",{style:"grid-column:1/-1"});
				const fill=()=>{
					const p=w.kind===11?(w.params??{}):{};
					all=h("input",{type:"checkbox"});all.checked=!!p.all;
					fast=h("input",{type:"checkbox"});fast.checked=!!p.fast;
					fallbackRepeat=h("input",{type:"checkbox"});fallbackRepeat.checked=!!p.repeat;
					volume=p.volume??0;
					panels=Array.from({length:10},(_,j)=>{const k=j?String(j+1):"";return hhCapPanel("channel-cap",j+1,p["cap"+k]??(j?-1:0),p["alert"+k]??j,p.repeat,()=>{},j===0);});
					pane.replaceChildren(h("div",{},h("label",{},all," Receive all CAP codes")," ",h("label",{},fast," 2400 baud"),hhChoices("channel-volume","Alert volume (all CAP codes)",[[0,"High"],[1,"Low"],[2,"Medium"],[3,"Silent"]],volume,v=>volume=v),h("label",{},fallbackRepeat," Repeat unmatched CAP alerts")), ...panels.map(x=>x.box));
				};
				pane._hhFill=fill;fill();return pane;
			};
			kindFields.push({key:"k11.panels",type:"custom",show:on,render,parse:(w)=>{
				const bad=panels.flatMap((x,j)=>x.valid()?[]:["CAP "+(j+1)+": enter 0 to 2097151"+(j?" or leave blank":"")]);
				const seen=new Set();for(const x of panels){const n=x.number();if(n>=0){if(seen.has(n))bad.push("Duplicate CAP "+n);seen.add(n);}}
				if(bad.length)return bad;
				const p={...w.params,all:all.checked,fast:fast.checked,repeat:fallbackRepeat.checked,volume};
				panels.forEach((x,j)=>{const k=j?String(j+1):"";p["cap"+k]=x.number();p["alert"+k]=x.packed();});
				w.params=p;return [];
			}});
			continue;
		}
'''+a
    assert s.count(a)==1;s=s.replace(a,b)
    s=s.replace('const row = f.render();','const row = f.render(work);')
    a='if (f.type === "group" || f.type === "custom") {'
    assert s.count(a)==1
    s=s.replace(a,a+'\n                if (f.key === "k11.panels" && work.kind === 11 && lastKind !== 11) row._hhFill();')
    q.write_text(s)
  for q in base.rglob('app.js'):
   if q.parent.name!='editor':continue
   s=q.read_text()
   if 'function hhCapPanel(' not in s:
    a='function radioTab() {'
    assert s.count(a)==1;s=s.replace(a,PANEL_JS+'\n'+a)
    start=s.index('    const capRows=Array.from')
    end=s.index('    const parts = [',start)
    s=s[:start]+'''    const pagerSet=(key,value)=>change(t("editor.undo.edit"),()=>{S.model.general={...S.model.general,[key]:value};});
    const pagerCheck=(key,label,def)=>{const input=h("input",{type:"checkbox"});input.checked=g[key]??def;input.addEventListener("change",()=>pagerSet(key,input.checked));return h("label",{class:"form-check"},input,label);};
    const capRows=Array.from({length:10},(_,i)=>{
      const k="bpwCap"+(i+1),a="bpwAlert"+(i+1);
      return hhCapPanel("bpw-cap",i+1,g[k]??2097152,g[a]??0,g.bpwRepeat??false,(n,encoded)=>change(t("editor.undo.edit"),()=>{S.model.general={...S.model.general,[k]:n<0?2097152:n,[a]:encoded};})).box;
    });
'''+s[end:]
    for a,b in [
     ('toggle("bpwEnabled","Background Pager Watch",false)','pagerCheck("bpwEnabled","Background Pager Watch",false)'),
     ('bpwSelect("bpwBaud","Baud",[[1200,"1200"],[2400,"2400"]],1200)','hhChoices("bpw-baud","Baud",[[1200,"1200"],[2400,"2400"]],g.bpwBaud??1200,v=>pagerSet("bpwBaud",v))'),
     ('toggle("bpwAll","Receive all CAP codes",false)','pagerCheck("bpwAll","Receive all CAP codes",false)'),
     ('toggle("bpwRepeat","Repeat alert",false)','pagerCheck("bpwRepeat","Repeat unmatched or legacy CAP alerts",false)'),
     ('toggle("bpwSmart","Protect active FM conversation",true)','pagerCheck("bpwSmart","Protect active FM conversation",true)'),
     ('bpwSelect("bpwVolume","Alert volume",[[0,"Off"],[30,"30%"],[60,"60%"],[100,"100%"]],100)','hhChoices("bpw-volume","Alert volume (all CAP codes)",[[0,"Off"],[30,"30%"],[60,"60%"],[100,"100%"]],g.bpwVolume??100,v=>pagerSet("bpwVolume",v))')]:
      assert s.count(a)==1,a;s=s.replace(a,b)
    q.write_text(s)
  for q in base.rglob('*.js'):
   s=q.read_text();u=re.sub(r'(mode_pocsag|views)\.js(?:\?v=[\w.-]+)?',r'\1.js?v=0935',s)
   if u!=s:q.write_text(u)
