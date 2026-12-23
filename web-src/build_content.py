"""Monta en web/ el blog, las páginas de servicio y ciudad (español y catalán) y el sitemap.
Uso: python3 build_content.py <carpeta web-src> <carpeta web> [AAAA-MM-DD]
Solo publica los artículos cuya fecha de publicación ya ha llegado. Los enlaces a artículos
que aún no se han publicado se quedan como texto normal hasta su día."""
import sys,os,re,json,html,glob,datetime,shutil
SRC,OUT=sys.argv[1],sys.argv[2]
TODAY=sys.argv[3] if len(sys.argv)>3 else datetime.date.today().isoformat()
D='https://21daysagency.com'
esc=lambda t:html.escape(t,quote=True)
posts=json.load(open(os.path.join(SRC,'posts.json'),encoding='utf8'))
pages=json.load(open(os.path.join(SRC,'pages.json'),encoding='utf8'))
spa_urls=json.load(open(os.path.join(SRC,'spa_urls.json'),encoding='utf8'))
live=[p for p in posts if p['publish_date']<=TODAY]
live.sort(key=lambda p:(p['publish_date'],-posts.index(p)),reverse=True)
live_paths={f"/blog/{p['slug']}/" for p in live}
MESES=['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']
fecha=lambda iso:f"{int(iso[8:10])} de {MESES[int(iso[5:7])-1]} de {iso[:4]}"
CASE_DIR={'pilates-and-co':'pilates'}
CASE_NAME={'pilates-and-co':'Pilates & Co','moss':'MOSS','la-tremenda':'La Tremenda','mims':"Mim's Café Costura",'clinica-dermaesthetics':'Clínica Dermaesthetics'}
def clean_links(h):
    # Un enlace a un artículo que aún no está publicado se queda como texto
    def f(m):
        href=m.group(1)
        if href.startswith('/blog/') and href!='/blog/' and href not in live_paths: return m.group(2)
        return m.group(0)
    return re.sub(r'<a href="([^"]+)">(.*?)</a>',f,h,flags=re.S)
CSS=open(os.path.join(SRC,'content.css'),encoding='utf8').read()
T={'es':{'serv':'Servicios','res':'Resultados','cta':'Trabajemos juntos','blog':'Blog','foot':'© 2026 21DAYS · Carrer de la Foneria, 29, Mataró','casos':'Casos reales','faq':'Preguntas frecuentes','cta_h':'¿Quieres que tu negocio sea el siguiente caso?','cta_p':'21DAYS trabaja con pocos negocios a la vez. Responde siete preguntas y descubre si encajáis.','cta_b':'Trabajemos juntos','lang':'Català','ver':'Ver el caso'},
   'ca':{'serv':'Serveis','res':'Resultats','cta':'Treballem junts','blog':'Blog','foot':'© 2026 21DAYS · Carrer de la Foneria, 29, Mataró','casos':'Casos reals','faq':'Preguntes freqüents','cta_h':'Vols que el teu negoci sigui el pròxim cas?','cta_p':'21DAYS treballa amb pocs negocis alhora. Respon set preguntes i descobreix si encaixeu.','cta_b':'Treballem junts','lang':'Castellano','ver':'Veure el cas'}}
def doc(lang,title,desc,path,inner,ld,alt=None,og='website'):
    t=T[lang];u=D+path
    alts=''
    if alt:
        es_p,ca_p=(path,alt) if lang=='es' else (alt,path)
        alts=f'<link rel="alternate" hreflang="es" href="{D}{es_p}"><link rel="alternate" hreflang="ca" href="{D}{ca_p}"><link rel="alternate" hreflang="x-default" href="{D}{es_p}">'
    lds=''.join(f'<script type="application/ld+json">{json.dumps(x,ensure_ascii=False)}</script>' for x in ld)
    if alt: es_h,ca_h=(path,alt) if lang=='es' else (alt,path)
    else: es_h,ca_h=(path,'/ca/') if lang=='es' else ('/',path)
    cur=lambda l:' aria-current="true"' if l==lang else ''
    sw=f'<span class="langs"><a href="{es_h}" hreflang="es"{cur("es")}>ES</a><a href="{ca_h}" hreflang="ca"{cur("ca")}>CA</a><a href="/en/" hreflang="en">EN</a></span>'
    serv='/servicios/' if lang=='es' else '/ca/servicios/'
    return f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="google" content="notranslate">
