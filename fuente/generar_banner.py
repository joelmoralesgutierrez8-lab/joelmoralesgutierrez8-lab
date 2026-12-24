"""Genera los banners del README de perfil (claro y oscuro).

Uso: python3 generar_banner.py focos.json Inter.ttf carpeta_salida
Las barras son los focos de calor detectados por mes en México, 2001 a 2025 (repo burros).
"""
import json, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from burro import TEMAS, dibujo, rejilla, trazo

U = 6                      # tamaño de un pixel del dibujo
W, H, SUELO = 1200, 384, 306
MES, VEL = 18, 60          # ancho de un mes y velocidad (px por segundo)
BX, BURRO_Y = 103, 21       # posición del burro, en pixeles del dibujo
SX, HAZ = 968, (968, 1130) # satélite y franja que está midiendo

SATELITE = """
.........K.........
.........K.........
PPPPPP..KKK..PPPPPP
P.PP.P.KKKKK.P.PP.P
PPPPPPKKKKKKKPPPPPP
P.PP.P.KKKKK.P.PP.P
PPPPPP..KKK..PPPPPP
........KKK........
.......KK.KK.......
""".strip().split("\n")



class Letra:
    def __init__(self, ruta, peso):
        f = TTFont(ruta)
        ejes = {a.axisTag: a.defaultValue for a in f["fvar"].axes}; ejes["wght"] = peso
        self.f = instantiateVariableFont(f, ejes)
        self.gs, self.cm, self.em = self.f.getGlyphSet(), self.f.getBestCmap(), self.f["head"].unitsPerEm

    def path(self, texto, x, y, px, aire=0):
        k, d = px / self.em, []
        for ch in texto:
            n = self.cm[ord(ch)]
            p = SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
            self.gs[n].draw(TransformPen(p, (k, 0, 0, -k, x, y)))
            d.append(p.getCommands()); x += self.gs[n].width * k + aire
        return "".join(d), x


