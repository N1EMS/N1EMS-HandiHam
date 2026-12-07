const defaults=()=>({count:2,direction:1,gate:true,reset:1,alert:0,volume:0,timeout:30,h1:600,h2:900,h3:1270,h4:1400,h5:1530,m1:1000,m2:3000,m3:70,m4:70,m5:70});
const sel=(key,label,options)=>({key,label,type:'select',options:()=>options});
const qc=[288.5,296.5,304.7,313,321.7,330.5,339.6,349,358.6,368.5,378.6,389,399.8,410.8,422.1,433.7,445.7,457.9,470.5,483.5,496.8,510.5,524.6,539,553.9,569.1,584.8,600.9,617.4,634.5,652,669.9,688.3,707.3,726.8,746.8,767.4,788.5,810.2,832.5,855.5,879,903.2,928.1,953.7,979.9,1006.9,1034.7,1063.2,1092.4,1122.5,1153.4,1185.2,1217.8,1251.4,1285.8,1321.2,1357.6,1395,1433.4,1472.9,1513.5,1555.2,1598,1642,1687.2,1733.7,1781.5,1830.5,1881,1930.2,1989,2043.8];
const tone=(i)=>({key:'h'+i,label:'Tone '+i+' Hz',type:'select',options:()=>[...new Set([...qc.filter(x=>x>=300),600,900,1270,1400,1530,1060,1160,871.5,1082.1,871.1,701.2,871.3,1081.6,871.2,700.4])].sort((a,b)=>a-b).map(x=>[x,x.toFixed(1)+' Hz'])});
const num=(key,label,min,max)=>({key,label,type:'int',min,max});
function encode(p){p={...defaults(),...p};let b=new Uint8Array(32),v=new DataView(b.buffer); const check=(x,l,h)=>{if(!Number.isInteger(x)||x<l||x>h)throw Error('Invalid selective call setting');return x;};if(![2,5].includes(p.count))throw Error('Select two or five tones');b[0]=2;b[1]=p.count;b[2]=check(p.direction,1,3)|(p.gate?4:0);b[3]=check(p.reset,0,2);b[4]=check(p.alert,0,9);b[5]=check(p.volume,0,3);v.setUint16(6,check(p.timeout,1,3600),true);for(let i=1;i<=5;i++){let h=check(Math.round(Number(p['h'+i])*10),3000,30000);if(i<=p.count&&i>1&&h===Math.round(Number(p['h'+(i-1)])*10))throw Error('Adjacent tones must differ');v.setUint16(8+(i-1)*4,h,true);v.setUint16(10+(i-1)*4,check(p['m'+i],40,5000),true);}return b;}
function decode(b){let p=defaults();if(b?.length!==32||![1,2].includes(b[0]))return p;let v=new DataView(b.buffer,b.byteOffset,b.byteLength);Object.assign(p,{count:b[1],direction:b[2]&3,gate:!!(b[2]&4),reset:b[3],alert:b[4],volume:b[5],timeout:v.getUint16(6,true)});for(let i=1;i<=5;i++){p['h'+i]=v.getUint16(8+(i-1)*4,true)/(b[0]===2?10:1);p['m'+i]=v.getUint16(10+(i-1)*4,true);}return p;}
export const selectiveKind={id:12,feature:'SELECTIVE',systemType:null,contacts:false,ownFreqs:true,defaultTx:false,recordFields:[],flags:{},newParams:defaults,encode,decode,fields:()=>[sel('count','Selective call format',[[2,'Two tone'],[5,'Five tone']]),sel('direction','Direction',[[1,'Receive'],[2,'Transmit'],[3,'Receive and transmit']]),{key:'gate',label:'Selective squelch',type:'bool'},sel('reset','Reset',[[0,'Manual (monitor release)'],[1,'Carrier drop'],[2,'Timed']]),num('timeout','Reset seconds',1,3600),sel('alert','Alert pattern',Array.from({length:10},(_,i)=>[i,String(i+1)])),sel('volume','Alert volume',[[0,'High'],[1,'Low'],[2,'Medium'],[3,'Silent']]),...Array.from({length:5},(_,i)=>[tone(i+1),num('m'+(i+1),'Tone '+(i+1)+' milliseconds',40,5000)]).flat()],validate(c,p,problem){try{encode(p);}catch(e){problem.err('count','range',{min:2,max:5});}}};

