const key='infinity-photos-shell-v1-2347';
const files=['./','./index.html','./app.js','./manifest.webmanifest','./icon.svg'].map(path=>new URL(path,self.location.href).href);
self.addEventListener('install',e=>e.waitUntil(caches.open(key).then(c=>c.addAll(files))));
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{
 if(e.request.method!=='GET'||!files.includes(e.request.url))return;
 e.respondWith(caches.open(key).then(c=>c.match(e.request)).then(hit=>hit||fetch(e.request)));
});