<script>(function(){{try{{document.addEventListener("click",function(e){{var a=e.target.closest&&e.target.closest("a[hreflang]");if(a)localStorage.setItem("21d-idioma",a.getAttribute("hreflang"))}},true)}}catch(e){{}}}})();</script>
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{u}">{alts}
<meta name="robots" content="index,follow">
<meta property="og:type" content="{og}">
<meta property="og:site_name" content="21DAYS Agency">
<meta property="og:locale" content="{'es_ES' if lang=='es' else 'ca_ES'}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{u}">
<meta property="og:image" content="{D}/og-21days.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="21DAYS"><meta name="twitter:image" content="{D}/og-21days.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,300..800&display=swap">
<style>{CSS}</style>
{lds}
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/icono-192.png" type="image/png" sizes="192x192"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<script src="/consent-pixel.js" defer></script>
</head>
<body>
<header class="top"><div class="top-in"><a class="logo" href="{'/' if lang=='es' else '/ca/'}"><span>21</span>DAYS</a>
<nav><a class="hide-m" href="{serv}">{t['serv']}</a><a class="hide-m" href="/resultados/">{t['res']}</a><a href="/blog/">{t['blog']}</a>{sw}<a class="btn dk" href="/encajamos/">{t['cta']}</a></nav></div></header>
{inner}
<footer><div class="f-in"><span>{t['foot']}</span>
<nav><a href="/servicios/">Servicios</a><a href="/resultados/">Resultados</a><a href="/blog/">Blog</a><a href="/agencia-marketing-mataro/">Mataró</a><a href="/agencia-marketing-maresme/">Maresme</a><a href="/agencia-marketing-granollers/">Granollers</a><a href="/agencia-marketing-barcelona/">Barcelona</a><a href="/aviso-legal/">Aviso legal</a><a href="/privacidad/">Privacidad</a><a href="/cookies/">Cookies</a></nav></div></footer>
</body>
</html>
'''
ORGREF={"@type":"Organization","name":"21DAYS Agency","url":D+"/"}
def write(path,content):
    out=os.path.join(OUT,path.strip('/'),'index.html');os.makedirs(os.path.dirname(out),exist_ok=True)
    open(out,'w',encoding='utf8').write(content)
def faq_ld(faq): return {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q["q"],"acceptedAnswer":{"@type":"Answer","text":q["a"]}} for q in faq]}
def cta(lang): t=T[lang]; return f'<aside class="cta"><h2>{t["cta_h"]}</h2><p>{t["cta_p"]}</p><a class="btn" href="/encajamos/">{t["cta_b"]}</a></aside>'
# ── Blog: limpiar lo anterior y regenerar ──
shutil.rmtree(os.path.join(OUT,'blog'),ignore_errors=True)
cards=lambda ps:''.join(f'<a class="card" href="/blog/{p["slug"]}/"><small>{esc(p["category"])} · {p["read_min"]} min</small><b>{esc(p["h1"])}</b><p>{esc(p["excerpt"])}</p></a>' for p in ps)
for i,p in enumerate(live):
    path=f'/blog/{p["slug"]}/'
    rel=[q for q in live if q is not p][:0] or []
    same=[q for q in live if q is not p and q['category']==p['category']]
    other=[q for q in live if q is not p and q['category']!=p['category']]
    rel=(same+other)[:3]
    inner=f'''<main class="wrap"><p class="crumb"><a href="/">Inicio</a> / <a href="/blog/">Blog</a></p>
