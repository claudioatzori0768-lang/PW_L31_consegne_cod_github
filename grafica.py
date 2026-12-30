"""Disegno dei grafi e dei diagrammi di costo in formato SVG."""
from html import escape
from math import cos, hypot, pi, radians

COL = {"A": "#1f5f99", "B": "#c8571b"}
COL_GIRI = {"A": ["#1f5f99"], "B": ["#c8571b", "#6b4aa0"]}
TESTO, GRIGIO = "#22303c", "#6b7780"
FONT = 'font-family="Segoe UI, Arial, sans-serif"'


def euro(x, dec=2):
    """Numero in formato italiano: 1.234,56."""
    return f"{x:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _posizioni(nodi, w, h, mx=80, my=58):
    lat0 = sum(n["lat"] for n in nodi) / len(nodi)
    xs = [n["lon"] * cos(radians(lat0)) for n in nodi]
    ys = [-n["lat"] for n in nodi]
    k = min((w - 2 * mx) / (max(xs) - min(xs)), (h - 2 * my) / (max(ys) - min(ys)))
    return [(mx + (x - min(xs)) * k, my + (y - min(ys)) * k) for x, y in zip(xs, ys)]


def _testo(x, y, t, size=13, col=TESTO, anchor="middle", peso="400", alone=False):
    bordo = ' stroke="#fff" stroke-width="4" paint-order="stroke"' if alone else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{col}" '
            f'text-anchor="{anchor}" font-weight="{peso}" {FONT}{bordo}>{escape(t)}</text>')


def _nodi(nodi, pos):
    out = []
    for i, (n, (x, y)) in enumerate(zip(nodi, pos)):
        if i == 0:
            out.append(f'<rect x="{x-13:.1f}" y="{y-13:.1f}" width="26" height="26" rx="4" fill="{TESTO}"/>')
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" fill="#fff" stroke="{TESTO}" stroke-width="2"/>')
        out.append(_testo(x, y + 4.5, str(i), 13, "#fff" if i == 0 else TESTO, peso="700"))
        # l'etichetta va sotto, tranne per i nodi che hanno archi in basso
        dy = -21 if n["nome"] in ("Sondrio", "Chiesa in Valmalenco", "Ponte in Valtellina") else 30
        dx, anc = (0, "middle")
        if n["nome"] == "Sondrio":
            dx, dy, anc = 10, -22, "start"
        out.append(_testo(x + dx, y + dy, n["nome"], 13, peso="600", anchor=anc, alone=True))
        if i:
            out.append(_testo(x + dx, y + dy + (15 if dy > 0 else -15),
                              f'{n["domanda_kg"]} kg', 11.5, GRIGIO, anc, alone=True))
    return out


def grafo_completo(dati, w=760, h=440):
    nodi, d = dati["nodi"], dati["distanze_m"]
    pos = _posizioni(nodi, w, h)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" '
           f'aria-label="Grafo completo dell\'istanza">']
    n = len(nodi)
    for i in range(n):
        for j in range(i + 1, n):
            (x1, y1), (x2, y2) = pos[i], pos[j]
            forte = i == 0
            out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                       f'stroke="{"#5f7f95" if forte else "#c9d1d7"}" stroke-width="{2 if forte else 1.3}"/>')
    for j in range(1, n):
        (x1, y1), (x2, y2) = pos[0], pos[j]
        t = 0.42 if j == 5 else 0.55
        km = (d[0][j] + d[j][0]) / 2000
        out.append(_testo(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t + (14 if j == 5 else -4),
                          euro(km, 1), 12, "#38586d", peso="600", alone=True))
    return "\n".join(out + _nodi(nodi, pos) + ["</svg>"])


