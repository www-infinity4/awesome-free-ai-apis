import {LIMIT,save,records,forget} from '/record-store.js';
import {encrypt,restore} from './backup.js';
const $=id=>document.getElementById(id);
const note=text=>{$('status').textContent=text};
const stamp=time=>new Date(time).toLocaleString();
const local=time=>new Date(time-new Date(time).getTimezoneOffset()*60000).toISOString().slice(0,19);
let selected=null,rows=[],url,backup,recorder,stream;
function clearBackup(){
 if(backup)URL.revokeObjectURL($('backup').href);
 backup=null;
 $('backup').hidden=$('share').hidden=true;
 $('backup').removeAttribute('href');
 $('backupStatus').textContent='';
}
function display(row,offset=0){
 selected=row;clearBackup();
 $('player').replaceChildren();
 if(url)URL.revokeObjectURL(url);
 if(!row)return;
 const type=row.blob.type.split('/')[0];
 const player=document.createElement(type==='image'?'img':type);
 const title=document.createElement('h2'),notes=document.createElement('p');
 title.textContent=stamp(row.time);notes.textContent=row.notes;
 if(type!=='image'){
  player.controls=true;player.preload='metadata';player.setAttribute('playsinline','');
  player.onloadedmetadata=()=>{
   if(offset>=player.duration)note('No matching moment in this clip. Showing the preceding recording.');
   else if(offset>0){player.currentTime=offset;note('Selected '+stamp(row.time+offset*1000))}
  };
 }else player.alt='Saved photo';
 player.onerror=()=>note('This browser cannot play the selected file.');
 url=URL.createObjectURL(row.blob);player.src=url;
 $('player').append(title,player,notes);
}
async function refresh(){
 rows=await records();
 $('records').replaceChildren();
 if(!rows.length)$('records').textContent='No local recordings or photos yet.';
 for(const row of rows){
  const line=document.createElement('div'),open=document.createElement('button'),del=document.createElement('button');
  line.className='row';open.textContent=stamp(row.time)+' · '+row.blob.type.split('/')[0];
  open.onclick=()=>{note('');display(row)};
  del.textContent='Delete';
  del.onclick=async()=>{
   if(!confirm('Delete this local copy? Existing backups remain.'))return;
   try{
    await forget(row.id);
    if(selected?.id===row.id)display(null);
    await refresh();
   }catch{note('Unable to delete this record.')}
  };
  line.append(open,del);$('records').append(line);
 }
}
async function add(blob,time){
 try{
  const added=await save(blob,time);
  await refresh();
  note(added?'Saved locally.':'Already saved. Original start time kept.');
 }catch{note('Save failed. Check file type, start time, size and available browser storage.')}
}
$('file').onchange=()=>{
 const file=$('file').files[0];
 if(file)$('start').value=local(file.lastModified);
};
$('import').onclick=async()=>{
 const file=$('file').files[0];
 if(!file)return note('Choose a clip first.');
 if(!/^(video|audio)\//.test(file.type))return note('Choose an audio or video file.');
 await add(file,new Date($('start').value).getTime());
};
function find(time){
 if(!Number.isFinite(time))return note('Choose a date and time.');
 $('when').value=local(time);
 const row=rows.find(x=>x.time<=time&&!x.blob.type.startsWith('image/'));
 if(!row)return note('No recording starts at or before this time.');
 note('Opening the nearest earlier clip…');display(row,(time-row.time)/1000);
}
$('find').onclick=()=>find(new Date($('when').value).getTime());
$('hour').onclick=()=>find(Date.now()-3600000);
$('day').onclick=()=>find(Date.now()-86400000);
function release(){
 stream?.getTracks().forEach(t=>t.stop());
 stream=null;$('live').srcObject=null;
 $('live').hidden=$('stop').hidden=true;
 $('screen').disabled=$('mic').disabled=false;
}
function stop(){if(recorder?.state==='recording')recorder.stop()}
async function record(screen){
 $('screen').disabled=$('mic').disabled=true;
 try{
  if(!window.MediaRecorder)throw Error();
  stream=screen?await navigator.mediaDevices.getDisplayMedia({video:true,audio:true}):
   await navigator.mediaDevices.getUserMedia({audio:true});
  const rec=recorder=new MediaRecorder(stream);
  const parts=[];let size=0,failed=false;
  const start=Date.now();
  rec.ondataavailable=e=>{
   if(!e.data.size)return;
   parts.push(e.data);size+=e.data.size;
   if(size>LIMIT-4*1024*1024)stop();
  };
  rec.onerror=()=>{failed=true;release();note('Capture failed. Check permissions and device support.')};
  rec.onstop=async()=>{
   release();
   if(failed)return;
   const blob=new Blob(parts,{type:rec.mimeType});
   if(blob.size>LIMIT){
    const a=document.createElement('a');
    a.href=URL.createObjectURL(blob);a.download='capture.'+(blob.type.includes('mp4')?'mp4':'webm');
    a.textContent='Download large clip';
    note('Clip exceeded local storage limit. ');$('status').append(a);return;
   }
   await add(blob,start);
  };
  stream.getTracks().forEach(track=>track.onended=()=>{if(recorder===rec)stop()});
  rec.start(1000);
  if(screen){$('live').srcObject=stream;$('live').hidden=false}
  $('stop').hidden=false;
  note('Recording. Stop before leaving this page. Capture stops near 64 MB.');
 }catch{release();note('Capture cancelled or unavailable. Import a recording instead.')}
}
$('screen').onclick=()=>record(true);
$('mic').onclick=()=>record(false);
$('stop').onclick=stop;
window.addEventListener('pagehide',()=>{stop();release()});
$('encrypt').onclick=async()=>{
 clearBackup();
 const row=selected;
 if(!row){$('backupStatus').textContent='Select a record first.';return}
 $('encrypt').disabled=true;
 try{
  const file=await encrypt(row,$('password').value);
  if(row!==selected)return;
  backup=file;
  $('backup').href=URL.createObjectURL(file);$('backup').hidden=false;
  $('share').hidden=!navigator.canShare?.({files:[file]});
  $('backupStatus').textContent='Encrypted file ready. Download or share to finish.';
 }catch{$('backupStatus').textContent='Encryption failed. Use at least 12 characters.'}
 finally{$('encrypt').disabled=false;$('password').value=''}
};
$('share').onclick=async()=>{
 try{await navigator.share({files:[backup]})}
 catch{$('backupStatus').textContent='Share cancelled or unavailable. Download the file instead.'}
};
$('decrypt').onclick=async()=>{
 $('decrypt').disabled=true;
 try{
  const added=await restore($('restore').files[0],$('password').value);
  await refresh();
  $('backupStatus').textContent=added?'Restored locally.':'Already stored. No duplicate created.';
 }catch{$('backupStatus').textContent='Restore failed. Check the file and passphrase.'}
 finally{$('decrypt').disabled=false;$('password').value=''}
};
refresh().catch(()=>note('Local storage unavailable in this browser.'));
