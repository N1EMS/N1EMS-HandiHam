// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Jason M. Valley (HandiHam)
import {conventional,validName,keyOf,encodeBanks,MAX_BANKS,MAX_TG} from "../codeplug/hhbanks.js";
export function hhBanksTab(api){
 const {h,model:m}=api, state=m.hhBanks;
 const root=h("section",{},h("h2",{},"Talkgroup Banks"));
 if(!state||state.blocked){root.append(h("p",{class:"notice bad"},"Unsupported bank format. Editing disabled."));return root;}
 let banks=state.banks.map(b=>({...b,entries:b.entries.map(e=>({...e}))})),active=banks[0]?.slot;
 const assignments=new Map(m.channels.filter(conventional).map(c=>[c,c.hhBank||0]));
 const body=h("div",{}), status=h("p",{role:"status","aria-live":"polite"});
 const btn=(s,f,attrs={})=>h("button",{type:"button",class:"btn",onclick:f,...attrs},s);
 const refresh=()=>{
  const bank=banks.find(b=>b.slot===active)||banks[0];active=bank.slot;
  const pick=h("select",{"aria-label":"Talkgroup bank"},...banks.map(b=>h("option",{value:String(b.slot)},b.name)));
  pick.value=String(active);
  pick.addEventListener("change",()=>{active=Number(pick.value);refresh();});
  const name=h("input",{value:bank.name,maxlength:15,"aria-label":"Bank name",oninput:e=>{bank.name=e.target.value;}});
  const newName=h("input",{type:"text",maxlength:15,placeholder:"BM_USA","aria-label":"New talkgroup name"});
  const newId=h("input",{type:"number",min:1,max:16777215,placeholder:"93","aria-label":"New talkgroup ID"});
  const newType=h("select",{"aria-label":"New call type"},h("option",{value:"group"},"Group"),h("option",{value:"private"},"Private"));
  const add=()=>{
   const x={name:newName.value.trim(),id:Number(newId.value),type:newType.value};
   if(!validName(x.name)||!Number.isInteger(x.id)||x.id<1||x.id>0xffffff){status.textContent="Enter a name and valid DMR ID.";return;}
   if(bank.entries.length>=MAX_TG||bank.entries.some(y=>keyOf(y)===keyOf(x))){status.textContent="Bank full or duplicate ID/type.";return;}
   bank.entries.push(x);status.textContent="Talkgroup added. Apply banks to keep this change.";refresh();
  };
  const rows=bank.entries.map((x,i)=>{
   const n=h("input",{value:x.name,maxlength:15,"aria-label":`Entry ${i+1} name`,oninput:e=>x.name=e.target.value});
   const id=h("input",{type:"number",min:1,max:16777215,value:String(x.id),"aria-label":`Entry ${i+1} ID`,oninput:e=>x.id=Number(e.target.value)});
   const t=h("select",{"aria-label":`Entry ${i+1} type`},h("option",{value:"group"},"Group"),h("option",{value:"private"},"Private"));t.value=x.type;t.addEventListener("change",()=>x.type=t.value);
   return h("tr",{},h("td",{},n),h("td",{},id),h("td",{},t),h("td",{},btn("Remove",()=>{bank.entries.splice(i,1);refresh();},{"aria-label":`Remove ${x.name}`})));
  });
  const table=h("table",{style:"width:100%"},h("thead",{},h("tr",{},...["Name","ID","Type","Action"].map(s=>h("th",{scope:"col"},s)))),h("tbody",{},...rows));
  const channelTable=h("table",{style:"width:100%"},h("thead",{},h("tr",{},h("th",{scope:"col"},"Channel"),h("th",{scope:"col"},"Talkgroup bank"))),
   h("tbody",{},...[...assignments].map(([c,slot])=>{const s=h("select",{"aria-label":`Talkgroup bank for ${c.name}`},h("option",{value:"0"},"All contacts"),...banks.map(b=>h("option",{value:String(b.slot)},b.name)));s.value=String(slot);s.addEventListener("change",()=>assignments.set(c,Number(s.value)));return h("tr",{},h("th",{scope:"row"},`${c.number}. ${c.name}`),h("td",{},s));})));
  body.replaceChildren(h("div",{class:"ed-bar"},h("label",{},"Bank ",pick),btn("Add bank",()=>{
   const slot=Array.from({length:MAX_BANKS},(_,i)=>i+1).find(s=>!banks.some(b=>b.slot===s));if(!slot)return;
   banks.push({slot,name:`Bank ${slot}`,entries:[]});active=slot;refresh();
  },{disabled:banks.length>=MAX_BANKS}),btn("Delete bank",()=>{
   if(banks.length<=1)return;if(!confirm(`Delete ${bank.name}? Its channels will use All contacts.`))return;
   banks=banks.filter(b=>b.slot!==bank.slot);for(const [c,s] of assignments)if(s===bank.slot)assignments.set(c,0);active=banks[0].slot;refresh();
  },{disabled:banks.length<=1})),h("p",{},`${banks.length} of 10 banks · ${bank.entries.length} of 64 entries in this bank`),h("label",{},"Bank name ",name),
  h("h3",{},"Talkgroup entries"),h("div",{class:"ed-bar"},h("label",{},"Name ",newName),h("label",{},"ID ",newId),h("label",{},"Type ",newType),btn("Add talkgroup",add)),table,
  h("h3",{},"Channel assignments"),channelTable,btn("Apply banks",()=>{
   const wanted={banks:banks.map(b=>({...b,name:b.name.trim(),entries:b.entries.map(e=>({...e,name:e.name.trim()}))})),blocked:false,migrated:state.migrated};
   try{
    const copy={...m,hhBanks:wanted,channels:m.channels.map(c=>({...c,hhBank:assignments.get(c)||0}))};
    encodeBanks(copy,m.base.clone().bytes);
   }catch(e){status.textContent=e.message==="codeplug settings area full"?"Shared codeplug settings storage is full. Remove entries or banks.":e.message;return;}
   api.change("Edit talkgroup banks",()=>{m.hhBanks=wanted;for(const [c,slot] of assignments)c.hhBank=slot;});api.say("Talkgroup banks applied. Save a backup or Write to radio.","ok");
  }));
 };
 root.append(h("p",{},"Independent named group/private targets; no master-contact slots required. Assign banks only to saved conventional DMR channels. RX lists and trunked systems are unchanged."),body,status);
 refresh();return root;
}