def grafo_soluzione(dati, sol, chiave, w=760, h=440):
    nodi, d = dati["nodi"], dati["distanze_m"]
    pos = _posizioni(nodi, w, h)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" '
           f'aria-label="Percorso ottimo scenario {chiave}">', "<defs>"]
    for k, c in enumerate(COL_GIRI[chiave]):
        out.append(f'<marker id="f{chiave}{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" '
                   f'markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>')
    out.append("</defs>")
    etichette = []
    for k, giro in enumerate(sol.percorsi):
        c = COL_GIRI[chiave][k]
        tappe = (0, *giro, 0)
        for a, b in zip(tappe, tappe[1:]):
            (x1, y1), (x2, y2) = pos[a], pos[b]
            lung = hypot(x2 - x1, y2 - y1)
            ux, uy = (x2 - x1) / lung, (y2 - y1) / lung
            curva = max(18, lung * 0.16)
            cx, cy = (x1 + x2) / 2 + uy * curva, (y1 + y2) / 2 - ux * curva
            # accorcia l'arco per fermarsi al bordo dei nodi
            l1, l2 = hypot(cx - x1, cy - y1), hypot(cx - x2, cy - y2)
            sx, sy = x1 + (cx - x1) / l1 * 15, y1 + (cy - y1) / l1 * 15
            ex, ey = x2 + (cx - x2) / l2 * 16, y2 + (cy - y2) / l2 * 16
            out.append(f'<path d="M{sx:.1f} {sy:.1f}Q{cx:.1f} {cy:.1f} {ex:.1f} {ey:.1f}" fill="none" '
                       f'stroke="{c}" stroke-width="3" marker-end="url(#f{chiave}{k})"/>')
            mx, my = 0.25 * x1 + 0.5 * cx + 0.25 * x2, 0.25 * y1 + 0.5 * cy + 0.25 * y2
            etichette.append(_testo(mx, my + 4, euro(d[a][b] / 1000, 1), 12, c, peso="700", alone=True))
    if chiave == "B":
        for k, giro in enumerate(sol.percorsi):
            y = 24 + 20 * k
            etichette.append(f'<rect x="{w-250}" y="{y-9}" width="22" height="5" fill="{COL_GIRI["B"][k]}"/>')
            etichette.append(_testo(w - 220, y, f"Furgone {k+1}: {sol.carichi[k]} kg su 900", 12.5, anchor="start"))
    return "\n".join(out + etichette + _nodi(nodi, pos) + ["</svg>"])


def _passo(ampiezza, n=5):
    grezzo = ampiezza / n
    base = 10 ** len(str(int(grezzo))) / 10 if grezzo >= 1 else 0.1
    for m in (1, 2, 2.5, 5, 10):
        if base * m >= grezzo:
            return base * m
    return base * 10


def diagramma(x0, x1, funz_a, funz_b, titolo_x, base=None, pari=None,
              dec=0, w=480, h=300, etichetta_base="valore base"):
    """Due rette di costo al variare di un prezzo, con punto di pareggio."""
    l, r, t, b = 58, 92, 24, 50
    vals = [f(x) for f in (funz_a, funz_b) for x in (x0, x1)]
    py = _passo(max(vals) - min(vals))
    y0, y1 = (min(vals) // py) * py, (max(vals) // py + 1) * py
    X = lambda v: l + (v - x0) / (x1 - x0) * (w - l - r)
    Y = lambda v: h - b - (v - y0) / (y1 - y0) * (h - t - b)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" '
           f'aria-label="Costo giornaliero al variare di: {escape(titolo_x)}">']
    v = y0
    while v <= y1 + 1e-9:
        out.append(f'<line x1="{l}" x2="{w-r}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e3e8eb"/>')
        out.append(_testo(l - 8, Y(v) + 4, euro(v, 0), 12, GRIGIO, "end"))
        v += py
    for k in range(6):
        v = x0 + (x1 - x0) * k / 5
        out.append(_testo(X(v), h - b + 18, euro(v, dec), 12, GRIGIO))
    out.append(_testo((l + w - r) / 2, h - 10, titolo_x, 12.5))
    out.append(_testo(l - 8, 13, "€/giorno", 12, GRIGIO, "start"))
    if base is not None:
        out.append(f'<line x1="{X(base):.1f}" x2="{X(base):.1f}" y1="{t}" y2="{h-b}" stroke="{GRIGIO}" stroke-dasharray="4 4"/>')
        out.append(_testo(X(base) + 5, h - b - 7, etichetta_base, 11.5, GRIGIO, "start", alone=True))
    fine = {k: Y(f(x1)) + 4 for k, f in (("A", funz_a), ("B", funz_b))}
    if abs(fine["A"] - fine["B"]) < 16:
        alto, basso = sorted(fine, key=fine.get)
        m = sum(fine.values()) / 2
        fine[alto], fine[basso] = m - 8, m + 8
    for k, f, nome in (("A", funz_a, "1 autocarro"), ("B", funz_b, "2 furgoni")):
        out.append(f'<line x1="{X(x0):.1f}" y1="{Y(f(x0)):.1f}" x2="{X(x1):.1f}" y2="{Y(f(x1)):.1f}" stroke="{COL[k]}" stroke-width="3"/>')
        out.append(_testo(w - r + 7, fine[k], nome, 12.5, COL[k], "start", "700"))
    if pari is not None and x0 < pari < x1:
        out.append(f'<circle cx="{X(pari):.1f}" cy="{Y(funz_a(pari)):.1f}" r="6" fill="#fff" stroke="{TESTO}" stroke-width="2.5"/>')
        out.append(_testo(X(pari), Y(funz_a(pari)) - 14, f"pareggio {euro(pari, 2)}", 12.5, peso="700", alone=True))
    return "\n".join(out + ["</svg>"])


