#!/usr/bin/env python3
"""Pone en la web los seguidores reales de cada cliente, sacados de Metricool.

Uso:
    python3 web-src/actualizar_seguidores.py <carpeta_metricool>

<carpeta_metricool> tiene un archivo <slug>.json por cliente (mims.json, moss.json...)
con la respuesta tal cual de Metricool getAnalyticsDataByMetrics con las métricas
IGEV01 (seguidores de Instagram) y TKEV07 (seguidores de TikTok). Conviene pedir desde
el primer día del mes siguiente a "grafica_ultimo_mes" de seguidores.json hasta hoy.

Qué cambia en web/ y web-src/:
  · los seguidores de Instagram de hoy de cada cliente (7.575 → 8.378, 10,3 mil → 10,5 mil);
  · lo que ha crecido con 21DAYS, redondeado hacia abajo (+6.500 → +7.500);
  · la fecha de esos datos (15/11/2026, 15 de noviembre de 2026...);
  · las gráficas de los casos: añade cada mes ya cerrado.

Nunca inventa nada: si falta un dato, o un número aparece donde no toca,
deja ese cliente como estaba y lo dice.
"""
import json
import os
import re
import sys
from datetime import date

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(RAIZ, "web-src", "seguidores.json")
CARPETAS = ("web", "web-src")
EXTENSIONES = (".html", ".json", ".js", ".xml")

MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
            "septiembre", "octubre", "noviembre", "diciembre"]
MESES_CA = ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost",
            "setembre", "octubre", "novembre", "desembre"]
MESES_EN = ["January", "February", "March", "April", "May", "June", "July", "August",
            "September", "October", "November", "December"]
CORTOS = {
    "es": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
    "ca": ["gen", "febr", "març", "abr", "maig", "juny", "jul", "ag", "set", "oct", "nov", "des"],
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
}


# ── formatos ──────────────────────────────────────────────────────────────
def miles(n, sep):
    return f"{n:,}".replace(",", sep)


def compacto(n):
    """10524 → ("10,5 mil", "10.5K"). Redondea hacia abajo para no exagerar."""
    d = n // 100
    ent, dec = divmod(d, 10)
    if dec == 0:
        return f"{ent} mil", f"{ent}K"
    return f"{ent},{dec} mil", f"{ent}.{dec}K"


def formas_numero(n, es_compacto=False):
    if es_compacto:
        return list(compacto(n))
    return [miles(n, "."), miles(n, ",")]


def formas_fecha(f):
    ca_mes = MESES_CA[f.month - 1]
    ca = f"{f.day} d'{ca_mes} de {f.year}" if ca_mes[0] in "ao" else f"{f.day} de {ca_mes} de {f.year}"
    return [
        f"{f.day:02d}/{f.month:02d}/{f.year}",
        f"{f.day} de {MESES_ES[f.month - 1]} de {f.year}",
        ca,
        f"{f.day} {MESES_EN[f.month - 1]} {f.year}",
    ]


def patron(token):
    fin = r"(?![\w])" if token[-1].isalpha() else r"(?![\d]|[.,]\d)"
    return re.compile(r"(?<![\d.,])" + re.escape(token) + fin)


def _dec(x, n, sep):
    t = f"{x:.{n}f}"
    return t.replace(".", sep)


