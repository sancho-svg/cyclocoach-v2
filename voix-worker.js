/* Voix d'homme : synthèse Piper exécutée dans le téléphone (voir diffusionstudio/vits-web, MIT). Versions figées. */
const ORT='https://cdnjs.cloudflare.com/ajax/libs/onnxruntime-web/1.18.0/';
const PHON='https://cdn.jsdelivr.net/npm/@diffusionstudio/piper-wasm@1.0.0/build/piper_phonemize';
const HF='https://huggingface.co/diffusionstudio/piper-voices/resolve/main/fr/fr_FR/';
const VOIX={tom:['tom/medium/fr_FR-tom-medium.onnx'],pierre:['upmc/medium/fr_FR-upmc-medium.onnx','pierre'],gilles:['gilles/low/fr_FR-gilles-low.onnx']};
let pret=null,qui='';
async function fichier(url,suivi){const c=await caches.open('voix-homme');let r=await c.match(url);if(r)return r.arrayBuffer();
 r=await fetch(url);if(!r.ok)throw new Error('téléchargement refusé ('+r.status+')');
 const total=+r.headers.get('Content-Length')||0,lu=r.body.getReader(),m=[];let n=0;for(;;){const{done,value}=await lu.read();if(done)break;m.push(value);n+=value.length;suivi?.(n,total)}
 const b=new Blob(m);try{await c.put(url,new Response(b))}catch(e){}return b.arrayBuffer()}
async function charger(nom){if(qui===nom)return pret;
 if(!self.ort){importScripts(ORT+'ort.min.js');ort.env.wasm.wasmPaths=ORT}
 const[chemin,locuteur]=VOIX[nom],conf=JSON.parse(new TextDecoder().decode(await fichier(HF+chemin+'.json')));
 let dernier=-1;const modele=await fichier(HF+chemin,(n,t)=>{const mo=Math.round(n/1e6);if(mo!==dernier){dernier=mo;postMessage({charge:t?Math.round(n/t*100):0,mo})}});
 const session=await ort.InferenceSession.create(modele);const{createPiperPhonemize}=await import('./piper.js');
 pret={conf,session,createPiperPhonemize,sid:locuteur?conf.speaker_id_map[locuteur]??1:0};qui=nom;return pret}
async function phonemes(v,texte){let sortie;const m=await v.createPiperPhonemize({print:d=>sortie=JSON.parse(d).phoneme_ids,printErr:()=>{},locateFile:u=>u.endsWith('.wasm')?PHON+'.wasm':u.endsWith('.data')?PHON+'.data':u});
 m.callMain(['-l',v.conf.espeak.voice,'--input',JSON.stringify([{text:texte}]),'--espeak_data','/espeak-ng-data']);
 if(!sortie)throw new Error('phonèmes introuvables');return sortie}
async function dire(v,texte,longueur){const ids=await phonemes(v,texte),i=v.conf.inference;
 const e={input:new ort.Tensor('int64',BigInt64Array.from(ids,x=>BigInt(x)),[1,ids.length]),input_lengths:new ort.Tensor('int64',BigInt64Array.from([BigInt(ids.length)]),[1]),
  scales:new ort.Tensor('float32',Float32Array.from([.75,i.length_scale*longueur,i.noise_w]),[3])};
 if(Object.keys(v.conf.speaker_id_map||{}).length)e.sid=new ort.Tensor('int64',BigInt64Array.from([BigInt(v.sid)]),[1]);
 return{pcm:new Float32Array((await v.session.run(e)).output.data),taux:v.conf.audio.sample_rate}}
let file=Promise.resolve();
onmessage=({data:d})=>{file=file.then(async()=>{try{const v=await charger(d.voix);const r=[];
 for(let k=0;k<d.repliques.length;k++){postMessage({prepare:k+1,sur:d.repliques.length});r.push(await dire(v,...d.repliques[k]))}
 postMessage({fini:r},r.map(x=>x.pcm.buffer))}catch(e){qui='';postMessage({erreur:String(e.message||e)})}})};