// Six persistent named banks in the mode-settings record.
const bankDefaults=()=>({...defaults(),allHz:900,allSeconds:0,allAlert:0,allTx:false});
const legacyEncode=encode, legacyDecode=decode;
function encodeBank(p){const b=legacyEncode(p),v=new DataView(b.buffer);b[0]=3;const secs=Number(p.allSeconds||0);if(secs!==0&&(!Number.isInteger(secs)||secs<6||secs>30))throw Error('All Call duration must be 6–30 seconds or 0 (off)');const h=Math.round(Number(p.allHz??900)*10);if(!Number.isInteger(h)||h<3000||h>30000)throw Error('Invalid All Call frequency');v.setUint16(28,h,true);b[30]=secs;b[31]=Number(p.allAlert||0)|(p.allTx?128:0);return b;}
function decodeBank(b){const p=legacyDecode(Uint8Array.from(b,(x,i)=>i===0?2:x));return {...p,allHz:new DataView(b.buffer,b.byteOffset,b.byteLength).getUint16(28,true)/10,allSeconds:b[30],allAlert:b[31]&15,allTx:!!(b[31]&128)};}
const newSettings=()=>Object.fromEntries(Array.from({length:6},(_,i)=>Object.entries({...bankDefaults(),name:'Bank '+(i+1)}).map(([k,v])=>['b'+i+'_'+k,v])).flat());
function unpack(s,i){return Object.fromEntries(Object.entries(s).filter(([k])=>k.startsWith('b'+i+'_')).map(([k,v])=>[k.slice(3),v]));}
const oldFields=selectiveKind.fields;
selectiveKind.settings={newFields:newSettings,decode(b){const s=newSettings();if(b?.length!==288)return s;for(let i=0;i<6;i++){const p=decodeBank(b.subarray(i*48,i*48+32));p.name=new TextDecoder().decode(b.subarray(i*48+32,i*48+48)).replace(/\0.*$/,'');for(const [k,v] of Object.entries(p))s['b'+i+'_'+k]=v;}return s;},encode(s){const b=new Uint8Array(288);for(let i=0;i<6;i++){const p=unpack(s,i);b.set(encodeBank(p),i*48);b.set(new TextEncoder().encode(p.name||'').slice(0,16),i*48+32);}return b;},fields:()=>Array.from({length:6},(_,i)=>[{key:'name',label:'Bank '+(i+1)+' name',type:'text'},...oldFields(),num('allHz','All Call Hz',300,3000),num('allSeconds','All Call seconds (0 off, 6–30)',0,30),sel('allAlert','All Call alert',Array.from({length:10},(_,j)=>[j,String(j+1)])),{key:'allTx',label:'Send All Call instead of individual on PTT',type:'bool'}].map(f=>({...f,key:'b'+i+'_'+f.key,label:'Bank '+(i+1)+' — '+f.label}))).flat(),validate(s,problem){try{this.encode(s);}catch(e){problem.err('bank','range',{min:0,max:30});}}};
selectiveKind.newParams=()=>({bank:1});
selectiveKind.decode=b=>b?.length===2&&b[0]===3?{bank:b[1]+1}:{...legacyDecode(b),bank:0};
selectiveKind.encode=p=>p.bank?Uint8Array.of(3,p.bank-1):legacyEncode(p);
selectiveKind.fields=()=>[sel('bank','Selective call bank (0 retains legacy settings)',Array.from({length:7},(_,i)=>[i,i?'Bank '+i+(liveModel?.modeSettings?.[12]?.['b'+(i-1)+'_name']?' — '+liveModel.modeSettings[12]['b'+(i-1)+'_name']:''):'Legacy channel']))];
selectiveKind.validate=(c,p,problem)=>{if(!Number.isInteger(p.bank)||p.bank<0||p.bank>6)problem.err('bank','range',{min:0,max:6});};