<span class="tag">{esc(p["category"])}</span>
<h1>{esc(p["h1"])}</h1>
<p class="meta">Por el equipo de 21DAYS · {p["read_min"]} min de lectura · {fecha(p["publish_date"])}</p>
<article>{clean_links(p["body_html"])}</article>
{cta('es')}
</main>
<section class="related"><h2>Sigue leyendo</h2><div class="grid">{cards(rel)}</div></section>'''
    ld=[{"@context":"https://schema.org","@type":"BlogPosting","headline":p["h1"],"description":p["description"],"datePublished":p["publish_date"],"dateModified":p["publish_date"],"inLanguage":"es-ES","mainEntityOfPage":D+path,"image":D+"/oficina/01.jpg","author":ORGREF,"publisher":{**ORGREF,"logo":{"@type":"ImageObject","url":D+"/logo-21days.png"}},"keywords":p["keyword"]},
        faq_ld(p["faq"]),
        {"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Inicio","item":D+"/"},{"@type":"ListItem","position":2,"name":"Blog","item":D+"/blog/"},{"@type":"ListItem","position":3,"name":p["h1"],"item":D+path}]}]
    t=p['title'] if len(p['title'])>50 else p['title']+' · 21DAYS'
    write(path,doc('es',t,p['description'],path,inner,ld,og='article'))
cats=[]
for p in live:
    if p['category'] not in cats: cats.append(p['category'])
inner=f'''<section class="bhero"><span class="tag">Blog</span><h1>Ideas para que tu negocio crezca en redes.</h1><p>Guías prácticas y casos reales de negocios de Mataró, el Maresme, el Vallès y Barcelona, escritas por el equipo de 21DAYS.</p></section>
<section class="blist"><div class="grid">{cards(live)}</div></section>'''
write('/blog/',doc('es','Blog de marketing en redes sociales · 21DAYS Mataró','Guías y casos reales sobre redes sociales, contenido viral, TikTok e IA para negocios de Mataró, el Maresme y Barcelona, por el equipo de 21DAYS.','/blog/',inner,[{"@context":"https://schema.org","@type":"Blog","name":"Blog de 21DAYS","url":D+"/blog/","publisher":ORGREF}]))
# ── Páginas de servicio, ciudad y catalán ──
for pg in pages:
    lang=pg['lang'];t=T[lang]
    cs=''.join(f'<a class="case" href="/casos/{c}/"><img src="/casos/{CASE_DIR.get(c,c)}/01_portada.jpg" alt="{esc(CASE_NAME[c])}" loading="lazy"><b>{esc(CASE_NAME[c])}</b><small>{t["ver"]} →</small></a>' for c in pg.get('cases',[]) if c in CASE_NAME)
    inner=f'''<section class="phero"><div class="phero-in"><span class="tag">{esc(pg["eyebrow"])}</span><h1>{esc(pg["h1"])}</h1><p class="intro">{esc(pg["intro"])}</p>
<p class="acts"><a class="btn" href="/encajamos/">{t["cta_b"]}</a><a class="btn ghost" href="/resultados/">{t["res"]}</a></p></div></section>
<main class="wrap"><article>{clean_links(pg["body_html"])}</article>
{f'<section class="cases"><h2>{t["casos"]}</h2><div class="cgrid">{cs}</div></section>' if cs else ''}
{cta(lang)}</main>'''
    ld=[{"@context":"https://schema.org","@type":"WebPage","name":pg["h1"],"description":pg["description"],"inLanguage":"es-ES" if lang=='es' else "ca-ES","url":D+pg["path"],"about":{"@type":"ProfessionalService","name":"21DAYS Agency","url":D+"/","address":{"@type":"PostalAddress","streetAddress":"Carrer de la Foneria, 29","postalCode":"08304","addressLocality":"Mataró","addressRegion":"Barcelona","addressCountry":"ES"},"areaServed":["Mataró","Maresme","Granollers","Vallès","Barcelona","Badalona"]}},faq_ld(pg["faq"])]
    write(pg['path'],doc(lang,pg['title'],pg['description'],pg['path'],inner,ld,alt=pg.get('alt_path')))
# ── Sitemap ──
urls=[(u,pr,None) for u,pr in spa_urls]
urls.insert(1,('/blog/','0.8',None))
for pg in pages: urls.append((pg['path'],'0.9' if pg['lang']=='es' else '0.7',pg.get('alt_path')))
for p in live: urls.append((f"/blog/{p['slug']}/",'0.7',None))
def alt_xml(u,alt):
    if not alt: return ''
    es_p,ca_p=(alt,u) if u.startswith('/ca/') else (u,alt)
    return f'<xhtml:link rel="alternate" hreflang="es" href="{D}{es_p}"/><xhtml:link rel="alternate" hreflang="ca" href="{D}{ca_p}"/>'
open(os.path.join(OUT,'sitemap.xml'),'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'+''.join(f'  <url><loc>{D}{u}</loc><lastmod>{TODAY}</lastmod><priority>{pr}</priority>{alt_xml(u,a)}</url>\n' for u,pr,a in urls)+'</urlset>\n')
open(os.path.join(OUT,'robots.txt'),'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {D}/sitemap.xml\n')
pend=sorted({p['publish_date'] for p in posts if p['publish_date']>TODAY})
print(f'{TODAY}: {len(live)} artículos publicados, {len(posts)-len(live)} pendientes', ('· próxima publicación '+pend[0]) if pend else '· no quedan pendientes', f'· {len(pages)} páginas')