def estilo(n, nombre, paso=1):
    """Devuelve (castellano/catalán, inglés) de un número con el estilo que usa la web."""
    if nombre == "miles":            # 1.326 / 1,326 (redondeado hacia abajo al paso)
        v = n // paso * paso
        return miles(v, "."), miles(v, ",")
    if nombre == "mil":              # 167 mil / 167K, 65,4 mil / 65.4K, 4,4 M / 4.4M (hacia abajo)
        if n >= 1_000_000:
            v = n // 100_000 / 10
            return _dec(v, 1, ",").replace(",0", "") + " M", _dec(v, 1, ".").replace(".0", "") + "M"
        if n >= 100_000:
            return f"{n // 1000} mil", f"{n // 1000}K"
        v = n // 100 / 10
        return _dec(v, 1, ",").replace(",0", "") + " mil", _dec(v, 1, ".").replace(".0", "") + "K"
    if nombre == "corto":            # como la función corto() de la web: 4,48 M · 171 mil · 92,9 mil
        if n >= 1_000_000:
            v = n // 10_000 / 100
            return _dec(v, 2, ",") + " M", _dec(v, 2, ".") + "M"
        if n >= 100_000:
            return f"{n // 1000} mil", f"{n // 1000}K"
        v = n // 100 / 10
        return _dec(v, 1, ",") + " mil", _dec(v, 1, ".") + "K"
    if nombre == "K":                # vídeos más vistos: 3,36 M · 140 K · 54,6 K (redondeado)
        if n >= 999_500:
            v = round(n / 1_000_000, 2)
            return _dec(v, 2, ",") + " M", _dec(v, 2, ".") + "M"
        if n >= 99_950:
            return f"{round(n / 1000)} K", f"{round(n / 1000)}K"
        v = round(n / 1000, 1)
        return _dec(v, 1, ",").replace(",0", "") + " K", _dec(v, 1, ".").replace(".0", "") + "K"
    if nombre == "veces":            # ×16 / ×6,5 (paso = decimales)
        if paso:
            v = int(n * 10 ** paso) / 10 ** paso
            return "×" + _dec(v, paso, ","), "×" + _dec(v, paso, ".")
        return f"×{int(n)}", f"×{int(n)}"
    raise ValueError(nombre)


def tokens(n, forma):
    es, en = estilo(n, forma["estilo"], forma.get("paso", 1))
    plantillas = forma.get("plantillas") or ["{es}", "{en}"]
    return [p.format(es=es, en=en) for p in plantillas]


# ── archivos ─────────────────────────────────────────────────────────────
def archivos():
    for carpeta in CARPETAS:
        for dp, _, fs in os.walk(os.path.join(RAIZ, carpeta)):
            for f in fs:
                ruta = os.path.join(dp, f)
                if f.endswith(EXTENSIONES) and os.path.abspath(ruta) != CONFIG:
                    yield ruta


def cargar_textos():
    textos = {}
    for ruta in archivos():
        with open(ruta, encoding="utf-8") as fh:
            textos[ruta] = fh.read()
    return textos


def contar(textos, token):
    p = patron(token)
    return sum(len(p.findall(t)) for t in textos.values())


def cambiar(textos, viejo, nuevo):
    p = patron(viejo)
    for ruta, t in textos.items():
        textos[ruta] = p.sub(nuevo, t)


def intentar_cambio(textos, pares, quien, avisos, estricto=True):
    """Cambia cada viejo→nuevo solo si es seguro: el nuevo no puede salir ya en la web
    por otro motivo. Con estricto, además todos los viejos tienen que estar.
    Devuelve True (cambiado), False (no se ha tocado por seguridad) o None (nada que cambiar)."""
    pares = list(dict.fromkeys((v, n) for v, n in pares if v != n))
    if not pares:
        return None
    presentes = [(v, n) for v, n in pares if contar(textos, v) > 0]
    if estricto and len(presentes) < len(pares):
        falta = next(v for v, n in pares if (v, n) not in presentes)
        avisos.append(f"{quien}: no encuentro «{falta}» en la web, no lo toco.")
        return False
    if not presentes:
        return None
    for viejo, nuevo in presentes:
        if contar(textos, nuevo) > 0:
            avisos.append(f"{quien}: «{nuevo}» ya sale en la web por otro motivo, no lo toco.")
            return False
    for viejo, nuevo in presentes:
        cambiar(textos, viejo, nuevo)
    return True