def svg(tema, focos, negra, media, t=None):
    """t=None da la versión animada; un número da el cuadro fijo de ese segundo."""
    c = TEMAS[tema]
    n = len(focos); ancho = n * MES; dur = ancho / VEL
    vueltas = n + W // MES + 2
    tope = max(focos)
    INI = 32.6                                          # segundo en el que arranca la escena

    barras = "".join(
        f"M{i*MES} {SUELO}v-{h}h{MES-3}v{h}z" for i in range(vueltas)
        for h in [max(U, round(focos[i % n] / tope * 23) * U)])
    anios = "".join(negra.path(str(2001 + i // 12 % (n // 12)), i * MES, SUELO + 54, 38, -.5)[0]
                    for i in range(0, vueltas, 12))
    nombre, _ = negra.path("Joel Morales Gutiérrez", 0, 74, 76, -2.2)
    linea, _ = media.path("Ciencia de datos en el IPN, Puebla", 3, 128, 37, -.4)

    cuadros, cuerpo, niveles = dibujo(tema)

    sat = rejilla(SATELITE)
    satelite = (f'<path fill="{c["tinta"]}" d="{trazo([p for p in sat if sat[p]=="K"])}"/>'
                f'<path fill="{c["panel"]}" d="{trazo([p for p in sat if sat[p]=="P"])}"/>')
    a0, a1 = HAZ; cx = (a0 + a1) // 2 // U
    haz = []
    for y in range(15, 51):
        medio = 2 + (y - 15) * 11.5 / 35
        haz += [(x, y) for x in range(int(cx - medio), int(cx + medio) + 1) if (x + y) % 2 == 0 and y % 2 == 0]

    ciclo = 0.8
    if t is None:
        css = f"""
@keyframes camina{{to{{transform:translateX(-{ancho}px)}}}}
@keyframes cuadro{{0%,24.99%{{visibility:visible}}25%,to{{visibility:hidden}}}}
@keyframes paso{{0%,49.99%{{transform:translateY(0)}}50%,to{{transform:translateY({U//2}px)}}}}
@keyframes flota{{0%,49.99%{{transform:translateY(0)}}50%,to{{transform:translateY({U}px)}}}}
.m{{animation:camina {dur:g}s linear -{INI}s infinite}}
.p{{visibility:hidden;animation:cuadro {ciclo}s linear infinite}}
.p1{{animation-delay:-{ciclo*.75:g}s}}.p2{{animation-delay:-{ciclo*.5:g}s}}.p3{{animation-delay:-{ciclo*.25:g}s}}
.b{{animation:paso {ciclo/2:g}s linear infinite}}
.s{{animation:flota 2.4s linear infinite}}
""" + "".join(f"@keyframes c{k}{{0%,{k*20+9.99:g}%{{visibility:hidden}}{k*20+10}%,to{{visibility:visible}}}}.c{k}{{animation:c{k} 3.6s linear infinite}}\n" for k in range(4)) + f"""@media (prefers-reduced-motion:reduce){{.m,.p,.b,.s,.c0,.c1,.c2,.c3{{animation:none}}.m{{transform:translateX(-{INI*VEL:g}px)}}.p0{{visibility:visible}}}}
"""
        mueve = lambda s: f'<g class="m">{s}</g>'
        piernas = "".join(f'<g class="p p{i}">{q}</g>' for i, q in enumerate(cuadros))
        celdas = "".join(f'<path class="c{k}" fill="{c["azul"]}" d="{d}"/>' for k, d in enumerate(niveles))
        dy = ds = ""
    else:
        css = ""
        off = ((t + INI) * VEL) % ancho
        mueve = lambda s: f'<g transform="translate({-off:.2f} 0)">{s}</g>'
        piernas = cuadros[int(t / ciclo * 4) % 4]
        nivel = sum(((t % 3.6) / 3.6 * 100) >= k * 20 + 10 for k in range(4))
        celdas = "".join(f'<path fill="{c["azul"]}" d="{d}"/>' for d in niveles[:nivel])
        dy = f' transform="translate(0 {U//2 if (t % (ciclo/2)) >= ciclo/4 else 0})"'
        ds = f' transform="translate(0 {U if (t % 2.4) >= 1.2 else 0})"'

    alt = "Joel Morales Gutiérrez, Ciencia de datos en el IPN, Puebla"
    desc = ("Un burro en pixel art camina con una batería en el lomo sobre los focos de calor "
            "que hubo cada mes en México de 2001 a 2025, mientras un satélite los mide.")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">{alt}</title><desc id="d">{desc}</desc>
<style>{css}</style>
<defs><clipPath id="medido"><path d="M0 0H{a0}V{H}H0z"/></clipPath><clipPath id="midiendo"><path d="M{a0} 0H{a1}V{H}H{a0}z"/></clipPath><clipPath id="porver"><path d="M{a1} 0H{W}V{H}H{a1}z"/></clipPath></defs>
<path fill="{c['tinta']}" d="{nombre}"/>
<path fill="{c['texto2']}" d="{linea}"/>
<g clip-path="url(#medido)">{mueve(f'<path fill="{c["medido"]}" d="{barras}"/>')}</g>
<g clip-path="url(#porver)">{mueve(f'<path fill="{c["porver"]}" d="{barras}"/>')}</g>
<path fill="{c['haz']}" opacity=".45" d="{trazo(haz)}" shape-rendering="crispEdges"/>
<g clip-path="url(#midiendo)">{mueve(f'<path fill="{c["azul"]}" d="{barras}"/>')}</g>
<path fill="{c['suelo']}" d="M0 {SUELO}H{W}V{H}H0z"/>
{mueve(f'<path fill="{c["anio"]}" d="{anios}"/>')}
<g transform="translate({(cx*U)-57+3} 24)" shape-rendering="crispEdges"><g class="s"{ds}>{satelite}</g></g>
<g transform="translate({BX*U} {BURRO_Y*U})" shape-rendering="crispEdges">{piernas}<g class="b"{dy}>{cuerpo}{celdas}</g></g>
</svg>
"""


if __name__ == "__main__":
    datos, fuente, salida = sys.argv[1:4]
    focos = json.load(open(datos))[0]["v"][:300]        # México, enero de 2001 a diciembre de 2025
    negra, media = Letra(fuente, 800), Letra(fuente, 500)
    if len(sys.argv) > 4:                               # cuadros fijos para la vista previa
        for tema in TEMAS:
            for i in range(int(sys.argv[4])):
                open(f"{salida}/{tema}-{i:03d}.svg", "w").write(svg(tema, focos, negra, media, i / 10))
    else:
        for tema in TEMAS:
            open(f"{salida}/banner-{tema}.svg", "w").write(svg(tema, focos, negra, media))
