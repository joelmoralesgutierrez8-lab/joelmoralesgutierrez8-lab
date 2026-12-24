"""El burro en pixel art y los colores. Lo usan el banner y el recorrido de contribuciones."""

TEMAS = {
    "claro":  dict(tinta="#1C1C1E", texto2="#5F6064", suelo="#1C1C1E", anio="#FFFFFF", medido="#1C1C1E",
                   porver="#DCDCDA", azul="#1D4ED8", haz="#1D4ED8", contorno="#1C1C1E", cuerpo="#FFFFFF",
                   sombra="#B4B5BA", hocico="#C9CACE", panel="#1D4ED8"),
    "oscuro": dict(tinta="#F7F7F5", texto2="#B4B5BA", suelo="#36373C", anio="#FFFFFF", medido="#5F6064",
                   porver="#26282D", azul="#8DB4FF", haz="#8DB4FF", contorno="#0D1117", cuerpo="#F7F7F5",
                   sombra="#A3A4AA", hocico="#C9CACE", panel="#8DB4FF"),
}

CUERPO = """
..................WW...WW.......
.................WWW..WWW.......
.................WII..WII.......
.................WII..WII.......
.................WII..WII.......
.................WIIW.WII.......
..................WIW.WIW.......
..................WWWWWWW.......
.................HWWWWWWWW......
................HHWWWWWEWWW.....
................HHWWWWWEWWWW....
...............HHWWWWWWWWWWMM...
...............HHWWWWWWWWWMMMM..
..............HHWWWWWWWWWWMMNMM.
......WWWWWWWWHHWWWWWW..WMMMMMM.
....WWWWWWWWWWWWWWWWWW....MMMM..
...HWWWWWWWWWWWWWWWWWW..........
...H.WWWWWWWWWWWWWWWWW..........
...H.WWWWWWWWWWWWWWWW...........
..HH.WWWWWWWWWWWWWWWW...........
..HH.WWWWWWWWWWWWWWWS...........
..HH.SWWWWWWWWWWWWWS............
""".strip("\n").split("\n")


def patas(f):
    """Celdas de las cuatro patas en el cuadro f (0 a 3)."""
    paso = [(2, 0), (0, 0), (-2, 0), (0, 1)]           # tres apoyos y un regreso levantado
    g = {}
    for x0, fase, c in ((8, 2, "S"), (15, 1, "S"), (7, 0, "W"), (16, 3, "W")):
        dx, sube = paso[(f + fase) % 4]
        for i in range(8 - sube):
            x = x0 + (dx if i > 3 else dx // 2 if i > 1 else 0)
            for k in (0, 1):
                g[(x + k, 22 + i)] = "H" if i == 7 - sube else c
    return g


def rejilla(filas):
    return {(x, y): c for y, r in enumerate(filas) for x, c in enumerate(r) if c != "."}


def contorno(g):
    return {(x + a, y + b) for x, y in g for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))} - set(g)


def trazo(celdas, U=6):
    """Une celdas por renglón en un solo path."""
    out, cs = [], sorted(celdas, key=lambda c: (c[1], c[0]))
    i = 0
    while i < len(cs):
        x, y = cs[i]; n = 1
        while i + n < len(cs) and cs[i + n] == (x + n, y): n += 1
        out.append(f"M{x*U} {y*U}h{n*U}v{U}h-{n*U}z"); i += n
    return "".join(out)


def capas(g, col, U=6):
    s = f'<path fill="{col["K"]}" d="{trazo([p for p in contorno(g) if p[1] < 30], U)}"/>'
    for c in sorted(set(g.values())):
        s += f'<path fill="{col[c]}" d="{trazo([p for p in g if g[p] == c], U)}"/>'
    return s


def dibujo(tema, U=6):
    """Devuelve los 4 cuadros de las patas, el cuerpo con la batería y sus 4 niveles de carga."""
    c = TEMAS[tema]
    col = dict(K=c["contorno"], W=c["cuerpo"], S=c["sombra"], I=c["sombra"], M=c["hocico"],
               E="#1C1C1E", N="#1C1C1E", H="#5F6064", A=c["azul"])
    cuerpo = rejilla(CUERPO)
    for y in range(14, 22): cuerpo[(9, y)] = "A"        # cincho
    caja = {(x, y) for x in range(3, 14) for y in range(7, 14)}
    pared = {p for p in caja if p[0] in (3, 13) or p[1] in (7, 13)} | {(14, 9), (14, 10), (14, 11)}
    bateria = (f'<path fill="{c["contorno"]}" d="{trazo(contorno(dict.fromkeys(caja | pared)), U)}"/>'
               f'<path fill="{c["cuerpo"]}" d="{trazo(pared, U)}"/>'
               f'<path fill="{"#0D1117" if tema == "oscuro" else "#FFFFFF"}" d="{trazo(caja - pared, U)}"/>')
    niveles = [trazo([(x, y) for x in (4 + 2*k + (k > 1), 5 + 2*k + (k > 1)) for y in range(8, 13)], U) for k in range(4)]
    return [capas(patas(f), col, U) for f in range(4)], capas(cuerpo, col, U) + bateria, niveles
