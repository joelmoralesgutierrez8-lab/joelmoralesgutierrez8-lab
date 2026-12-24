"""Dibuja el año de contribuciones de GitHub con el burro recorriéndolo y comiéndoselas.

Uso: python3 contribuciones.py usuario carpeta_salida            (pide los datos con GITHUB_TOKEN)
     python3 contribuciones.py usuario carpeta_salida datos.json  (lee {"AAAA-MM-DD": [cuántas, nivel 0 a 4]})
Solo usa la biblioteca estándar de Python.
"""
import json, os, random, sys, urllib.request
from datetime import date, timedelta
from burro import TEMAS, dibujo

PASO, LADO, X0, Y0 = 22, 18, 19, 60      # celda con espacio, celda, origen de la cuadrícula
W, H = 1200, 262
U = 3                                    # tamaño de un pixel del burro
BOCA = (28.5 * U, 14.5 * U)              # punto del hocico que cae sobre la celda
VEL = 7                                  # celdas por segundo
MESES = "ene feb mar abr may jun jul ago sep oct nov dic".split()
NIVELES = {"claro": ["#ECECEA", "#BFD0FA", "#7E9DF2", "#4169E6", "#1D4ED8"],
           "oscuro": ["#1C2027", "#233E78", "#3A60B0", "#6590E6", "#8DB4FF"]}


def pide(usuario):
    consulta = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{
      contributionDays{date contributionCount contributionLevel}}}}}}"""
    r = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": consulta, "variables": {"u": usuario}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(r, timeout=30))
    if d.get("errors"): sys.exit(str(d["errors"]))
    orden = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    semanas = d["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {x["date"]: [x["contributionCount"], orden.index(x["contributionLevel"])]
            for s in semanas for x in s["contributionDays"]}


def celdas(datos):
    """(columna, renglón) -> (fecha, cuántas, nivel). Cada columna es una semana que empieza en domingo."""
    dias = sorted(date.fromisoformat(f) for f in datos)
    ini = dias[0] - timedelta(days=(dias[0].weekday() + 1) % 7)
    return {((d - ini).days // 7, (d - ini).days % 7): (d, *datos[d.isoformat()]) for d in dias}


def ruta(g):
    """Esquinas del recorrido y momento (en celdas andadas) en que se come cada contribución."""
    azar = random.Random(7)
    metas = {}
    for (c, r), (_, n, _) in g.items():
        if n: metas.setdefault(c, []).append(r)
    ancho = max(c for c, _ in g) + 1
    pts, andado, come = [(-3, 3, 0)], 0, {}

    def ve(c, r):
        nonlocal andado
        c0, r0, _ = pts[-1]
        if (c, r) != (c0, r0):
            andado += abs(c - c0) + abs(r - r0); pts.append((c, r, andado))

    for c in range(ancho):
        r = pts[-1][1]
        if c in metas:
            f = sorted(metas[c])
            if abs(r - f[-1]) < abs(r - f[0]): f.reverse()
            ve(c, r)
            for x in f: ve(c, x); come[(c, x)] = andado
        elif c % 7 == 4 and not any(k in metas for k in range(c - 1, c + 4)):
            ve(c, r); ve(c, azar.choice([k for k in range(7) if abs(k - r) > 1]))   # vueltas entre huecos
    ve(ancho + 4, pts[-1][1])
    return pts, come, andado


def svg(tema, usuario, datos, t=None):
    """t=None da la versión animada; un número da el cuadro fijo de ese segundo."""
    c, niv = TEMAS[tema], NIVELES[tema]
    g = celdas(datos); pts, come, largo = ruta(g)
    dur, total = largo / VEL, sum(v[1] for v in g.values())
    pct = lambda a: f"{a / largo * 100:.3f}".rstrip("0").rstrip(".")
    pos = lambda k, r: (X0 + k * PASO, Y0 + r * PASO)
    lugar = lambda k, r: (pos(k, r)[0] + LADO / 2 - BOCA[0], pos(k, r)[1] + LADO / 2 - BOCA[1])
    cuadro = lambda k, r: "M{} {}h{L}v{L}h-{L}z".format(*pos(k, r), L=LADO)

    # la regla general va primero: cada elemento solo cambia después el nombre de su animación
    css, fondo, comida, avisos, meses = [f".z,.r{{animation:{dur:.2f}s linear infinite}}"] * (t is None), "".join(cuadro(*k) for k in g), "", "", ""
    visto = None
    for (k, r), (d, *_ ) in sorted(g.items()):
        if r == 0 and d.month != visto:
            if visto is not None and k < 52: meses += f'<text x="{pos(k,0)[0]}" y="20">{MESES[d.month-1]}</text>'
            visto = d.month
    cuadros, cuerpo, niveles = dibujo(tema, U)

    orden, suma, cargas = sorted(come, key=come.get), 0, []
    for k in orden:
        suma += g[k][1]
        while len(cargas) < 4 and suma >= total * (len(cargas) + 1) / 4: cargas.append(come[k])
    for i, k in enumerate(orden):
        a, (_, n, nivel) = come[k], g[k]
        x, y = pos(*k); fin = a + 0.9 * VEL
        aviso = f'x="{x + LADO + 6}" y="{y - 14}"' if x < W - 80 else f'x="{x + LADO}" y="{y - 14}" text-anchor="end"'
        if t is None:
            css.append(f"@keyframes e{i}{{0%,{pct(a)}%{{visibility:visible}}{pct(a + .02)}%,to{{visibility:hidden}}}}.e{i}{{animation-name:e{i}}}")
            css.append(f"@keyframes a{i}{{0%,{pct(a)}%{{opacity:0;transform:translateY(0)}}{pct(a + .3)}%{{opacity:1}}{pct(a + (fin - a) * .6)}%{{opacity:1}}{pct(min(fin, largo))}%,to{{opacity:0;transform:translateY(-16px)}}}}.a{i}{{animation-name:a{i}}}")
            comida += f'<path class="z e{i}" fill="{niv[max(nivel, 1)]}" d="{cuadro(*k)}"/>'
            avisos += f'<text class="z a{i}" opacity="0" {aviso}>+{n}</text>'
        else:
            s = t % dur * VEL
            if s <= a: comida += f'<path fill="{niv[max(nivel, 1)]}" d="{cuadro(*k)}"/>'
            elif s < fin: avisos += f'<text {aviso} transform="translate(0 {-16*(s-a)/(fin-a):.1f})">+{n}</text>'

    if t is None:
        css.append("@keyframes ruta{" + "".join(
            f"{pct(a)}%{{transform:translate({lugar(k, r)[0]:g}px,{lugar(k, r)[1]:g}px)}}" for k, r, a in pts) + "}")
        css.append(f""".r{{animation-name:ruta}}
