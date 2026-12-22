#!/usr/bin/env python3
"""Pone las cifras de hoy dentro de las diapositivas de los casos de éxito.

Las diapositivas (web/casos/<cliente>/NN_*.jpg y .mp4) se hicieron con las cifras
del día en que se diseñaron (+6.500, 7.575, ×8...). La web, en cambio, se
actualiza cada mes con Metricool. Este script borra esas cifras viejas de la
imagen y del vídeo y escribe encima las de web-src/seguidores.json, para que la
diapositiva y el texto de la página digan siempre lo mismo.

Uso:
    python3 web-src/parchear_carruseles.py            # rehace las que han cambiado
    python3 web-src/parchear_carruseles.py --todas    # rehace todas
    python3 web-src/parchear_carruseles.py --prueba DIR   # deja una muestra en DIR

Siempre parte de los originales de web-src/carruseles/originales/, así que se
puede repetir tantas veces como haga falta. Qué cifra va en cada sitio está en
web-src/carruseles/cambios.json. No toca la luz ni el color: solo la zona del
número.
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(RAIZ, "web-src", "carruseles")
ORIG = os.path.join(DIR, "originales")
CAMBIOS = os.path.join(DIR, "cambios.json")
SEGUIDORES = os.path.join(RAIZ, "web-src", "seguidores.json")
FUENTES = os.path.join(DIR, "fuentes")
W, H, FPS = 720, 900, 30


# ── cifras ────────────────────────────────────────────────────────────────
def miles(n):
    return f"{n:,}".replace(",", ".")


def valores():
    conf = json.load(open(SEGUIDORES, encoding="utf-8"))
    out = {}
    for slug, c in conf["clientes"].items():
        v = {"ig": miles(c["ig"]), "igraw": str(c["ig"])}
        d = c["ig"] // 100
        ent, dec = divmod(d, 10)
        v["igc"] = f"{ent},{dec}" if dec else str(ent)
        if "crece" in c:
            v["crece"] = miles(c["crece"]["valor"])
        out[slug] = v
    for e in conf.get("veces", []):
        if "decimales" not in e and "veces" not in out.setdefault(e["cliente"], {}):
            out[e["cliente"]]["veces"] = str(e["valor"])
    for e in conf.get("tiktok", []):
        out.setdefault(e["cliente"], {})["tiktok"] = miles(e["valor"])
    return out


# ── dibujo ────────────────────────────────────────────────────────────────
def fuente(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre + ".otf"), tam)


def rellenar(img, mask, vueltas=400):
    """Rellena los píxeles de mask con lo que los rodea (como un borrado suave)."""
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return
    y0, y1, x0, x1 = ys.min() - 1, ys.max() + 2, xs.min() - 1, xs.max() + 2
    r = img[y0:y1, x0:x1].astype(np.float64)
    m = mask[y0:y1, x0:x1]
    # punto de partida: la media del borde
    r[m] = r[~m].mean(0)
    for _ in range(vueltas):
        s = (np.roll(r, 1, 0) + np.roll(r, -1, 0) + np.roll(r, 1, 1) + np.roll(r, -1, 1)) / 4
        r[m] = s[m]
    img[y0:y1, x0:x1] = np.clip(r + 0.5, 0, 255).astype(np.uint8)


def dilatar(m, n):
    for _ in range(n):
        m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    return m


def medir(f, texto):
    """Caja de tinta de un texto y altura de una cifra en esa fuente."""
    b = f.getbbox(texto, anchor="ls")
    cap = -f.getbbox("0", anchor="ls")[1]
    return b, cap


def poner_texto(img, c, texto):
    x0, y0, x1, y1 = c["caja"]
    mg = c.get("margen", 3)
    rx0, ry0, rx1, ry1 = x0 - mg, y0 - mg, x1 + mg + 1, y1 + mg + 1
    zona = img[ry0:ry1, rx0:rx1].astype(np.int32)
    anillo = np.concatenate([zona[:2].reshape(-1, 3), zona[-2:].reshape(-1, 3),
                             zona[:, :2].reshape(-1, 3), zona[:, -2:].reshape(-1, 3)])
    fondo = np.median(anillo, 0)
    dist = np.sqrt(((zona - fondo) ** 2).sum(-1))
    tinta = zona[dist > dist.max() * 0.7].mean(0)
    color = tuple(int(v) for v in c.get("color", tinta))
    m = np.zeros(img.shape[:2], bool)
    m[ry0:ry1, rx0:rx1] = dist > 14
    m = dilatar(m, 1)
    m[:ry0] = m[ry1:] = False
    m[:, :rx0] = m[:, rx1:] = False
    rellenar(img, m)

    # tamaño: que la cifra nueva tenga la misma altura que la vieja
    alto = c.get("alto", y1 - y0)
    f40 = fuente(c["fuente"], 40)
    tam = 40 * alto / medir(f40, "0")[1]
    f = fuente(c["fuente"], round(tam * 4))
    # y la misma anchura de letra: se estrecha igual que la tipografía original
    viejo = c.get("viejo")
    bv = f.getbbox(viejo, anchor="ls") if viejo else None
    sx = (x1 - x0 + 1) * 4 / (bv[2] - bv[0]) if viejo else 1.0
    bn = f.getbbox(texto, anchor="ls")
    hueco = (x1 - x0 + 1 + c.get("holgura", 4)) * 4
    if (bn[2] - bn[0]) * sx > hueco:  # nunca más ancho que el número viejo
        sx = hueco / (bn[2] - bn[0])
    pad = 8
    capa = Image.new("L", (bn[2] - bn[0] + 2 * pad, bn[3] - bn[1] + 2 * pad), 0)
    ImageDraw.Draw(capa).text((pad - bn[0], pad - bn[1]), texto, font=f, fill=255, anchor="ls")
    ancho = capa.width * sx
    capa = capa.resize((max(1, round(ancho)), capa.height), Image.LANCZOS)
    ancho_tinta = (bn[2] - bn[0]) * sx
    alin = c.get("alinear", "izq")
    if alin == "izq":
        izq = x0 * 4
    elif alin == "dcha":
        izq = (x1 + 1) * 4 - ancho_tinta
    else:
        izq = (x0 + x1 + 1) / 2 * 4 - ancho_tinta / 2
    cap4 = medir(f, "0")[1]
    arriba = y0 * 4 - (cap4 + bn[1])  # la parte alta de las cifras en y0
    lienzo = Image.new("L", (W * 4, H * 4), 0)
    lienzo.paste(capa, (round(izq - pad * sx), round(arriba - pad)))
    a = np.asarray(lienzo.resize((W, H), Image.LANCZOS), np.float64)[..., None] / 255
    img[:] = np.clip(img * (1 - a) + np.array(color) * a + 0.5, 0, 255).astype(np.uint8)


def parchear(img, cambios, vals):
    out = img.copy()
    for c in cambios:
        texto = c["texto"].format(**vals)
        poner_texto(out, c, texto)
    return out


# ── vídeo ─────────────────────────────────────────────────────────────────
def leer_video(ruta):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", ruta, "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def escribir_video(frames, ruta):
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", "-an", ruta], stdin=subprocess.PIPE)
    p.stdin.write(frames.tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg no pudo guardar " + ruta)


def parchear_video(origen, destino, cambios, vals, mover=60):
    """Las tarjetas entran con fundido y deslizándose, y algunos números cuentan
    hacia arriba. En cada fotograma se busca dónde está la tarjeta (comparando lo
    que rodea al número con el último fotograma) y cuánto se ve, y se pone el
    número nuevo justo ahí, con la misma transparencia."""
    fr = leer_video(origen).copy()
    F = fr[-1].astype(np.float32)
    P = parchear(fr[-1], cambios, vals).astype(np.float32)
    B = fr[0].astype(np.float32)
    for c in cambios:
        x0, y0, x1, y1 = c["caja"]
        mg = c.get("margen", 3) + 2
        ry0, ry1, rx0, rx1 = y0 - mg, y1 + mg + 1, x0 - mg, x1 + mg + 1
        # ventana de referencia: el número y lo que lo rodea
        ty0, ty1 = max(mover, ry0 - 8), min(H - mover, ry1 + 8)
        tx0, tx1 = max(0, rx0 - 50), min(W, rx1 + 50)
        peso = np.ones((ty1 - ty0, tx1 - tx0, 1), np.float32)
        peso[y0 - ty0:y1 - ty0 + 1, max(0, x0 - tx0):x1 - tx0 + 1] = 0  # el número cambia al contar
        desp = list(range(-mover, mover + 1))
        Fs = np.stack([F[ty0 - s:ty1 - s, tx0:tx1] for s in desp])
        Bt = B[ty0:ty1, tx0:tx1]
        D = (Fs - Bt) * np.sqrt(peso)
        DD = (D * D).sum(axis=(1, 2, 3))
        estatico = DD[desp.index(0)] < 4.0 * peso.sum()  # ya estaba así desde el primer fotograma
        # líneas que cuentan hacia arriba e insignias que aparecen creciendo
        vent = c.get("ventana")
        insignia = bool(vent) and c.get("insignia", False)
        if vent:
            vx0, vy0, vx1, vy1 = vent
            Fv, Pv = F[vy0:vy1, vx0:vx1], P[vy0:vy1, vx0:vx1]
        if insignia:
            buenos = []
            originales = fr[:, vy0:vy1, vx0:vx1].copy()
        elif vent:
            # la línea aún no está en el primer fotograma: se mide cuánto se ve en cada uno
            Base = B[vy0:vy1, vx0:vx1]
            FBv = Fv - Base
            total = max(float(np.abs(FBv).mean()), 1e-6)
            ve = [float(np.abs(fr[k][vy0:vy1, vx0:vx1].astype(np.float32) - Base).mean()) / total
                  for k in range(len(fr))]
            primero = next((k for k in range(len(fr)) if ve[k] > 0.5), len(fr))
            k_aus = max([k for k in range(primero) if ve[k] < 0.05] or [-1])
        for k in range(len(fr)):
            f = fr[k].astype(np.float32)
            if vent and not insignia and not estatico:
                if k <= k_aus:
                    continue
                gv = f[vy0:vy1, vx0:vx1] - Base
                distinto = (np.abs(gv - FBv).max(-1) > 40).mean()
                if distinto > 0.002:  # aún está contando o entrando
                    a = float(np.clip((gv * FBv).sum() / max((FBv * FBv).sum(), 1e-6), 0, 1))
                    out = a * Pv + (1 - a) * Base
                    fr[k][vy0:vy1, vx0:vx1] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
                    continue
            if estatico:
                s, a = 0, 1.0
            else:
                g = (f[ty0:ty1, tx0:tx1] - Bt) * np.sqrt(peso)
                aa = np.clip((g[None] * D).sum(axis=(1, 2, 3)) / np.maximum(DD, 1e-6), 0, 1)
                res = ((g[None] - aa[:, None, None, None] * D) ** 2).sum(axis=(1, 2, 3))
                i = int(np.argmin(res))
                s, a = desp[i], float(aa[i])
                # si no encaja (la tarjeta aún entra difuminada o la insignia está
                # creciendo), se deja ese fotograma como estaba
                if res[i] > 0.12 * (g * g).sum():
                    continue
                if insignia and a > 0.5:
                    buenos.append(k)
            if a < 0.02:
                continue
            nuevo = a * P[ry0 - s:ry1 - s, rx0:rx1] + (1 - a) * B[ry0:ry1, rx0:rx1]
            # solo donde había algo que cambiar (deja intacto el fondo que se mueve)
            viejo = a * F[ry0 - s:ry1 - s, rx0:rx1] + (1 - a) * B[ry0:ry1, rx0:rx1]
            cambio = np.abs(P[ry0 - s:ry1 - s, rx0:rx1] - F[ry0 - s:ry1 - s, rx0:rx1]).max(-1) > 0
            zona = f[ry0:ry1, rx0:rx1]
            # donde el número cuenta hacia arriba, el fotograma no coincide con el final:
            # se sustituye toda la caja; si coincide, solo se suma el cambio
            fuera = np.abs(zona - viejo).max(-1) > 40
            out = np.where((cambio | fuera)[..., None], nuevo, zona)
            fr[k][ry0:ry1, rx0:rx1] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
        if insignia and buenos:
            # mientras la insignia aparece creciendo se ve el número viejo: esos pocos
            # fotogramas se quedan sin insignia y sale ya entera un instante después
            # la insignia es de color vivo; la tarjeta y el fondo, no
            def se_ve(z):
                z = z.astype(np.int16)
                return ((z.max(-1) - z.min(-1)) > 60).mean()
            k = min(buenos) - 1
            while k > 0 and se_ve(originales[k]) > 0.005:
                k -= 1
            for j in range(k + 1, min(buenos)):
                fr[j][vy0:vy1, vx0:vx1] = originales[k]
    escribir_video(fr, destino)


# ── principal ─────────────────────────────────────────────────────────────
def main():
    args = sys.argv[1:]
    todas = "--todas" in args
    prueba = args[args.index("--prueba") + 1] if "--prueba" in args else None
    spec = json.load(open(CAMBIOS, encoding="utf-8"))
    vals = valores()
    hechos = []
    for archivo, d in spec["diapositivas"].items():
        cliente = d["cliente"]
        v = vals.get(cliente, {})
        try:
            textos = [c["texto"].format(**v) for c in d["cambios"]]
        except KeyError as e:
            print(f"⚠ {archivo}: falta la cifra {e} de {cliente}, la dejo como está.")
            continue
        firma = "|".join(textos)
        if not todas and not prueba and d.get("hecho") == firma:
            continue
        base = os.path.splitext(archivo)[0]
        for ext in (".jpg", ".mp4"):
            src = os.path.join(ORIG, base + ext)
            if not os.path.exists(src):
                continue
            dst = os.path.join(prueba, base.replace("/", "_") + ext) if prueba \
                else os.path.join(RAIZ, "web", "casos", base + ext)
            if ext == ".jpg":
                img = np.asarray(Image.open(src).convert("RGB"))
                Image.fromarray(parchear(img, d["cambios"], v)).save(dst, quality=90, optimize=True, progressive=True)
            else:
                parchear_video(src, dst, d["cambios"], v)
        if not prueba:
            d["hecho"] = firma
        hechos.append(f"{archivo}: " + ", ".join(textos))
    if not prueba:
        with open(CAMBIOS, "w", encoding="utf-8") as fh:
            json.dump(spec, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
    for h in hechos:
        print("✔ diapositiva " + h)
    if not hechos:
        print("Diapositivas: nada que cambiar.")


if __name__ == "__main__":
    main()
