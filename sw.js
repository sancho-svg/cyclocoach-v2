const C='cyclocoach-v1',F=['./','index.html','manifest.json','icon-192.png?v=3','icon-512.png?v=3','coureur.jpg','vendor/leaflet.js','vendor/leaflet.css','vendor/renfo/chien.mp4','vendor/renfo/cote.mp4','vendor/renfo/deadbug.mp4','vendor/renfo/fente.mp4','vendor/renfo/hanche.mp4','vendor/renfo/planche.mp4','vendor/renfo/pompes.mp4','vendor/renfo/pont.mp4','vendor/renfo/pont-tenu.mp4','vendor/renfo/squat.mp4','vendor/renfo/superman.mp4'];
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(C).then(c=>c.addAll(F.map(u=>new Request(u,{cache:'reload'})))))});
self.addEventListener('activate',e=>e.waitUntil(caches.open(C).then(async c=>{for(const q of await c.keys())if(/icon-\d+\.png(\?v=[12])?$/.test(q.url)||q.url.startsWith('https://api.github.com/')||/(commentateur|piper|voix-worker|pedalage)/.test(q.url))await c.delete(q)}).then(()=>self.clients.claim())));
/* toujours demander au serveur la dernière version ; sans réseau (ou réseau trop lent), la copie du téléphone */
/* fichiers reçus par « Partager » : mis de côté, puis l'application les importe */
async function recevoir(q){try{const f=await q.formData(),c=await caches.open('partage');let i=0;
 for(const x of f.getAll('fit'))await c.put(new Request('partage-'+Date.now()+'-'+i++),new Response(x,{headers:{'x-nom':encodeURIComponent(x.name||'sortie.fit')}}))}catch(x){}
 return Response.redirect('./?partage=1',303)}
self.addEventListener('fetch',e=>{const q=e.request;if(q.method==='POST'&&new URL(q.url).pathname.endsWith('/partage'))return e.respondWith(recevoir(q));if(q.method!=='GET'||q.url.startsWith('https://api.github.com/'))return;/* sauvegardes privées : jamais copiées ici */
 const ici=q.url.startsWith(self.location.origin);
 const net=fetch(ici?q.url:q,ici?{cache:'no-cache'}:undefined).then(r=>{if(r.ok){const k=r.clone();e.waitUntil(caches.open(C).then(c=>c.put(q,k)))}return r});
 const copie=()=>caches.match(q).then(r=>r||(q.mode==='navigate'?caches.match('index.html'):r));
 e.respondWith(!ici?net.catch(copie):new Promise((ok,ko)=>{
  const t=setTimeout(()=>copie().then(r=>r&&ok(r)),5000);
  net.then(r=>{clearTimeout(t);ok(r)},x=>{clearTimeout(t);copie().then(r=>r?ok(r):ko(x))})}))});
