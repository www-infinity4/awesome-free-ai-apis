// Local media only. Each origin has a single content-addressed store.
export const LIMIT=64*1024*1024;
export async function digest(blob){
 const hash=await crypto.subtle.digest('SHA-256',await blob.arrayBuffer());
 return Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('');
}
function transaction(write,operation){
 return new Promise((resolve,reject)=>{
  const req=indexedDB.open('qp-records',1);
  req.onupgradeneeded=()=>req.result.createObjectStore('records',{keyPath:'id'});
  req.onerror=()=>reject(req.error);
  req.onsuccess=()=>{
   const db=req.result;
   const tx=db.transaction('records',write?'readwrite':'readonly');
   const result=operation(tx.objectStore('records'));
   tx.oncomplete=()=>{db.close();resolve(result())};
   tx.onabort=()=>{db.close();reject(tx.error)};
  };
 });
}
export function records(){
 return transaction(false,s=>{const request=s.getAll();return ()=>request.result.sort((a,b)=>b.time-a.time)});
}
export function forget(id){
 return transaction(true,s=>{s.delete(id);return ()=>true});
}
export async function save(blob,time,notes=''){
 if(!blob.size||blob.size>LIMIT||!(/^(audio|video)\/[a-z0-9.+-]+(;.*)?$|^image\/jpeg$/i.test(blob.type))
  ||!Number.isFinite(new Date(time).getTime())||typeof time!=='number')throw Error('Choose a supported file and valid time.');
 const id=await digest(blob);
 return transaction(true,s=>{
  const request=s.getKey(id);
  request.onsuccess=()=>{if(!request.result)s.add({id,blob,time,notes:String(notes).slice(0,4000)})};
  return ()=>!request.result;
 });
}