@keyframes pata{{0%,24.99%{{visibility:visible}}25%,to{{visibility:hidden}}}}
@keyframes trote{{0%,49.99%{{transform:translateY(0)}}50%,to{{transform:translateY({U}px)}}}}
.p{{visibility:hidden;animation:pata .48s linear infinite}}.p1{{animation-delay:-.36s}}.p2{{animation-delay:-.24s}}.p3{{animation-delay:-.12s}}
.b{{animation:trote .24s linear infinite}}""")
        for k, a in enumerate(cargas):
            css.append(f"@keyframes c{k}{{0%,{pct(a)}%{{visibility:hidden}}{pct(a + .02)}%,to{{visibility:visible}}}}.c{k}{{animation-name:c{k}}}")
        quieto = lugar(20, 3)
        css.append(f"@media (prefers-reduced-motion:reduce){{.z,.r,.p,.b{{animation:none}}.p0{{visibility:visible}}text.z{{opacity:0}}.r{{transform:translate({quieto[0]:g}px,{quieto[1]:g}px)}}}}")
        piernas = "".join(f'<g class="p p{i}">{q}</g>' for i, q in enumerate(cuadros))
        carga = "".join(f'<path class="z c{k}" fill="{c["azul"]}" d="{niveles[k]}"/>' for k in range(len(cargas)))
        mueve, trota = f' transform="translate({quieto[0]:g} {quieto[1]:g})"', ""
    else:
        s = t % dur * VEL
        for (k0, r0, a0), (k1, r1, a1) in zip(pts, pts[1:]):
            if a0 <= s <= a1: f = (s - a0) / (a1 - a0); q = lugar(k0 + (k1 - k0) * f, r0 + (r1 - r0) * f)
        mueve = f' transform="translate({q[0]:.1f} {q[1]:.1f})"'
        trota = f' transform="translate(0 {U if t % .24 >= .12 else 0})"'
        piernas = cuadros[int(t / .12) % 4]
        carga = "".join(f'<path fill="{c["azul"]}" d="{niveles[k]}"/>' for k, a in enumerate(cargas) if s > a)

    nl = "\n"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">Contribuciones de {usuario} en el último año: {total}</title><desc id="d">Un burro en pixel art recorre la cuadrícula del año y se come cada día con contribuciones. Con cada una se carga la batería que lleva en el lomo.</desc>
<style>text{{font:600 18px -apple-system,"Segoe UI",Helvetica,Arial,sans-serif}}{nl.join(css)}</style>
<g fill="{c['texto2']}">{meses}</g>
<path fill="{niv[0]}" d="{fondo}"/>
{comida}
<g{mueve} class="r" shape-rendering="crispEdges">{piernas}<g class="b"{trota}>{cuerpo}{carga}</g></g>
<g fill="{c['azul']}">{avisos}</g>
</svg>
"""


if __name__ == "__main__":
    usuario, salida = sys.argv[1:3]
    datos = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else pide(usuario)
    for tema in TEMAS:
        with open(f"{salida}/contribuciones-{tema}.svg", "w") as f: f.write(svg(tema, usuario, datos))