def mappa_noleggi(extra, base_a, base_b, w=620, h=360):
    """Regioni di convenienza: tariffa autocarro (x) contro tariffa furgone (y)."""
    xa, xb, ya, yb = 100, 400, 40, 200
    l, r, t, b = 58, 20, 24, 50
    X = lambda v: l + (v - xa) / (xb - xa) * (w - l - r)
    Y = lambda v: h - b - (v - ya) / (yb - ya) * (h - t - b)
    retta = lambda x: (x + extra) / 2
    xt = 2 * yb - extra                      # ascissa in cui la retta tocca il bordo alto
    p1, p2 = (X(xa), Y(retta(xa))), (X(min(xb, xt)), Y(retta(min(xb, xt))))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" '
           f'aria-label="Regioni di convenienza al variare delle due tariffe di noleggio">',
           f'<rect x="{l}" y="{t}" width="{w-l-r}" height="{h-t-b}" fill="#dfeaf4"/>',
           f'<path d="M{p1[0]:.1f} {p1[1]:.1f}L{p2[0]:.1f} {p2[1]:.1f}L{X(xb):.1f} {Y(yb):.1f}L{X(xb):.1f} {Y(ya):.1f}L{X(xa):.1f} {Y(ya):.1f}z" fill="#f9e3d6"/>',
           f'<line x1="{p1[0]:.1f}" y1="{p1[1]:.1f}" x2="{p2[0]:.1f}" y2="{p2[1]:.1f}" stroke="{TESTO}" stroke-width="2"/>']
    for v in range(xa, xb + 1, 50):
        out.append(_testo(X(v), h - b + 18, str(v), 12, GRIGIO))
    for v in range(ya, yb + 1, 40):
        out.append(_testo(l - 8, Y(v) + 4, str(v), 12, GRIGIO, "end"))
    out += [_testo((l + w - r) / 2, h - 10, "Noleggio dell'autocarro (€/giorno)", 12.5),
            _testo(2, 13, "Noleggio di ciascun furgone (€/giorno)", 12, GRIGIO, "start"),
            _testo(X(165), Y(172), "conviene 1 autocarro", 14, COL["A"], peso="700"),
            _testo(X(325), Y(80), "convengono 2 furgoni", 14, COL["B"], peso="700"),
            f'<circle cx="{X(base_a):.1f}" cy="{Y(base_b):.1f}" r="6" fill="{TESTO}"/>',
            _testo(X(base_a) - 10, Y(base_b) - 9, "caso base", 12.5, anchor="end", peso="600"), "</svg>"]
    return "\n".join(out)
