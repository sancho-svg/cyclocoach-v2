"""Contrôle de CycloCoach avec des données FICTIVES (dépôt public : ne rien y mettre de personnel).
Lancer depuis la racine du dépôt :  python3 tests/test_app.py   (Python + Playwright + Chromium)
"""
import base64, datetime, functools, http.server, json, math, os, struct, sys, tempfile, threading, time
from playwright.sync_api import sync_playwright

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Muet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serveur():
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Muet, directory=RACINE))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{s.server_port}/'

def fit_fictif(debut, n=4000):
    """Petit fichier FIT valide : lieu, altitude, cadence et cardio inventés."""
    t0, S = int(debut) - 631065600, 2**31 / 180
    champs = [(253,4,134),(0,4,133),(1,4,133),(5,4,134),(2,2,132),(4,1,2),(3,1,2)]
    ses = [(253,4,134),(2,4,134),(9,4,134),(8,4,134),(5,1,0),(22,2,132)]
    d = lambda loc, num, ch: bytes([64|loc,0,0]) + struct.pack('<HB', num, len(ch)) + b''.join(bytes(c) for c in ch)
    corps = d(0, 20, champs); dist = 0; alt = 100
    for i in range(n):
        g = 5 if (i // 400) % 2 else -5
        v = 4 if g > 0 else 8; dist += v; alt += v * g / 100
        corps += b'\0' + struct.pack('<IiiIHBB', t0+i, int((45+dist/111000)*S), int(1*S), int(dist*100), int((alt+500)*5), 80, 150 if g > 0 else 125)
    corps += d(1, 18, ses) + b'\1' + struct.pack('<IIIIBH', t0+n, t0, int(dist*100), n*1000, 2, 400)
    return bytes([14,16,0,0]) + struct.pack('<I', len(corps)) + b'.FIT\0\0' + corps + b'\0\0'

def gpx_fictif():
    pts = []
    for i in range(1201):                       # 24 km, deux côtes, coordonnées inventées
        km = i * 0.02
        alt = 50 + (60 * math.sin((km - 6) / 2 * math.pi / 2) if 6 <= km <= 8 else 60 if 8 < km < 10 else 0)
        pts.append(f'<trkpt lat="{45 + i*0.00018:.6f}" lon="1.000000"><ele>{alt:.1f}</ele></trkpt>')
    f = tempfile.NamedTemporaryFile('w', suffix='.gpx', delete=False)
    f.write('<?xml version="1.0"?><gpx version="1.1"><trk><trkseg>' + ''.join(pts) + '</trkseg></trk></gpx>')
    f.close(); return f.name

FAUX_GITHUB = """()=>{const vrai=window.fetch;window.DIST={f:null,puts:0,fits:{}};window.fetch=async(u,o={})=>{u=String(u);
 if(u.includes('open-meteo.com')&&u.includes('timeformat=unixtime')){const q=new URL(u).searchParams,a=Date.parse(q.get('start_date'))/1000,b=Date.parse(q.get('end_date'))/1000+86400,t=[];for(let x=a;x<b;x+=3600)t.push(x);
  return{ok:true,status:200,json:async()=>({hourly:{time:t,temperature_2m:t.map(()=>4),wind_speed_10m:t.map(()=>5),wind_direction_10m:t.map((_,i)=>i%2?350:10),surface_pressure:t.map(()=>1013)}})}}
 if(u.includes('overpass-api.de')){window.OVER=(window.OVER||0)+1;const c=[45,1],E=[{type:'node',lat:45.001,lon:1.001,tags:{place:'village',name:'Village-Fictif'}}];
  for(let i=0;i<300;i++)E.push({type:'way',tags:{highway:i%5?'tertiary':'primary',name:'Rue '+i},geometry:[0,1,2].map(k=>({lat:45+i*.001-.15+k*.0004,lon:1+k*.001}))});
  return{ok:true,status:200,json:async()=>({elements:E})}}
 if(!u.includes('api.github.com'))return vrai(u,o);
 const rep=(s,x)=>({ok:s<300,status:s,json:async()=>x,text:async()=>JSON.stringify(x),arrayBuffer:async()=>x});
 if(o.headers.Authorization!=='Bearer bonne')return rep(401,{});
 const m=/contents\\/(fit.*)$/.exec(u);
 if(m){const p=m[1],F=DIST.fits;if(o.method==='PUT'){if(F[p])return rep(422,{});F[p]=JSON.parse(o.body).content;return rep(201,{})}
  if(F[p])return rep(200,Uint8Array.from(atob(F[p]),c=>c.charCodeAt(0)).buffer);
  const l=[...new Set(Object.keys(F).filter(k=>k.startsWith(p+'/')).map(k=>k.slice(p.length+1).split('/')[0]))];
  return l.length?rep(200,l.map(n=>({name:n,type:/fit$/.test(n)?'file':'dir'}))):rep(404,{})}
 if(o.method==='PUT'){DIST.f=decodeURIComponent(escape(atob(JSON.parse(o.body).content)));DIST.puts++;return rep(200,{content:{sha:'s'+DIST.puts}})}
 if(!DIST.f)return rep(404,{});return rep(200,{sha:'s'+DIST.puts})}}"""

resultats = []
def controle(nom, ok, detail=''):
    resultats.append(ok); print(('OK    ' if ok else 'ÉCHEC ') + nom, detail if not ok else '')

base = serveur()
with sync_playwright() as p:
    nav = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
    ctx = nav.new_context(viewport={'width': 390, 'height': 844}, timezone_id='Europe/Paris', accept_downloads=True, service_workers='block')
    g = ctx.new_page(); erreurs, dehors = [], []
    g.on('pageerror', lambda e: erreurs.append(str(e)) if 'ServiceWorker' not in str(e) else None)
    def filtre(r):
        if r.request.url.startswith(base): return r.continue_()
        if r.request.resource_type in ('script', 'stylesheet'): dehors.append(r.request.url)
        r.abort()
    g.route('**/*', filtre)
    g.goto(base + 'index.html'); g.wait_for_timeout(2000)
    controle('ouverture sans erreur', not erreurs, erreurs)
    g.evaluate("view('r')")
    controle('numéro de version affiché', 'Version ' in g.inner_text('body'))
    g.evaluate("async()=>{await chargerLeaflet()}")
    controle('carte chargée depuis le dépôt', g.evaluate("!!(window.L&&L.map&&L.tileLayer)"))
    controle('aucun outil chargé depuis un autre site', not dehors, dehors)
    g.evaluate("(()=>{const s=document.createElement('script');s.src='https://exemple.invalid/x.js';document.head.append(s)})()"); g.wait_for_timeout(500)
    controle('code extérieur bloqué', not dehors, dehors)

    g.evaluate("""()=>{rides=Array.from({length:12},(_,i)=>({start:Math.floor(Date.now()/1000)-(i*4+2)*86400,name:'Sortie fictive '+i,indoor:false,
        dist:30000,time:5400,gain:300,cad:82,ct:90,hr:132,ht:90,z:[20,40,20,8,2],c:[5,5,10,20,25,15,7,3]}))}""")
    g.evaluate("""()=>{const j={};for(let i=0;i<14;i++){const d=new Date(Date.now()+i*864e5);j[d.toLocaleDateString('sv-SE')]=3}plan.dispo=j;coach();render()}""")
    k = g.evaluate("sessions()?.[0]?.key||null")
    controle('le coach propose une séance', bool(k))
    g.evaluate("view('s')")
    g.evaluate("(k)=>{const d=document.querySelector(`details[data-k=\"${k}\"]`);if(d)d.open=true}", k)
    g.locator(f'details[data-k="{k}"] input[data-gpx]').set_input_files(gpx_fictif()); g.wait_for_timeout(2500)
    controle('parcours GPX enregistré', g.evaluate("(k)=>!!ROUTES[k]?.pts?.length", k))

    g.evaluate("""()=>{Object.defineProperty(navigator,'geolocation',{configurable:true,value:{watchPosition:ok=>{window.GEOTEST=ok;return 1},clearWatch(){},getCurrentPosition(){}}})}""")
    g.evaluate("openRide()"); g.wait_for_timeout(1500)
    controle('écran de sortie ouvert', g.is_visible('#go'))
    t = g.inner_text('#depart'); controle('contrôle de départ : tous les points affichés', all(x in t for x in ('Batterie', 'Carte hors connexion', 'Capteur de cadence', 'Capteur cardio', 'Position GPS', 'Voix d’Antoine')), t)
    g.evaluate("sensors.vuCad=sensors.vuHr=Date.now();sensors.hr=72;dessinerDepart()"); controle('contrôle de départ : capteurs reconnus', g.inner_text('#depart').count('Connecté') == 2 and '72 bpm' in g.inner_text('#depart'))
    c_ = g.evaluate("()=>{const p=plan.pile;plan.pile=[];const f=(n,h,e)=>{const c=conseilPile(n,h,e);return[c.pile,c.avion,c.reseau]},o=[f(90,2.5,true),f(90,4,true),f(90,4,false),f(65,2.5,true),f(25,1,true),f(90,null,true)];plan.pile=p;return o}")
    controle('batterie : ta règle des 3 heures appliquée', c_ == [['ok',False,'ok'],['ok',True,'mo'],['ok',True,'ok'],['ok',True,'mo'],['ko',False,'ok'],['ok',False,'ok']], c_)
    if os.environ.get('CAPTURE'): g.screenshot(path=os.environ['CAPTURE'].replace('.png', '-depart.png'))
    g.click('#depart [data-dp=go]'); g.wait_for_timeout(300)
    for i in range(0, 40):
        g.evaluate("""(i)=>window.GEOTEST&&GEOTEST({coords:{latitude:45+i*0.00018,longitude:1,altitude:50,accuracy:5,speed:6,heading:0},timestamp:Date.now()})""", i)
        g.wait_for_timeout(100)
    g.click('#end'); g.wait_for_timeout(300)
    with g.expect_download() as dl: g.click('#end')
    controle('trace GPX enregistrée en fin de sortie', dl.value.suggested_filename.endswith('.gpx'))

    g.evaluate("store();savePlan()"); n = len(erreurs); g.reload(); g.wait_for_timeout(2500)
    controle('réouverture avec historique sans erreur', len(erreurs) == n, erreurs[n:])
    controle('onglet Séance rempli', g.evaluate("document.getElementById('coach').textContent.length") > 300)
    controle('séance de renforcement disponible', g.evaluate("!!document.querySelector('[data-rf]')"))

    g.evaluate(FAUX_GITHUB); g.evaluate("view('r')"); g.wait_for_timeout(500)
    g.fill('#gh-cle', 'bonne'); g.click('#gh-ok'); g.wait_for_timeout(1000)
    controle('sauvegarde automatique (faux GitHub)', g.evaluate("DIST.puts") >= 1 and 'bonne' not in (g.evaluate("DIST.f") or 'bonne'))

    # --- import d'un FIT, zones au seuil
    t0 = int(time.time()) - 3 * 3600; fit = fit_fictif(t0)
    g.locator('#fit').set_input_files({'name': 'Sortie_fictive.fit', 'mimeType': 'application/octet-stream', 'buffer': fit}); g.wait_for_timeout(3500)
    controle('FIT importé', g.evaluate("(t)=>rides.some(r=>r.start===t&&Math.round(r.dist)>20000&&r.cl.length>0)", t0))
    z = g.evaluate("(t)=>tempsZones(rides.find(r=>r.start===t))", t0)
    controle('zones cardiaques calées sur le seuil', z and z[0] > 1500 and z[2] > 1500 and z[3] == 0, z)
    o = g.evaluate("""()=>{const V=Date,t=+new V('2027-01-04T07:00:00'),R0=rides.slice(),P=plan,H=new Set();window.Date=class extends V{constructor(...a){a.length?super(...a):super(t)}static now(){return t}};
      const f=(j,h)=>rides.push({start:+new V(j+'T09:00:00')/1000,dist:h*24000,time:h*3600,gain:h*200,hr:130*h*3600,ht:h*3600,cad:88*h*3600,ct:h*3600,indoor:false,z:[0,0,0,0,0],c:R0.find(r=>r.c)?.c||[]});
      const lire=()=>{const l=sessions().filter(s=>s.key<'2027-01-11');return{h:l.filter(s=>s.km).map(s=>(s.km[0]+s.km[1])/2/24),n:l.filter(s=>s.km).length,noms:l.filter(s=>s.km).map(s=>s.name),repos:l.filter(s=>/son compte/.test(s.rest||'')).length}};
      try{rides.length=0;['2026-12-15','2026-12-17','2026-12-22','2026-12-24','2026-12-29','2026-12-31'].forEach(j=>f(j,2.5));plan={...P,event:null,dispo:{'2027-01-04':5,'2027-01-06':5,'2027-01-08':5,'2027-01-09':5,'2027-01-10':5}};const a=lire();f('2027-01-04',3.3);return{a,b:lire()}}finally{window.Date=V;rides.length=0;rides.push(...R0);plan=P}}""")
    l_ = g.evaluate("""()=>{const R0=rides.slice(),t=(a,b)=>({indoor:false,dist:30000,start:1,tr:[a,b,a,b]});rides.length=0;for(let i=0;i<5;i++)rides.push(t(491400,2200+i));const h=departHabituel(),x=[loinDe(t(491450,2300),h),loinDe(t(435000,50000),h),loinDe({},h)];rides.length=0;rides.push(...R0);return x}""")
    controle('parcours proposés : seulement près du départ habituel', l_ == [False, True, False], l_)
    tot = sum(o['a']['h'])
    controle('semaine allégée : vraiment plus légère, même avec beaucoup d’heures disponibles', 2.5 < tot < 4.4 and 1 <= o['a']['n'] <= 3 and all('allégée' in n for n in o['a']['noms']), o)
    controle('semaine allégée : une longue sortie déjà faite met le reste au repos', o['b']['n'] == 0 and o['b']['repos'] >= 1, o)
    controle('changer le seuil change les zones et les plafonds', g.evaluate("""(t)=>{const a=HRMAX.endu;plan.coros={seuil:148};caler();const z=tempsZones(rides.find(r=>r.start===t)),b=(sessions(),HRMAX.endu);delete plan.coros;caler();sessions();return z[3]>1500&&b<a&&HRMAX.endu===a}""", t0))

    # --- copie des FIT dans le dépôt privé (faux), puis téléphone vidé et récupération
    g.evaluate("(t)=>{Object.defineProperty(navigator,'connection',{configurable:true,value:{type:'cellular'}});gardes.clear();gardes.add('fit:'+t)}", t0)
    # en 4G, avec plus de 5 fichiers en attente (copies fictives du même fichier)
    g.evaluate("async(t)=>{const x=await dbDo('readonly',s=>s.get('fit:'+t));for(let i=1;i<=6;i++){await dbDo('readwrite',s=>s.put(x,'fit:'+(t-i)));gardes.add('fit:'+(t-i))}}", t0)
    g.evaluate("async()=>{while(fitsEnCours)await new Promise(r=>setTimeout(r,200));fitsPause=0;await envoyerFits()}"); g.wait_for_timeout(300)
    distant = g.evaluate("Object.entries(DIST.fits)")
    controle('FIT copiés à l’identique dans le dépôt privé, en 4G', len(distant) == 7 and all(base64.b64decode(x[1]) == fit for x in distant) and any(x[0].endswith(f'/{t0}.fit') for x in distant), [x[0] for x in distant])
    g.evaluate("async(k)=>{await dbDo('readwrite',s=>s.delete(k));gardes.delete(k);await recupererFits()}", f'fit:{t0}')
    controle('FIT récupéré depuis le dépôt privé', g.evaluate("async(k)=>{const x=await dbDo('readonly',s=>s.get(k));return gardes.has(k)&&x.b.byteLength}", f'fit:{t0}') == len(fit))

    # --- cadence : pas de conclusion entre un passage tranquille et un passage forcé
    PASS = """(l)=>{const v=rides,n=Date.now()/1000;rides=l.map(([c,h,V],i)=>({start:n-(9-i)*86400*5,name:'x.fit',dist:30000,time:5400,gain:300,indoor:false,cad:c*90,ct:90,hr:h*90,ht:90,z:[1,1,1,1,1],
      c:CL.map(()=>({t:0,d:0,up:0,cad:0,ct:0,hr:0,ht:0})),cl:[{a:[45,1],b:[45.01,1.01],l:1500,g:90,t:Math.round(90/V*3600),h,c}]}));const p=etudeCad().prop.map(p=>p.vise);rides=v;return p}"""
    controle('cadence : effort plus fort non confondu avec meilleure cadence', g.evaluate(PASS, [[70,150,810],[70,151,819],[70,149,801],[85,132,648],[85,133,657],[85,131,639]]) == [])
    controle('cadence : vrai gain à cardio proche détecté', g.evaluate(PASS, [[70,140,780],[70,141,785],[70,139,775],[85,140,700],[85,141,705],[85,139,695]]) == [70])
    controle('annonces « accélère » et « ralentis »', g.evaluate("""()=>{const p=parle,d=[];parle=t=>d.push(t);R={track:[],hors:0};const n=Date.now();
      for(const c of[60,110])for(let i=0;i<=6;i++)annonceCadence(c,84,89,2,n+(c===110?60000:0)+i*1000);R=null;parle=p;return d.some(x=>/Accélère/.test(x))&&d.some(x=>/Ralentis/.test(x))}"""))

    # --- renforcement guidé : la séance va au bout toute seule
    controle('renforcement guidé jusqu’à la fin', g.evaluate("""async()=>{rfLancer('A');clearInterval(RF.h);const n=RF.l.length;for(let i=0;i<9000&&!RF.fini;i++){RF.der-=1000;rfBattre()}
      const ok=RF.fini&&RF.i===n&&plan.renfoS==='A';rfFermer();return ok}"""))

    # --- carte du secteur, puis sortie libre sans réseau
    g.evaluate("async()=>{await preparerZone()}")
    controle('carte du secteur enregistrée', g.evaluate("async()=>(await dbDo('readonly',s=>s.get('zone')))?.ways.length") == 300)
    g.evaluate("Object.defineProperty(navigator,'onLine',{configurable:true,get:()=>false})")
    g.evaluate("async()=>{await openRide(true)}"); g.wait_for_timeout(800)
    controle('sortie libre sans réseau : carte dessinée', g.evaluate("""()=>{const c=document.querySelector('.leaflet-fond-pane canvas');if(!c)return false;const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;for(let i=3;i<d.length;i+=4)if(d[i])return true;return false}"""))
    controle('sortie libre sans réseau : villages affichés', 'Village-Fictif' in g.inner_text('#ride'))
    if os.environ.get('CAPTURE'): g.screenshot(path=os.environ['CAPTURE'])
    g.evaluate("stopRide()")
    if os.environ.get('CAPTURE'):
        g.evaluate("view('s');document.getElementById('libre').scrollIntoView({block:'center'})"); g.screenshot(path=os.environ['CAPTURE'])

    # --- fiche coureur : progression réelle visible, baisse visible, aucune double prise en compte
    FAB = """(gain)=>{const v=[rides,plan.prov,plan.renfo];plan.prov=[];const n=Date.now()/1000;rides=Array.from({length:40},(_,i)=>{const k=1+gain*i/39,h=145,W=.03*(h-60)*k,V=W/(9.81*.066)*3600*.06,vp=7*k**.4;
      const c=CL.map(()=>({t:0,d:0,up:0,cad:0,ct:0,hr:0,ht:0}));c[1]={t:1200,d:1200*vp,up:0,cad:1200*88,ct:1200,hr:1200*130,ht:1200};
      return{start:Math.round(n-(39-i)*3*86400-3600),an:AN,name:'x.fit',dist:40000,time:6000,gain:500,indoor:false,cad:90,ct:1,hr:135,ht:1,z:[1,1,1,1,1],hh:{},c,cl:[{a:[45,1],b:[45,1],l:2000,g:120,t:Math.round(120/V*3600),h,c:80,r:Math.round((160-20*i/39-95)*.487),h1:160-20*i/39}]}});fiCache=null;
      const F=fiche(),e=F.E.at(-1),avant=JSON.stringify(e.v);rides=[...rides];fiCache=null;const meme=JSON.stringify(fiche().E.at(-1).v)===avant;[rides,plan.prov,plan.renfo]=v;fiCache=null;return{r:e.v[5],m:e.v[0],p:e.v[2],g:e.g,d:e.d[0],cat:e.cat,meme}}"""
    a, b, c = g.evaluate(FAB, 0.4), g.evaluate(FAB, 0), g.evaluate(FAB, -0.3)
    controle('fiche : progrès, stagnation et baisse reconnus', a['m'] > 57 and a['d'] > .1 and abs(b['m'] - 50) < 1 and abs(b['d']) < .05 and c['m'] < 45 and c['d'] < -.1, [a, b, c])
    controle('fiche : récupération jugée à cardio de départ comparable', abs(b['r'] - 50) < 2.5, b)
    # deux mois assidus, une coupure, puis trois séances en une semaine : pas de chute le jour où l'on roule
    REG = """()=>{const v=[rides,plan.prov,plan.renfo];plan.prov=[];plan.renfo={};const n=Math.floor(Date.now()/1000)-3600,J=[];for(let i=90;i>30;i-=2)J.push(i);J.push(5,3,0);
      rides=J.map(i=>({start:n-i*86400,an:AN,name:'x.fit',dist:30000,time:4000,gain:100,indoor:false,cad:1,ct:1,hr:1,ht:1,z:[1,1,1,1,1],c:CL.map(()=>({t:0,d:0,up:0,cad:0,ct:0,hr:0,ht:0}))}));fiCache=null;const D=fiche().E.map(e=>e.d[7]);[rides,plan.prov,plan.renfo]=v;fiCache=null;return[D.at(-1),Math.min(...D),Math.max(...D)]}"""
    z = g.evaluate(REG); controle('fiche : régularité sans chute brutale', z[0] >= 0 and z[1] >= -1 and .1 < z[2] <= 1, z)
    TRAV = """()=>{const f=(plat,vp,mont,pente,vm)=>{const c=CL.map(()=>({t:0,d:0,up:0}));c[1]={t:plat/vp,d:plat,up:0};if(mont)c[4]={t:mont/pente/vm,d:mont/pente,up:mont};return fiKm(fiTravail({c,gain:mont}))};
      return{base:f(50000,25/3.6,0),vite:f(50000,30/3.6,0),lent:f(50000,20/3.6,0),cote:f(50000,25/3.6,500,.05,12/3.6)}}"""
    t = g.evaluate(TRAV); print('      km de plat équivalents', {k: round(v, 1) for k, v in t.items()})
    controle('endurance : distance, dénivelé et durée comptent ensemble', abs(t['base'] - 50) < .1 and t['lent'] < 50 < t['vite'] and 75 < t['cote'] < 90, t)
    VENT = """()=>{const cap=k=>Array.from({length:16},(_,i)=>i===k?[1000,7000]:[0,0]),c=[0,{t:1000,d:7000}],f=(k,w)=>fiPlat({c,cap:cap(k)},w),d=fiPlat({c},null);
      return{sans:d,calme:f(0,[20,0,0,1013]),face:f(0,[20,5,0,1013]),dos:f(8,[20,5,0,1013]),cote:f(4,[20,5,0,1013]),froid:f(0,[0,0,0,1013])}}"""
    t = g.evaluate(VENT)
    controle('plat : vent de face, de dos et froid dans le bon sens', abs(t['sans'] - t['calme']) < .01 and t['face'] > t['calme'] * 1.2 and t['dos'] < t['calme'] * .85 and abs(t['cote'] - t['calme']) < .01 and t['froid'] > t['calme'], t)
    g.evaluate("Object.defineProperty(navigator,'onLine',{configurable:true,get:()=>true})")
    g.evaluate("async()=>{while(meteoEnCours)await new Promise(r=>setTimeout(r,100));plan.meteo={};await meteoSorties()}")
    m = g.evaluate("[rides.filter(r=>r.cap).map(r=>[plan.meteo[r.start],r.cap[0][0]]),fiche().E.at(-1).w[2]]")
    controle('météo retrouvée pour la sortie, direction moyennée correctement', m[0] and m[0][0][0][0] == 4 and 4.8 < m[0][0][0][1] < 5 and (m[0][0][0][2] < 12 or m[0][0][0][2] > 348), m)
    controle('fiche : recalcul identique', a['meme'])
    g.evaluate("delete plan.ficheVue;ouvrirFiche()"); g.wait_for_timeout(300)
    controle('fiche affichée avec ses 8 notes', g.locator('#fiche .fi-r:not(.pw)').count() == 8 and 'NaN' not in g.inner_text('#fiche') and 'undefined' not in g.inner_text('#fiche'), g.inner_text('#fiche')[:300])
    g.fill('#fi-pre', 'Essai <b>'); d = datetime.date.today(); g.fill('#fi-an', f'{d.year-50}-12-31'); g.click('#fi-ok')
    controle('identité enregistrée sans risque', 'Essai <b>' in g.inner_text('#fiche h1') and (f'{50 if (d.month, d.day) == (12, 31) else 49} ans') in g.inner_text('#fiche'), g.inner_text('#fiche')[:120])

    # --- un seul verdict, et chaque mot technique expliqué
    controle('un seul verdict par sortie', g.locator('#fi-verdict').count() == 1 and g.locator('.fi-t').count() == 0)
    controle('objectif atteint par recalcul non validé', g.evaluate("()=>{plan.objFiche={k:4,de:10,vers:12,fin:'2099-01-01',ok:'2020-01-01',calc:1};fiObjectif();return plan.objFiche?.calc!==1||!fiObjectif()}"))
    g.evaluate("view('r')"); g.wait_for_timeout(300)
    controle('séances toutes expliquées dans le lexique', g.evaluate("Object.values(MODELES).every(m=>LEX_RE.test(m.nom)||m.nom==='Côtes')"))
    avant = g.evaluate("document.getElementById('coach').textContent"); g.evaluate("gloser(document.getElementById('coach'));gloser(document.getElementById('coach'))")
    controle('lexique : le texte reste identique', g.evaluate("document.getElementById('coach').textContent") == avant)
    g.evaluate("()=>{const d=document.createElement('div');d.className='card2';d.id='essai';d.innerHTML='<p>Séance de pyramide, puis trente-trente près du seuil. Encore la pyramide. Il fit un fichier FIT.</p>';document.body.append(d);gloser(d)}")
    controle('mots techniques repérés une fois par carte', g.evaluate("[...document.querySelectorAll('#essai .gl')].map(x=>x.textContent)") == ['pyramide', 'trente-trente', 'seuil', 'FIT'])
    g.evaluate("document.querySelector('#essai .gl').click()")
    controle('explication affichée', '1 minute, 2 minutes, 3 minutes' in g.inner_text('#gl-f')); g.click('#gl-f [data-gx]')
    controle('explication refermée', g.locator('#gl-f').count() == 0); g.evaluate("document.getElementById('essai').remove()")

    # --- une grille de cadence par objectif
    gr = g.evaluate("()=>{const d=plan.delta,c=plan.cadCote;plan.delta=[0,0,0,0,0,0,0];plan.cadCote={v:{3:80},non:{},revu:1};const m=t=>grille(t).map(centre),o={endu:m('endu'),fluide:m('fluide'),climb:m('climb'),force:m('force')};plan.delta=d;plan.cadCote=c;return o}")
    print('      grilles :', gr)
    controle('grilles : quatre objectifs distincts', len({str(v) for v in gr.values()}) == 4 and all(gr['force'][i] + 5 <= gr['endu'][i] <= gr['fluide'][i] for i in range(7)), gr)
    controle('grilles : la cadence ne remonte jamais avec la pente', all(v[i] >= v[i+1] for v in gr.values() for i in range(6)), gr)
    controle('objectif reconnu selon la séance', g.evaluate("""[{type:'climb',name:'x',blocs:{kind:'force'}},{type:'endu',name:'x',blocs:{kind:'cadence'}},{type:'endu',name:'Endurance : cadence sur le plat'},{type:'climb',name:'Montées (VAM) : vélocité en côte'},{type:'climb',name:'Montées',blocs:{kind:'cotes'}},{type:'long',name:'Sortie longue : régulière'}].map(objectifDe)""") == ['force', 'fluide', 'fluide', 'fluide', 'climb', 'endu'])
    f = g.evaluate("""async()=>{await openRide(true);const pts=[];for(let d=0;d<=3000;d+=10)pts.push([(45+d/111195)*RAD,1*RAD,100+d*.06,d]);const dit=[],ds=synth;synth=t=>dit.push(t);const T=Date.now();R.route={...R.route,pts};R.last=100;R.t0=T-20*6e4;R.drink=1e9;R.eat=1e9;R.off=false;
      for(let i=0;i<10;i++)R.track.push([pts[100][0],pts[100][1],160,950+i*5,T-(10-i)*1000]);R.bloc={kind:'force',phase:'effort',n:4,i:1,on:120,off:180,m:{hr:[],cad:[],dist:900,alt:155},deb:T-60000,fin:T+6e4,reps:[]};R.effSens=-1;R.effHors=T-7000;sensors.cad=52;sensors.cadAt=T;const av=String(MODELES.force.cad);tick();
      const o=[document.getElementById('r-target').textContent,dit.filter(t=>/Cadence/.test(t)),String(MODELES.force.cad)===av,grille('force')[3]];synth=ds;stopRide();return o}""")
    controle('force : cible basse selon la pente, et alerte si trop lent', f[0] == f[3] and len(f[1]) == 1 and 'trop basse' in f[1][0] and f[2], f)
    controle('force : fiche et apprentissage non faussés', g.evaluate("()=>{const r=rides.find(r=>r.c?.[1]?.ct)||rides.at(-1),v=plan.blocs;plan.blocs={[jour(r)]:{kind:'force',n:1,reps:[]}};const m=fiMesures(r,[r])[6];plan.blocs=v;return m}") is None)

    # --- préparation des montées : 1 km plat, 800 m à 6 %, 1 km plat ; position avancée à vitesse constante
    MONTEE = """async(o)=>{await openRide(true);const pts=[];for(let d=0;d<=2800;d+=10)pts.push([(45+d/111195)*RAD,1*RAD,d<1000?100:d<1800?100+(d-1000)*.06:148,d]);
      const dit=[],ds=synth,dp=parle,vraiNow=Date.now;let T=vraiNow();Date.now=()=>T;synth=t=>dit.push([Math.round(pos),t]);parle=t=>dit.push([Math.round(pos),t]);let pos=o.de,cible='';
      if(!o.libre){R.route={...R.route,pts};R.last=0}R.route.cad=['88-93','84-89','82-87','80-85','76-81','72-77','68-73'];R.t0=T-20*6e4;R.drink=1e9;R.eat=1e9;R.off=false;
      if(o.bloc)R.bloc={kind:o.bloc,phase:'effort',n:1,i:1,on:600,off:60,m:{hr:[],cad:[],dist:0,alt:0},deb:T,fin:T+6e5,reps:[]};
      if(o.libre)R.connues=[{a:[(45+1000/111195)*RAD,1*RAD],b:[(45+1800/111195)*RAD,1*RAD],n:2,l:800,up:48,g:6,g0:6,cle:'c0'}];
      for(;pos<o.a;pos+=o.v){T+=1000;const la=(45+pos/111195)*RAD,p=[la,1*RAD,0,pos,T];R.track.push(p);if(!o.libre)R.last=Math.round(pos/10);sensors.cad=o.cad;sensors.cadAt=T;
        try{preparerCote(o.cad);annonceCadence(o.cad,88,93,0,T)}catch(e){dit.push(['ERREUR',String(e)])}if(R.prep){cible=R.prep.vise;if(!o.libre&&!o.bloc&&!o.vu){o.vu=1;R.hors=0;sensors.hrAt=0;tick();o.ecran=document.getElementById('r-target').textContent+' | '+document.getElementById('r-order').textContent}}}
      const fin=R.prep;Date.now=vraiNow;synth=ds;parle=dp;stopRide();return{dit,cible,fin,ecran:o.ecran}}"""
    m = g.evaluate(MONTEE, {'de': 300, 'a': 1200, 'v': 7, 'cad': 80}); t = m['dit']
    pre = [x for x in t if x[1].startswith('Montée dans')]; mou = [x for x in t if 'Mouline' in x[1]]
    controle('montée annoncée puis « mouline » à temps', len(pre) == 1 and len(mou) == 1 and 640 < pre[0][0] < 760 and 850 < mou[0][0] < 930 and '94 tours' in mou[0][1], t)
    controle('aucun conseil de plateau ou de braquet', not any('plateau' in x[1] or 'allège' in x[1] for x in t), t)
    controle('écran de sortie : cible d’attaque affichée', m['ecran'] == '92-97 | Mouline : montée !', m['ecran'])
    controle('aucune consigne contraire pendant la préparation', m['fin'] is None and not any('Cible' in x[1] and mou[0][0] <= x[0] < 1000 for x in t), t)
    m = g.evaluate(MONTEE, {'de': 300, 'a': 1200, 'v': 7, 'cad': 93}); controle('cadence déjà bonne : le coach le dit', any('Ta cadence est bonne' in x[1] for x in m['dit']), m['dit'])
    m = g.evaluate(MONTEE, {'de': 300, 'a': 1200, 'v': 7, 'cad': 70, 'bloc': 'tempo'}); controle('pas de préparation au milieu d’un effort', not any('ontée' in x[1] for x in m['dit']), m['dit'])
    m = g.evaluate(MONTEE, {'de': 300, 'a': 1200, 'v': 7, 'cad': 80, 'libre': 1}); controle('sortie libre : côte connue annoncée', any(x[1].startswith('Montée dans') for x in m['dit']) and any('Mouline' in x[1] for x in m['dit']), m['dit'])
    print('      exemple :', t)
    VOIX = """async()=>{const wav=n=>{const b=new Uint8Array(44+n);b.set([82,73,70,70]);b.set([87,65,86,69],8);b.set([100,97,116,97],36);new DataView(b.buffer).setUint32(40,n,true);return b},
      cc=l=>{let o=0;const clips=l.map(([id,n])=>{const c={id,offset:o,bytes:44+n};o+=44+n;return c}),t=new TextEncoder().encode(JSON.stringify({clips})),h=new DataView(new ArrayBuffer(4));h.setUint32(0,t.length,true);return new Blob(['CCVOICE1',h.buffer,t,...l.map(x=>wav(x[1]))])};
      const db=await vdb();await new Promise(ok=>{const t=db.transaction('f','readwrite');t.objectStore('f').put(cc(Array.from({length:120},(_,i)=>['a'+i,10+2*i])),'voix');t.oncomplete=ok});
      const r=await fusionnerVoix(cc([['a5',500],['mouline-90',300]]));await openVoice(r.f);const c=VH['mouline-90'],d=VH.a7,sig=async x=>(await VB.slice(x[0],x[0]+4).text())+x[1];const o=[r.n,Object.keys(VH).length,await sig(c),await sig(d),await sig(VH.a5)];VH=null;VB=null;await new Promise(ok=>{const t=db.transaction('f','readwrite');t.objectStore('f').delete('voix');t.oncomplete=ok});return o}"""
    v = g.evaluate(VOIX); controle('nouvelles annonces ajoutées sans perdre les anciennes', v == [2, 121, 'RIFF344', 'RIFF68', 'RIFF544'], v)

    # --- sortie terminée au téléphone : la fiche bouge tout de suite, puis le FIT prend la place
    g.evaluate("""async()=>{await openRide(true);document.getElementById('go').click();const t0=Date.now()-1800e3;R.t0=t0;R.track=[];let d=0,a=100;
      for(let i=0;i<1800;i++){const up=(i/300|0)%2,v=up?4:8;d+=v;a+=up?v*.05:-v*.025;R.track.push([(45+d/111195)*RAD,1*RAD,a+Math.sin(i)*2,d,t0+i*1000,80,up?150:125,null])}R.dist=d;window.T0=Math.floor(t0/1000);finish()}"""); g.wait_for_timeout(500)
    controle('contrôle de départ refermé au démarrage', g.locator('#depart').count() == 0)
    controle('sortie du téléphone analysée', g.evaluate("plan.prov.length===1&&plan.prov[0].cl.length>=2&&plan.prov[0].gain<260"), g.evaluate("plan.prov.map(p=>[p.cl.length,p.gain,p.dist])"))
    controle('arrivée : plus de note à choisir de 1 à 10, douleur demandée', g.locator('#arrivee [data-e]').count() == 0 and g.locator('#arr-eff [data-dl]').count() == 3, g.inner_text('#arr-eff'))
    if os.environ.get('CAPTURE'): g.screenshot(path=os.environ['CAPTURE'].replace('.png', '-arrivee.png'))
    g.click('#arr-eff [data-dl="1"]'); controle('arrivée : répondre ne ferme pas l’écran', g.is_visible('#arrivee') and g.evaluate("Object.values(plan.ressenti).some(x=>x.d===1)"))
    g.click('#arrivee [data-fermer]'); g.wait_for_timeout(1500)
    controle('fiche ouverte dès la fin de sortie', g.is_visible('#fiche') and 'Mesuré par le téléphone' in g.inner_text('#fi-bil'))
    g.wait_for_timeout(9000); n = g.evaluate("fiche().sorties")
    if os.environ.get('CAPTURE'): g.screenshot(path=os.environ['CAPTURE'].replace('.png', '-fiche.png'), full_page=True)
    g.locator('#fit').set_input_files({'name': 'Dura.fit', 'mimeType': 'application/octet-stream', 'buffer': fit_fictif(g.evaluate("T0") + 20, 1700)}); g.wait_for_timeout(5000)
    controle('le FIT remplace la mesure du téléphone, sans doublon', g.evaluate("fiche().sorties") == n and g.evaluate("!fiche().E.at(-1).r.prov"), [n, g.evaluate("fiche().sorties")])
    g.wait_for_timeout(6000)
    controle('fiche ouverte après import du FIT', g.is_visible('#fiche'))
    o = g.evaluate("""()=>{const f=(h,t)=>effortCardio({hh:{[h]:t},time:t}),s=seuil(),sauve=JSON.stringify(plan.ressenti||{}),R0=rides.slice(),d=Date.now()/1000-3600,k=jour({start:d});
      rides.push({start:d,dist:20000,time:3600,indoor:false,hh:{[s]:3600}});plan.ressenti={};autoEffort();const auto={...plan.ressenti[k]};plan.ressenti[k]={e:2,d:0};autoEffort();const main=plan.ressenti[k].e;
      rides.length=0;rides.push(...R0);plan.ressenti=JSON.parse(sauve);return{doux:f(Math.round(s*.72),3600),dur:f(s,3600),long:f(Math.round(s*.85),5*3600),court:f(Math.round(s*.85),3600),sans:effortCardio({time:3600}),auto,main}}""")
    controle('effort calculé avec le cœur et la durée', o['doux'] <= 3 and 7 <= o['dur'] <= 8 and o['long'] > o['court'] and o['sans'] is None, o)
    controle('effort : rempli seul, mais jamais à la place de ta note', o['auto'].get('auto') == 1 and o['auto']['e'] >= 7 and o['main'] == 2, o)
    o = g.evaluate("""()=>{const h=Math.round(150),mk=(n,f)=>Array.from({length:n},(_,i)=>({253:1e9+i,3:h,...f(i)})),c=pwAnalyse({rec:mk(1500,i=>({5:i*400,2:Math.round((500+i*4*.06)*5),6:4000})),ses:[{}]}),t=pwAnalyse({rec:mk(1500,i=>({7:180,5:i*700})),ses:[{6:6}]});
      const p=plan.poids;plan.poids={'2025-01-01':100,'2025-12-31':80};const k=poidsLe(new Date('2025-07-02T12:00:00')/1000);plan.poids=p;return{c,t,attendu:fiW(4,.06)*88/.97,k}}""")
    controle('watts estimés en montée conformes au calcul physique', abs(o['c']['w'] - o['attendu']) < 6 and abs(o['c']['b'][1] - o['attendu']) < 6, o)
    controle('watts du home-trainer repris tels quels', o['t']['i'] == 1 and o['t']['w'] == 180 and o['t']['b'][:2] == [180, 180], o)
    controle('poids estimé entre deux pesées', 89 < o['k'] < 91, o['k'])
    controle('puissance affichée dans la fiche', g.evaluate("(()=>{const s=PW.s,r=rides.filter(r=>!r.indoor),n=Date.now()/1000;PW.s={};for(const x of r)PW.s[x.start]={w:200,b:[250,210,180],vm:50,st:3,kc:500};pwOuverts.add('r');dessinerFiche();const t=$('pw-r')?.textContent||'';pwOuverts.clear();PW.s=s;dessinerFiche();return /Puissance en montée/.test(t)&&/Record/.test(t)&&!/NaN|undefined/.test(t)})()"))
    g.wait_for_timeout(500); controle('portrait de la fiche affiché', g.evaluate("fiPhoto?true:document.querySelector('#fi-im img').naturalWidth>100"))
    if os.environ.get('CAPTURE'): g.screenshot(path=os.environ['CAPTURE'].replace('.png', '-portrait.png'))
    controle('retransmission retirée', g.locator('[data-tv]').count() == 0 and not os.path.exists(os.path.join(RACINE, 'commentateur.html')))

    controle('aucune erreur pendant tout le contrôle', not erreurs, erreurs)
    nav.close()
print(f'{sum(resultats)}/{len(resultats)} contrôles réussis')
sys.exit(0 if all(resultats) else 1)