# ── Metricool ────────────────────────────────────────────────────────────
def leer_metricool(ruta):
    with open(ruta, encoding="utf-8") as fh:
        datos = json.load(fh)
    if isinstance(datos, dict) and "headers" not in datos and "result" in datos:
        datos = datos["result"]
    if isinstance(datos, str):
        datos = json.loads(datos)
    cols = datos["headers"][0]["columns"]
    i_ig, i_tt, i_d = cols.index("IGEV01"), (cols.index("TKEV07") if "TKEV07" in cols else None), cols.index("evdate")
    dias = {}
    for fila in datos["rows"]:
        d = fila[i_d]
        dia = date(int(d[:4]), int(d[4:6]), int(d[6:8]))

        def num(v):
            return None if v in (None, "") else int(float(v))
        dias[dia] = (num(fila[i_ig]), num(fila[i_tt]) if i_tt is not None else None)
    return dias


def id_video(url):
    m = re.search(r"instagram\.com/(?:reel|p)/([\w-]+)", url) or re.search(r"/video/(\d+)", url)
    return m.group(1) if m else None


def leer_videos(ruta, red):
    """Lista de vídeos de un archivo de Metricool (reels de Instagram o vídeos de TikTok)."""
    with open(ruta, encoding="utf-8") as fh:
        datos = json.load(fh)
    if isinstance(datos, dict) and "headers" not in datos and "result" in datos:
        datos = datos["result"]
    if isinstance(datos, str):
        datos = json.loads(datos)
    cols = datos["headers"][0]["columns"]
    if red == "ig":
        campos = {"fecha": "IGRE01", "url": "IGRE06", "views": "IGRE23", "likes": "IGRE10", "comments": "IGRE07"}
    else:
        campos = {"fecha": "TKPO01", "url": "TKPO03", "views": "TKPO07", "likes": "TKPO08", "comments": "TKPO09"}
    idx = {k: cols.index(v) for k, v in campos.items() if v in cols}
    videos = []
    for fila in datos["rows"]:
        url = fila[idx["url"]].split("?")[0]
        d = fila[idx["fecha"]]
        v = {"red": red, "url": url, "id": id_video(url), "fecha": date(int(d[:4]), int(d[4:6]), int(d[6:8]))}
        for k in ("views", "likes", "comments"):
            if k in idx and fila[idx[k]] not in (None, ""):
                v[k] = int(float(fila[idx[k]]))
        if v["id"] and "views" in v:
            videos.append(v)
    return videos


def ultimo(dias, campo, desde=None, hasta=None):
    for dia in sorted(dias, reverse=True):
        if hasta and dia > hasta:
            continue
        if desde and dia < desde:
            break
        v = dias[dia][campo]
        if v is not None:
            return dia, v
    return None, None


def fin_de_mes(dias, anyo, mes, campo):
    """Último dato de los 5 últimos días del mes, o None."""
    sig = date(anyo + (mes == 12), mes % 12 + 1, 1)
    ultimo_dia = date.fromordinal(sig.toordinal() - 1)
    return ultimo(dias, campo, desde=date.fromordinal(ultimo_dia.toordinal() - 4), hasta=ultimo_dia)[1]


# ── gráficas ─────────────────────────────────────────────────────────────
def idioma(etiquetas):
    if any(e[:1].isupper() for e in etiquetas):
        return "en"
    if set(etiquetas) & {"gen", "febr", "març", "maig", "juny", "ag", "set", "des"}:
        return "ca"
    return "es"


def lista_js(valores):
    return ",".join("null" if v is None else str(v) for v in valores)


def ampliar_grafica(texto, slug, meses_nuevos, ig_nuevos, tt_nuevos):
    ini = texto.find('{slug:"%s"' % slug)
    if ini < 0:
        return texto, False
    fin = texto.find("{slug:", ini + 5)
    fin = len(texto) if fin < 0 else fin
    trozo = texto[ini:fin]
    m_meses = re.search(r"meses:\[([^\]]*)\]", trozo)
    m_ig = re.search(r"\big:\[([^\]]*)\]", trozo)
    m_tt = re.search(r"\btt:(\[[^\]]*\]|null)", trozo)
    if not (m_meses and m_ig and m_tt):
        return texto, False
    etiquetas = re.findall(r'"([^"]*)"', m_meses.group(1))
    leng = idioma(etiquetas)
    nuevas = etiquetas + [CORTOS[leng][m - 1] for (_, m) in meses_nuevos]
    trozo = trozo.replace(m_meses.group(0), "meses:[" + ",".join(f'"{e}"' for e in nuevas) + "]", 1)
    trozo = trozo.replace(m_ig.group(0), "ig:[" + m_ig.group(1) + "," + lista_js(ig_nuevos) + "]", 1)
    if m_tt.group(1) != "null":
        trozo = trozo.replace(m_tt.group(0), "tt:[" + m_tt.group(1)[1:-1] + "," + lista_js(tt_nuevos) + "]", 1)
    return texto[:ini] + trozo + texto[fin:], True