// Dedicated accessible bank editor, backed by the live CPS model.
let liveModel;
export function bindSelectiveBanks(m){liveModel=m;}
if(typeof document!=='undefined'){
 const mount=()=>{
 if(document.getElementById('hh-bank-launch'))return;
 const button=document.createElement('button');button.id='hh-bank-launch';button.type='button';button.textContent='Selective Call Banks';
 const dialog=document.createElement('dialog');dialog.setAttribute('aria-label','Selective Call Banks');dialog.style.maxWidth='90vw';dialog.style.maxHeight='85vh';
 const heading=document.createElement('h2');heading.textContent='Selective Call Banks';dialog.append(heading);
 const bank=document.createElement('select');bank.setAttribute('aria-label','Bank');dialog.append(bank);
 const body=document.createElement('div');dialog.append(body);
 const close=document.createElement('button');close.textContent='Apply bank settings and close';close.type='button';dialog.append(close);
 let draft;
 function render(){body.replaceChildren();const i=Number(bank.value),prefix='b'+i+'_';const p=unpack(draft,i);
 const fields=[{key:'name',label:'Bank name',type:'text'},...oldFields().filter(f=>!(p.count===2&&/^[hm][345]$/.test(f.key))&&!(p.reset!==2&&f.key==='timeout')),num('allHz','All Call frequency Hz',300,3000),num('allSeconds','All Call duration seconds (0 off, 6–30)',0,30),sel('allAlert','All Call alert',Array.from({length:10},(_,j)=>[j,String(j+1)])),{key:'allTx',label:'Send All Call on PTT instead of individual sequence',type:'bool'}];
 for(const f of fields){
 const label=document.createElement('label');label.style.display='block';label.style.margin='0.6em';label.textContent=f.label+' ';
 const isTone=/^h[1-5]$/.test(f.key)||f.key==='allHz';
 if(isTone){
  const input=document.createElement('input'); input.type='text';input.inputMode='decimal';input.required=true;input.value=String(p[f.key]);
  input.setAttribute('aria-label',f.label+' — enter frequency in Hz or choose a suggestion');
  const dl=document.createElement('datalist');dl.id='hh-frequency-'+i+'-'+f.key;
  for(const [v,t] of tone(1).options()){const o=document.createElement('option');o.value=String(v);o.label=t;dl.append(o);}
  input.setAttribute('list',dl.id);
  input.addEventListener('input',()=>{const raw=input.value.trim();const v=Number(raw);const valid=/^\d+(?:\.\d)?$/.test(raw)&&v>=300&&v<=3000;input.setCustomValidity(valid?'':'Enter 300–3000 Hz, with at most one decimal place.');draft[prefix+f.key]=valid?v:NaN;});
  label.append(input,dl);body.append(label);continue;
 }
 let input=document.createElement(f.type==='select'?'select':'input');
 if(f.type==='select'){let opts=f.options();if(!opts.some(o=>Number(o[0])===Number(p[f.key])))opts=[...opts,[p[f.key],String(p[f.key])]];for(const [v,t] of opts){const o=document.createElement('option');o.value=v;o.textContent=t;input.append(o);}input.value=p[f.key];}
 else{input.type=f.type==='bool'?'checkbox':f.type==='text'?'text':'number';if(f.type==='bool')input.checked=!!p[f.key];else input.value=p[f.key];if(f.min!==undefined)input.min=f.min;if(f.max!==undefined)input.max=f.max;}
 input.addEventListener('change',()=>{draft[prefix+f.key]=f.type==='bool'?input.checked:f.type==='text'?input.value:Number(input.value);if(['count','reset'].includes(f.key))render();});label.append(input);body.append(label);
 }
 }
 button.onclick=()=>{if(!liveModel){alert('Read or open a codeplug first.');return;}draft={...selectiveKind.settings.newFields(),...liveModel.modeSettings?.[12]};bank.replaceChildren();for(let i=0;i<6;i++){const o=document.createElement('option');o.value=i;o.textContent='Bank '+(i+1)+' — '+draft['b'+i+'_name'];bank.append(o);}render();dialog.showModal();};
 bank.onchange=render;close.onclick=()=>{try{selectiveKind.settings.encode(draft);liveModel.modeSettings??={};liveModel.modeSettings[12]=draft;dialog.close();}catch(e){alert(e.message);}};
 document.body.append(dialog);
 function place(){
  if(!dialog.isConnected)document.body.append(dialog);
  const controls=[...document.querySelectorAll('button,[role="tab"],a')];
  const systems=controls.find(el=>el!==button && /^Systems(?:\s*\d+)?$/.test(el.textContent.trim()));
  if(systems && systems.parentElement){
   if(button.previousElementSibling!==systems){
    button.className=systems.className;
    systems.insertAdjacentElement('afterend',button);
   }
  }else{
   const nav=document.querySelector('main')||document.body;
   if(button.parentElement!==nav)nav.prepend(button);
  }
  // Always provide an entry point inside the channel editor, adjacent to the bank selector.
  for(const select of document.querySelectorAll('select')){
   if(select===bank || dialog.contains(select))continue;
   if(![...select.options].some(o=>o.textContent.includes('Legacy channel')))continue;
   if(![...select.options].some(o=>o.textContent.startsWith('Bank 6')))continue;
   const host=select.parentElement;if(!host||host.querySelector('[data-hh-bank-edit]'))continue;
   const edit=document.createElement('button');edit.type='button';edit.dataset.hhBankEdit='1';
   edit.textContent='Configure Banks 1–6';edit.style.display='block';edit.style.marginTop='0.75em';
   edit.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();button.click();if(dialog.open){bank.value=String(Math.max(0,Number(select.value)-1));render();}});
   host.append(edit);
  }
 }
 button.addEventListener('click',e=>e.stopPropagation());
 place();
 const observer=new MutationObserver(place);
 observer.observe(document.body,{childList:true,subtree:true});
 setInterval(place,500);

 };if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mount);else mount();
}

// Bank parameters are edited in the dedicated dialog rather than duplicated in General.
selectiveKind.settings.fields=()=>[];
