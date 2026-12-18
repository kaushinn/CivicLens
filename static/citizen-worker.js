const cacheName='civiclens-citizen-shell-v1';
const files=['/citizen','/static/app.js','/static/style.css','/static/leaflet/leaflet.css','/static/leaflet/leaflet.js'];
self.addEventListener('install',event=>event.waitUntil(caches.open(cacheName).then(cache=>cache.addAll(files)).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil(self.clients.claim()));
self.addEventListener('fetch',event=>{
  const url=new URL(event.request.url);
  if(event.request.method!=='GET'||url.origin!==self.location.origin||!files.includes(url.pathname))return;
  event.respondWith(fetch(event.request).then(res=>{
    if(res.ok){const copy=res.clone();event.waitUntil(caches.open(cacheName).then(cache=>cache.put(url.pathname,copy)))}
    return res;
  }).catch(()=>caches.match(url.pathname)));
});
