"""Contrôle de CycloCoach avec des données FICTIVES (dépôt public : ne rien y mettre de personnel).
Lancer depuis la racine du dépôt :  python3 tests/test_app.py   (Python + Playwright + Chromium)
"""
import datetime, functools, http.server, math, os, sys, tempfile, threading
from playwright.sync_api import sync_playwright

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Muet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serveur():
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Muet, directory=RACINE))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{s.server_port}/'

def gpx_fictif():
    pts = []
    for i in range(1201):                       # 24 km, deux côtes, coordonnées inventées
        km = i * 0.02
        alt = 50 + (60 * math.sin((km - 6) / 2 * math.pi / 2) if 6 <= km <= 8 else 60 if 8 < km < 10 else 0)
        pts.append(f'<trkpt lat="{45 + i*0.00018:.6f}" lon="1.000000"><ele>{alt:.1f}</ele></trkpt>')
    f = tempfile.NamedTemporaryFile('w', suffix='.gpx', delete=False)
    f.write('<?xml version="1.0"?><gpx version="1.1"><trk><trkseg>' + ''.join(pts) + '</trkseg></trk></gpx>')
    f.close(); return f.name

FAUX_GITHUB = """()=>{const vrai=window.fetch;window.DIST={f:null,puts:0};window.fetch=async(u,o={})=>{
 if(!String(u).includes('api.github.com'))return vrai(u,o);
 const rep=(s,x)=>({ok:s<300,status:s,json:async()=>x,text:async()=>JSON.stringify(x)});
 if(o.headers.Authorization!=='Bearer bonne')return rep(401,{});
 if(o.method==='PUT'){DIST.f=decodeURIComponent(escape(atob(JSON.parse(o.body).content)));DIST.puts++;return rep(200,{content:{sha:'s'+DIST.puts}})}
 if(!DIST.f)return rep(404,{});return rep(200,{sha:'s'+DIST.puts})}}"""

resultats = []
def controle(nom, ok, detail=''):
    resultats.append(ok); print(('OK    ' if ok else 'ÉCHEC ') + nom, detail if not ok else '')

base = serveur()
with sync_playwright() as p:
    nav = p.chromium.launch()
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
    g.click('#go'); g.wait_for_timeout(300)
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

    c = ctx.new_page(); e2 = []; c.on('pageerror', lambda e: e2.append(str(e))); c.route('**/*', filtre)
    c.goto(base + 'commentateur.html'); c.wait_for_timeout(1000)
    controle('page commentateur sans erreur', not e2, e2)
    controle('aucune erreur pendant tout le contrôle', not erreurs, erreurs)
    nav.close()
print(f'{sum(resultats)}/{len(resultats)} contrôles réussis')
sys.exit(0 if all(resultats) else 1)
