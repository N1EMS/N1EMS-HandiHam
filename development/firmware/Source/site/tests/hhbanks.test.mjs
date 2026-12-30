import {test} from "node:test";
import assert from "node:assert/strict";
import {writeFileSync} from "node:fs";
import {empty,decode,encode,newChannel,newContact,remove} from "../static/js/codeplug/model.js";
import {readBanks,encodeBanks,DIR,MAX_BANKS,mergeBanks} from "../static/js/codeplug/hhbanks.js";
import {decodeArea,getValue,putArea,areaForWrite} from "../static/js/codeplug/kv.js";
import {History} from "../static/js/editor/undo.js";
import {columns,channelForm} from "../static/js/editor/views.js";
const key=(b,k)=>getValue(decodeArea(b).entries,k);
test("one empty initial bank, no write on untouched codeplug",()=>{
 const m=empty();assert.deepEqual(m.hhBanks.banks,[{slot:1,name:"Talkgroups",entries:[]}]);assert.equal(key(encode(m).bytes,DIR),null);
});
test("ten independent named banks, full global contact list, 1024th channel, preserve trunk records and FM",()=>{
 const m=empty();
 m.contacts=Array.from({length:1024},(_,i)=>newContact({number:i+1,id:i+1,name:"C"+i}));
 m.channels=[newChannel({number:1,name:"BM",mode:"dmr",hhBank:1}),newChannel({number:1024,name:"Local",mode:"dmr",hhBank:10}),newChannel({number:2,name:"FM",mode:"fm",hhBank:1})];
 m.hhBanks.banks=Array.from({length:10},(_,i)=>({slot:i+1,name:i===0?"BrandMeister":i===9?"Local":"Bank "+(i+1),entries:i===0?[{name:"BM_USA",id:93,type:"group"},{name:"Parrot",id:310997,type:"private"}]:i===9?[{name:"Local",id:10,type:"group"},{name:"Other 93",id:93,type:"group"}]:[]}));
 putArea(m.base.bytes,[{key:0x2222,value:Uint8Array.of(6,7)}]);
 const img=encode(m),r=decode(img);
 assert.equal(r.contacts.length,1024);assert.deepEqual(r.hhBanks.banks,m.hhBanks.banks);assert.equal(r.channels.find(c=>c.number===1024).hhBank,10);assert.equal(r.channels.find(c=>c.number===2).hhBank,0);
 assert.equal(key(img.bytes,DIR).length,673);assert.equal(key(img.bytes,DIR)[161],1);assert.equal(key(img.bytes,DIR)[672],0xa0);
 assert.deepEqual(key(img.bytes,0x2222),Uint8Array.of(6,7));assert.deepEqual(encode(r).bytes,img.bytes);
 if(process.env.HH_FIXTURE){for(const k of [DIR,DIR+1,DIR+10])writeFileSync(process.env.HH_FIXTURE+"-"+k+".bin",key(img.bytes,k));}
 const h=new History();h.record(r);r.hhBanks={...r.hhBanks,banks:r.hhBanks.banks.slice(0,9)};r.channels.find(c=>c.number===1024).hhBank=0;assert.equal(key(encode(r).bytes,DIR+10),null);h.undo(r);assert.equal(r.hhBanks.banks.length,10);assert.equal(r.channels.find(c=>c.number===1024).hhBank,10);
 const c=r.channels.find(c=>c.number===1);c.number=5;const renamed=decode(encode(r));assert.equal(renamed.channels.find(c=>c.number===5).hhBank,1);
 const col=columns("channels",r,k=>k).find(c=>c.key==="hhBank");assert.equal(col.options().length,11);assert.equal(col.readOnly(c),false);assert.equal(channelForm(r,k=>k).find(f=>f.key==="hhBank").show(c),true);
});
test("reject duplicate, over-capacity, future version; preserve other keys on saved-file write",()=>{
 const m=empty();m.hhBanks.banks[0].entries=[{name:"93",id:93,type:"group"},{name:"93 again",id:93,type:"group"}];assert.throws(()=>encode(m),/Duplicate/);
 m.hhBanks.banks[0].entries=[{name:"USA",id:93,type:"group"}];const img=encode(m),actual=empty().base.bytes;putArea(actual,[{key:0x7777,value:Uint8Array.of(7)}]);
 const desired=decodeArea(img.bytes).entries;areaForWrite(img.bytes,actual,img.bytes.slice());mergeBanks(img.bytes,actual,desired);assert.equal(key(img.bytes,DIR+1).length,21);assert.deepEqual(key(img.bytes,0x7777),Uint8Array.of(7));
 putArea(actual,[{key:DIR,value:Uint8Array.of(2)}]);assert.equal(readBanks(actual,[]).blocked,true);
 m.hhBanks.banks=Array.from({length:10},(_,i)=>({slot:i+1,name:"Bank "+i,entries:Array.from({length:64},(_,j)=>({name:"TG"+j,id:j+1,type:"group"}))}));assert.throws(()=>encode(m),/full/);
});
test("R5 migration resolves names and call types without changing contacts",()=>{
 const m=empty(),old=new Uint8Array(804),v=new DataView(old.buffer);old[0]=1;old.set(new TextEncoder().encode("BrandMeister"),1);old.set(new TextEncoder().encode("Local"),17);old[33]=1;v.setUint32(292,0x1000000+93,true);
 m.contacts.push(newContact({id:93,name:"BM_USA",type:"group"}));m.channels.push(newChannel({name:"BM",mode:"dmr",number:1}));const base=encode(m);putArea(base.bytes,[{key:0xD0,value:old}]);const r=decode(base);assert.equal(r.hhBanks.banks[0].entries[0].name,"BM_USA");assert.equal(r.channels[0].hhBank,1);const out=encode(r);assert.equal(key(out.bytes,0xD0),null);assert.equal(key(out.bytes,DIR+1).length,21);
});
