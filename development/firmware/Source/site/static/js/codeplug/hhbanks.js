// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Jason M. Valley (HandiHam)
import {decodeArea,getValue,setValue,deleteValue,putArea,encodeArea} from "./kv.js";
export const DIR=0xD1, MAX_BANKS=10, MAX_TG=64, DIR_LEN=673, ROW=20;
export const conventional=c=>c.mode==="dmr"&&!c.kind;
const enc=new TextEncoder(), dec=new TextDecoder();
export const validName=s=>typeof s==="string"&&/^[ -~]{1,15}$/.test(s)&&s.trim()===s;
const readName=(b,o)=>{const v=b.subarray(o,o+15),n=v.indexOf(0);return dec.decode(n<0?v:v.subarray(0,n));};
const writeName=(b,o,n)=>{if(!validName(n))throw Error("Use 1–15 printable characters for names.");b.set(enc.encode(n),o);};
export const keyOf=x=>x.id+(x.type==="private"?0:0x1000000);
const blank=()=>({banks:[{slot:1,name:"Talkgroups",entries:[]}],blocked:false});
const bankKey=slot=>DIR+slot;
export function readBanks(bytes,channels,contacts=[]){
 const area=decodeArea(bytes), raw=getValue(area.entries,DIR), result=blank();
 if(area.state==="newer")return {...result,blocked:true};
 if(!raw){
  // Migrate an explicitly configured R5 record, retaining IDs/types and resolving names from the existing contacts.
  const old=getValue(area.entries,0xD0);
  if(old?.length===804&&old[0]===1){
   const view=new DataView(old.buffer,old.byteOffset,old.length);
   result.banks=Array.from({length:2},(_,i)=>{
    const entries=[];
    for(let j=0;j<64;j++){
     const key=view.getUint32(292+256*i+4*j,true),id=key&0xffffff,type=key&0x1000000?"group":"private";
     if(!id||key>0x1ffffff||entries.some(x=>keyOf(x)===key))continue;
     const c=contacts.find(c=>c.id===id&&(c.type==="private")===(type==="private"));
     const name=c?.name?.trim().replace(/[^ -~]/g,"?").slice(0,15)||String(id);entries.push({name,id,type});
    }
    return {slot:i+1,name:readName(old,1+16*i)||`Bank ${i+1}`,entries};
   });
   for(const c of channels){const i=c.number-1;if(i>=0&&i<1024){const s=(old[33+(i>>2)]>>(2*(i&3)))&3;c.hhBank=s<=2?s:0;}}
   result.migrated=true;
  }
  return result;
 }
 if(raw.length!==DIR_LEN||raw[0]!==1)return {...result,blocked:true};
 result.banks=[];
 for(let slot=1;slot<=MAX_BANKS;slot++){
  const name=readName(raw,1+16*(slot-1));if(!name)continue;
  const record=getValue(area.entries,bankKey(slot)), entries=[];
  if(record){
   if(record[0]!==1||(record.length-1)%ROW||record.length>1+ROW*MAX_TG)return {...blank(),blocked:true};
   const v=new DataView(record.buffer,record.byteOffset,record.length);
   for(let o=1;o<record.length;o+=ROW){const k=v.getUint32(o,true),id=k&0xffffff;if(id&&k<=0x1ffffff)entries.push({id,type:k&0x1000000?"group":"private",name:readName(record,o+4)||String(id)});}
  }
  result.banks.push({slot,name,entries});
 }
 for(const c of channels){const i=c.number-1;if(i>=0&&i<1024){const s=(raw[161+(i>>1)]>>(4*(i&1)))&15;c.hhBank=result.banks.some(b=>b.slot===s)?s:0;}}
 return result;
}
function pack(state,channels){
 const dir=new Uint8Array(DIR_LEN);dir[0]=1;
 const out=new Map([[DIR,dir]]), slots=new Set();
 for(const b of state.banks){
  if(!Number.isInteger(b.slot)||b.slot<1||b.slot>MAX_BANKS||slots.has(b.slot))throw Error("Ten banks maximum.");
  slots.add(b.slot);writeName(dir,1+16*(b.slot-1),b.name);
  if(b.entries.length>MAX_TG)throw Error("64 entries maximum per bank.");
  if(!b.entries.length)continue;
  const rec=new Uint8Array(1+ROW*b.entries.length),v=new DataView(rec.buffer);rec[0]=1;const keys=new Set();
  b.entries.forEach((e,i)=>{
   if(!Number.isInteger(e.id)||e.id<1||e.id>0xffffff||!["group","private"].includes(e.type))throw Error("Invalid DMR ID or call type.");
   const k=keyOf(e);if(keys.has(k))throw Error("Duplicate ID and call type in bank.");keys.add(k);
   const o=1+ROW*i;v.setUint32(o,k,true);writeName(rec,o+4,e.name);
  });out.set(bankKey(b.slot),rec);
 }
 for(const c of channels){if(!conventional(c)||!slots.has(c.hhBank))continue;const i=c.number-1;if(!Number.isInteger(i)||i<0||i>=1024)throw Error("Invalid channel slot.");dir[161+(i>>1)]|=c.hhBank<<(4*(i&1));}
 return out;
}
const eq=(a,b)=>a&&b&&a.length===b.length&&a.every((x,i)=>x===b[i]);
export function encodeBanks(m,bytes){
 const state=m.hhBanks;if(!state||state.blocked)return;
 const area=decodeArea(bytes),old=getValue(area.entries,DIR);
 const changed=state.migrated||state.banks.length!==1||state.banks[0].slot!==1||state.banks[0].name!=="Talkgroups"||state.banks[0].entries.length||m.channels.some(c=>conventional(c)&&c.hhBank);
 if(!old&&!changed)return;
 if(!state.banks.length)throw Error("Keep at least one bank.");
 const desired=pack(state,m.channels);
 let entries=area.entries,dirty=false;
 for(let k=DIR;k<=DIR+MAX_BANKS;k++){
  const next=desired.get(k),prev=getValue(entries,k);
  if(next?eq(prev,next):!prev)continue;
  entries=next?setValue(entries,k,next):deleteValue(entries,k);dirty=true;
 }
 // R5 record retained until explicit migration, then removed to regain storage; backup old codeplug before writing.
 if(state.migrated&&getValue(entries,0xD0)){entries=deleteValue(entries,0xD0);dirty=true;}
 if(dirty&&!putArea(bytes,entries))throw Error("Unsupported settings area.");
}
export function mergeBanks(file,radio,desired){
 if(!desired||!getValue(desired,DIR))return;
 const dest=decodeArea(radio),area=decodeArea(file);
 const old=getValue(dest.entries,DIR);if(dest.state==="newer"||(old&&(old.length!==DIR_LEN||old[0]!==1)))throw Error("Unsupported radio bank format.");
 let entries=area.entries;
 for(let k=DIR;k<=DIR+MAX_BANKS;k++){const v=getValue(desired,k);entries=v?setValue(entries,k,v):deleteValue(entries,k);}
 if(!putArea(file,entries))throw Error("Could not merge bank settings.");
}
