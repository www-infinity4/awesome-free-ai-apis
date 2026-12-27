import {LIMIT,save} from '/record-store.js';
const encoder=new TextEncoder();
async function keyFor(password,salt){
 if(password.length<12)throw Error('Use a passphrase of at least 12 characters.');
 const base=await crypto.subtle.importKey('raw',encoder.encode(password),'PBKDF2',false,['deriveKey']);
 return crypto.subtle.deriveKey({name:'PBKDF2',salt,iterations:600000,hash:'SHA-256'},base,
  {name:'AES-GCM',length:256},false,['encrypt','decrypt']);
}
export async function encrypt(row,password){
 const salt=crypto.getRandomValues(new Uint8Array(16)),iv=crypto.getRandomValues(new Uint8Array(12));
 const header=JSON.stringify({type:row.blob.type,time:row.time,notes:row.notes});
 const plain=await new Blob([header,'\n',row.blob]).arrayBuffer();
 const bytes=await crypto.subtle.encrypt({name:'AES-GCM',iv},await keyFor(password,salt),plain);
 return new File(['QPR1',salt,iv,bytes],'record.qpr',{type:'application/octet-stream'});
}
export async function restore(file,password){
 if(!file||file.size>LIMIT+65536||await file.slice(0,4).text()!=='QPR1')throw Error('Select a Cloud Record .qpr backup.');
 const key=await keyFor(password,await file.slice(4,20).arrayBuffer());
 const iv=await file.slice(20,32).arrayBuffer();
 const plain=new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv},key,await file.slice(32).arrayBuffer()));
 const end=plain.indexOf(10);
 if(end<0||end>65535)throw Error('Invalid backup.');
 const {type,time,notes}=JSON.parse(new TextDecoder().decode(plain.subarray(0,end)));
 return save(new Blob([plain.subarray(end+1)],{type}),time,notes);
}