def segmento(texto, slug):
    ini = texto.find('{slug:"%s"' % slug)
    if ini < 0:
        return None, None
    fin = texto.find("{slug:", ini + 5)
    return ini, (len(texto) if fin < 0 else fin)


def poner_tops(texto, slug, mejores):
    ini, fin = segmento(texto, slug)
    if ini is None:
        return texto
    trozo = texto[ini:fin]
    m_meses = re.search(r"meses:\[([^\]]*)\]", trozo)
    m_tops = re.search(r"tops:\[\[.*?\]\]", trozo)
    if not (m_meses and m_tops):
        return texto
    leng = idioma(re.findall(r'"([^"]*)"', m_meses.group(1)))
    filas = []
    for v in mejores:
        es, en = estilo(v["views"], "K")
        d = v["fecha"]
        etiqueta = f'{"Reel" if v["red"] == "ig" else "TikTok"}, {d.day} {CORTOS[leng][d.month - 1]} {d.year}'
        filas.append('["%s","%s","%s"]' % (en if leng == "en" else es, etiqueta, v["url"]))
    trozo = trozo.replace(m_tops.group(0), "tops:[" + ",".join(filas) + "]", 1)
    return texto[:ini] + trozo + texto[fin:]


# ── principal ────────────────────────────────────────────────────────────
def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    carpeta = sys.argv[1]
    with open(CONFIG, encoding="utf-8") as fh:
        conf = json.load(fh)
    textos = cargar_textos()
    originales = dict(textos)
    avisos, hechos = [], []
    fechas_datos = []
    todos_bien = True

    datos = {}
    for slug in conf["clientes"]:
        ruta = os.path.join(carpeta, slug + ".json")
        if not os.path.exists(ruta):
            avisos.append(f"{slug}: no hay datos de Metricool, no lo toco.")
            todos_bien = False
            continue
        datos[slug] = leer_metricool(ruta)

    # Vídeos de Metricool: <nombre>_reels.json (Instagram) y <nombre>_tiktok.json
    videos_de, todos_videos = {}, {}
    for f in sorted(os.listdir(carpeta)):
        m = re.match(r"(.+)_(reels|tiktok)\.json$", f)
        if m:
            lista = leer_videos(os.path.join(carpeta, f), "ig" if m.group(2) == "reels" else "tt")
            videos_de.setdefault(m.group(1), []).extend(lista)
            todos_videos.update({v["id"]: v for v in lista})
    actualizados = set()

    # 1. Seguidores de hoy y crecimiento
    for slug, c in conf["clientes"].items():
        if slug not in datos:
            continue
        dia, ig = ultimo(datos[slug], 0)
        if ig is None:
            avisos.append(f"{slug}: Metricool no da seguidores de Instagram, no lo toco.")
            todos_bien = False
            continue
        es_comp = c.get("compacto", False)
        pares = list(zip(formas_numero(c["ig"], es_comp), formas_numero(ig, es_comp)))
        crece_nuevo = None
        if "crece" in c:
            k = c["crece"]
            crece_nuevo = max(0, (ig - k["antes"]) // k["paso"] * k["paso"])
            if crece_nuevo >= k["paso"]:
                pares += list(zip(formas_numero(k["valor"]), formas_numero(crece_nuevo)))
            else:
                crece_nuevo = None
        if intentar_cambio(textos, pares, slug, avisos) is not False:
            antes = c["ig"]
            c["ig"] = ig
            if crece_nuevo is not None:
                c["crece"]["valor"] = crece_nuevo
            fechas_datos.append(dia)
            actualizados.add(slug)
            if antes != ig:
                hechos.append(f"{slug}: {antes} → {ig} seguidores en Instagram"
                              + (f" (+{crece_nuevo} con 21DAYS)" if crece_nuevo else ""))
        else:
            todos_bien = False

    # 2. Fecha de los datos (solo si todos los clientes se han actualizado)
    if todos_bien and fechas_datos:
        nueva = min(fechas_datos)
        vieja = date.fromisoformat(conf["fecha"])
        if nueva > vieja:
            if intentar_cambio(textos, list(zip(formas_fecha(vieja), formas_fecha(nueva))), "fecha", avisos, False):
                conf["fecha"] = nueva.isoformat()
                hechos.append(f"fecha de los datos: {vieja.isoformat()} → {nueva.isoformat()}")
    elif not todos_bien:
        avisos.append("Como algún cliente no se ha podido actualizar, dejo la fecha como estaba.")

    # 3. Gráficas: meses cerrados que faltan
    a, m = map(int, conf["grafica_ultimo_mes"].split("-"))
    hoy = date.today()
    meses = []
    while True:
        a, m = (a + (m == 12), m % 12 + 1)
        if (a, m) >= (hoy.year, hoy.month):
            break
        meses.append((a, m))
    if meses:
        graficas_ok = True
        valores = {}
        for slug in conf["clientes"]:
            if slug not in datos:
                graficas_ok = False
                break
            ig_v = [fin_de_mes(datos[slug], y, mm, 0) for (y, mm) in meses]
            tt_v = [fin_de_mes(datos[slug], y, mm, 1) for (y, mm) in meses]
            if any(v is None for v in ig_v):
                avisos.append(f"{slug}: falta el dato de algún fin de mes, no amplío las gráficas.")
                graficas_ok = False
                break
            valores[slug] = (ig_v, tt_v)
        if graficas_ok:
            for ruta in textos:
                if "{slug:" not in textos[ruta]:
                    continue
                for slug, (ig_v, tt_v) in valores.items():
                    textos[ruta], _ = ampliar_grafica(textos[ruta], slug, meses, ig_v, tt_v)
            conf["grafica_ultimo_mes"] = "%d-%02d" % meses[-1]
            hechos.append("gráficas: añadido " + ", ".join(CORTOS["es"][mm - 1] + f" {y}" for y, mm in meses))

    # 4. Veces que se han multiplicado los seguidores (×9, ×7,3...)
    for k in conf.get("veces", []):
        slug = k["cliente"]
        if slug not in actualizados:
            continue
        forma = {"estilo": "veces", "paso": k.get("decimales", 0)}
        nuevo = conf["clientes"][slug]["ig"] / k["antes"]
        r = intentar_cambio(textos, list(zip(tokens(k["valor"], forma), tokens(nuevo, forma))), slug + " (×)", avisos, False)
        if r:
            hechos.append(f"{slug}: {tokens(k['valor'], forma)[0]} → {tokens(nuevo, forma)[0]} seguidores")
        if r is not False:
            k["valor"] = tokens(nuevo, forma)[1][1:]
            k["valor"] = float(k["valor"]) if "." in k["valor"] else int(k["valor"])

    # 5. Seguidores de TikTok
    for k in conf.get("tiktok", []):
        slug = k["cliente"]
        if slug not in datos:
            continue
        _, tt = ultimo(datos[slug], 1)
        if tt is None:
            continue
        forma = {"estilo": "miles", "paso": k.get("paso", 1), "plantillas": k.get("plantillas")}
        r = intentar_cambio(textos, list(zip(tokens(k["valor"], forma), tokens(tt, forma))), slug + " (TikTok)", avisos, False)
        if r:
            hechos.append(f"{slug}: TikTok {tokens(k['valor'], forma)[0]} → {tokens(tt, forma)[0]}")
        if r is not False:
            k["valor"] = tt // forma["paso"] * forma["paso"]

    # 6. Cifras de vídeos concretos. Solo suben: algunas salen del contador público,
    #    que da más que Metricool, y no queremos bajarlas.
    for vdef in conf.get("videos", []):
        v = todos_videos.get(vdef["id"])
        if not v:
            avisos.append(f"{vdef['nombre']}: Metricool no trae este vídeo, no lo toco.")
            continue
        # Todas las formas de un mismo vídeo se cambian a la vez: dos formas
        # (p. ej. «167 mil» y «171 mil») pueden acabar en el mismo número nuevo.
        suben = [(f, v.get(f["campo"])) for f in vdef["formas"]
                 if v.get(f["campo"]) is not None and v.get(f["campo"]) > f["valor"]]
        if not suben:
            continue
        pares = [p for f, n in suben for p in zip(tokens(f["valor"], f), tokens(n, f))]
        r = intentar_cambio(textos, pares, vdef["nombre"], avisos, False)
        if r:
            cambios = dict.fromkeys(f"{tokens(f['valor'], f)[0]} → {tokens(n, f)[0]}" for f, n in suben
                                    if tokens(f["valor"], f) != tokens(n, f))
            hechos.append(f"{vdef['nombre']}: " + ", ".join(cambios))
        if r is not False:
            for f, n in suben:
                f["valor"] = n

    # 7. Lista «Reels que funcionan»: visualizaciones, me gusta y comentarios (solo suben)
    hoy_txt = date.today().strftime("%d/%m/%Y")
    p_reel = re.compile(r'\["([\w-]+)","(@[^"]+)",(\d+),(\d+|null),(\d+),"([^"]+)"(?:,"([^"]*)")?\]')
    reels_cambiados = set()

    def nuevo_reel(m):
        if m.group(7) == "ig+tt":
            return m.group(0)
        v = todos_videos.get(id_video(m.group(6)))
        if not v:
            return m.group(0)
        vi, li, co = int(m.group(3)), m.group(4), int(m.group(5))
        nv, nc = max(vi, v.get("views", 0)), max(co, v.get("comments", 0))
        nl = li if li == "null" else str(max(int(li), v.get("likes", 0)))
        if (nv, nl, nc) == (vi, li, co):
            return m.group(0)
        reels_cambiados.add(m.group(2))
        return f'["{m.group(1)}","{m.group(2)}",{nv},{nl},{nc},"{m.group(6)}","{hoy_txt}"]'

    for ruta, t in textos.items():
        a = t.find("const REELS = [")
        if a < 0:
            continue
        b = t.find("].sort", a)
        textos[ruta] = t[:a] + p_reel.sub(nuevo_reel, t[a:b]) + t[b:]
    if reels_cambiados:
        hechos.append("lista de reels: " + ", ".join(sorted(reels_cambiados)))

    # 8. Los 3 vídeos más vistos de cada caso (Instagram + TikTok, según Metricool)
    for slug in conf.get("tops", []):
        lista = videos_de.get(slug, [])
        if len(lista) < 3:
            avisos.append(f"{slug}: no hay vídeos de Metricool, dejo sus más vistos como estaban.")
            continue
        mejores = sorted(lista, key=lambda v: -v["views"])[:3]
        antes = dict(textos)
        for ruta in textos:
            if '{slug:"%s"' % slug in textos[ruta]:
                textos[ruta] = poner_tops(textos[ruta], slug, mejores)
        if textos != antes:
            hechos.append(f"{slug}: vídeos más vistos → " + ", ".join(estilo(v["views"], "K")[0] for v in mejores))

    # Guardar
    cambiados = 0
    for ruta, t in textos.items():
        if t != originales[ruta]:
            with open(ruta, "w", encoding="utf-8") as fh:
                fh.write(t)
            cambiados += 1
    with open(CONFIG, "w", encoding="utf-8") as fh:
        json.dump(conf, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    for h in hechos:
        print("✔ " + h)
    for av in avisos:
        print("⚠ " + av)
    print(f"{cambiados} archivos cambiados." if cambiados else "Nada que cambiar.")

    # las cifras dentro de las diapositivas de los carruseles (fotos y vídeos)
    import subprocess, sys
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                 "parchear_carruseles.py")], check=False)


if __name__ == "__main__":
    main()
