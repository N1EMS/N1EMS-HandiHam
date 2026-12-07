import {u32, put32, grow} from './modebytes.js';
const max=2097151, off=0xffffffff;
const names=['Triple pulse','Two-tone warble','Rapid pulses','Low-high','Double long','Rising call','Descending call','Long tone','Short-short-long','Alternating urgent'];
const defaults=()=>{const p={cap:0,all:false,fast:false,repeat:false,volume:0,alert:0};for(let i=2;i<=10;i++){p['cap'+i]=-1;p['alert'+i]=i-1;}return p;};
const capOK=(v,optional)=>Number.isInteger(v)&&v>=(optional?-1:0)&&v<=max;
const alertOK=v=>Number.isInteger(v)&&((v>=0&&v<10)||(v>=128&&v<=207&&(v&~0xcf)===0&&(v&15)<10));
export const pocsagKind={id:11,feature:'POCSAG',systemType:null,contacts:false,ownFreqs:true,defaultTx:false,alwaysRxOnly:true,recordFields:[],flags:{},
newParams:defaults,
decode:b=>{const p=defaults();p.cap=u32(b,0);p.all=!!(b?.[4]&1);p.fast=!!(b?.[4]&2);if(b?.length===51){p.repeat=!!(b[4]&4);p.volume=(b[4]>>3)&3;p.alert=b[5];for(let i=2;i<=10;i++){const j=6+(i-2)*5,c=u32(b,j);p['cap'+i]=c===off?-1:c;p['alert'+i]=b[j+4];}}return p;},
encode:p=>{p={...defaults(),...p};if(!Number.isInteger(p.volume)||p.volume<0||p.volume>3)throw Error("Invalid paging volume");const b=grow(null,51);for(let i=1;i<=10;i++){const k=i===1?'':' '+i;const c=p[i===1?'cap':'cap'+i],a=p[i===1?'alert':'alert'+i];if(!capOK(c,i!==1)||!alertOK(a))throw Error('Invalid CAP or alert'+k);if(i===1){put32(b,0,c);b[4]=(p.all?1:0)|(p.fast?2:0)|(p.repeat?4:0)|(p.volume<<3);b[5]=a;}else{const j=6+(i-2)*5;put32(b,j,c===-1?off:c);b[j+4]=a;}}return b;},
fields:()=>{const f=[{key:'all',label:'editor.pocsag.all',type:'bool'},{key:'fast',label:'editor.pocsag.fast',type:'bool'},{key:'repeat',label:'Repeat alert until inbox read',type:'bool'},{key:'volume',label:'Paging alert volume',type:'select',options:()=>[[0,'High'],[1,'Low'],[2,'Medium'],[3,'Silent']]}];for(let i=1;i<=10;i++){const k=i===1?'':String(i);f.push({key:'cap'+k,label:'CAP '+i+(i===1?'':' (-1 disables)'),type:'int',min:i===1?0:-1,max,blank:i===1?0:-1},{key:'alert'+k,label:'Alert '+i,type:'select',options:()=>names.map((n,j)=>[j,`${j+1}: ${n}`])});}return f;},
validate(c,p,problem){p={...defaults(),...p};const seen=new Set();for(let i=1;i<=10;i++){const k=i===1?'':String(i),v=p['cap'+k];if(!capOK(v,i!==1))problem.err('cap'+k,'range',{min:i===1?0:-1,max});if(!alertOK(p['alert'+k]))problem.err('alert'+k,'range',{min:0,max:9});if(v>=0&&seen.has(v))problem.err('cap'+k,'range',{min:0,max});if(v>=0)seen.add(v);}}
};
