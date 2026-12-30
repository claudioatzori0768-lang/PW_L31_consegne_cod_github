"""Esegue il confronto e scrive risultati e pagina HTML.

Uso:  python main.py [dati/istanza.json]
"""
import csv
import json
import sys
from pathlib import Path

import grafica as g
from routing import carica_istanza, costo, enumera, ottima, pareggio

RADICE = Path(__file__).resolve().parent
VOCI = {"noleggio_giorno": "noleggio", "costo_km": "chilometri", "costo_ora": "autisti"}


def nomi(giro, dati):
    return " → ".join(dati["nodi"][i]["nome"] for i in (0, *giro, 0))


def risolvi(dati):
    ris = {}
    for k, scen in dati["scenari"].items():
        generate, valide = enumera(dati, scen)
        s = ottima(valide)
        ris[k] = {"scen": scen, "generate": generate, "valide": valide, "sol": s,
                  "sol_tempo": ottima(valide, "ore_guida"),
                  "sol_costo": min(valide, key=lambda x: costo(x, scen)["totale"]),
                  "costo": costo(s, scen)}
    return ris


def retta(ris, k, chiave, comune=False):
    """Costo totale dello scenario k in funzione di un prezzo o, se comune,
    di un fattore moltiplicativo del prezzo base."""
    scen, sol = ris[k]["scen"], ris[k]["sol"]
    def f(x):
        prezzo = scen[chiave] * x if comune else x
        return costo(sol, {**scen, chiave: prezzo})["totale"]
    return f


def analisi(ris):
    a, b = ris["A"], ris["B"]
    return {(ch, chi): pareggio(a["sol"], b["sol"], a["scen"], b["scen"], ch, chi)
            for ch in VOCI for chi in ("A", "B", "AB")}


def figure(dati, ris, pari):
    A, B = ris["A"], ris["B"]
    ca, cb = A["costo"]["totale"], B["costo"]["totale"]
    fisso = lambda v: (lambda x: v)
    extra = (ca - A["costo"]["noleggio"]) - (cb - B["costo"]["noleggio"])
    return {
        "grafo": g.grafo_completo(dati),
        "percorso_a": g.grafo_soluzione(dati, A["sol"], "A"),
        "percorso_b": g.grafo_soluzione(dati, B["sol"], "B"),
        "noleggio_furgone": g.diagramma(50, 200, fisso(ca), retta(ris, "B", "noleggio_giorno"),
            "Noleggio di ciascun furgone (€/giorno)", B["scen"]["noleggio_giorno"], pari["noleggio_giorno", "B"]),
        "noleggio_autocarro": g.diagramma(150, 400, retta(ris, "A", "noleggio_giorno"), fisso(cb),
            "Noleggio dell'autocarro (€/giorno)", A["scen"]["noleggio_giorno"], pari["noleggio_giorno", "A"]),
        "mappa": g.mappa_noleggi(extra, A["scen"]["noleggio_giorno"], B["scen"]["noleggio_giorno"]),
        "costo_km": g.diagramma(0.5, 3, retta(ris, "A", "costo_km", True), retta(ris, "B", "costo_km", True),
            "Moltiplicatore del costo chilometrico (1 = valore base)", 1, pari["costo_km", "AB"], 1),
        "costo_ora": g.diagramma(20, 45, retta(ris, "A", "costo_ora"), fisso(cb),
            "Costo orario dell'autista dell'autocarro (€/ora)", A["scen"]["costo_ora"], pari["costo_ora", "A"]),
    }


def scrivi_csv(dati, ris, cartella):
    cartella.mkdir(exist_ok=True)
    with open(cartella / "soluzioni.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["scenario", "percorsi", "km", "ore_guida", "ore_lavoro", "ore_max", "carichi_kg", "costo_eur"])
        for k, r in ris.items():
            for s in sorted(r["valide"], key=lambda s: s.km):
                w.writerow([k, " | ".join(nomi(p, dati) for p in s.percorsi), f"{s.km:.3f}",
                            f"{s.ore_guida:.3f}", f"{s.ore_lavoro:.3f}", f"{s.ore_max:.3f}",
                            "+".join(map(str, s.carichi)), f'{costo(s, r["scen"])["totale"]:.2f}'])


def pagina(dati, ris, fig):
    e = g.euro
    A, B = ris["A"], ris["B"]
    n = [x["nome"] for x in dati["nodi"]]
    riga = lambda celle, t="td": "<tr>" + "".join(f"<{t}>{c}</{t}>" for c in celle) + "</tr>"
    ore = lambda h: f"{int(round(h*60))//60} h {int(round(h*60))%60:02d} min"
    segna = {
        "IMPRESA": dati["impresa"],
        "NODI": "".join(riga([i, x["nome"], "deposito" if i == 0 else f'{x["domanda_kg"]} kg'])
                        for i, x in enumerate(dati["nodi"])),
        "MATRICE": riga(["da \\ a"] + n, "th") + "".join(
            f"<tr><th>{n[i]}</th>" + "".join(f"<td>{'–' if i == j else e(v/1000, 1)}</td>"
            for j, v in enumerate(r)) + "</tr>" for i, r in enumerate(dati["distanze_m"])),
        "PREZZI": "".join(riga([t, e(A["scen"][c], d), e(B["scen"][c], d)]) for t, c, d in (
            ("Portata utile per veicolo (kg)", "capacita_kg", 0), ("Noleggio per veicolo (€/giorno)", "noleggio_giorno", 0),
            ("Costo chilometrico (€/km)", "costo_km", 2), ("Costo orario dell'autista (€/ora)", "costo_ora", 0))),
        "GIRO_A": nomi(A["sol"].percorsi[0], dati),
        "GIRO_B1": nomi(B["sol"].percorsi[0], dati), "GIRO_B2": nomi(B["sol"].percorsi[1], dati),
        "CONFRONTO": "".join(riga(r) for r in (
            ("Soluzioni generate / ammissibili", f'{A["generate"]} / {len(A["valide"])}', f'{B["generate"]} / {len(B["valide"])}'),
            ("Distanza totale (km)", e(A["sol"].km, 1), e(B["sol"].km, 1)),
            ("Tempo di guida totale", ore(A["sol"].ore_guida), ore(B["sol"].ore_guida)),
            ("Ore di lavoro totali", ore(A["sol"].ore_lavoro), ore(B["sol"].ore_lavoro)),
            ("Durata del turno più lungo", ore(A["sol"].ore_max), ore(B["sol"].ore_max)),
            ("Noleggio (€)", e(A["costo"]["noleggio"]), e(B["costo"]["noleggio"])),
            ("Costo chilometrico (€)", e(A["costo"]["chilometri"]), e(B["costo"]["chilometri"])),
            ("Autisti (€)", e(A["costo"]["autisti"]), e(B["costo"]["autisti"])),
            ("<strong>Costo giornaliero (€)</strong>", f'<strong>{e(A["costo"]["totale"])}</strong>', f'<strong>{e(B["costo"]["totale"])}</strong>'))),
        "DATI_JS": json.dumps({k: {"veicoli": r["scen"]["veicoli"], "km": r["sol"].km, "ore": r["sol"].ore_lavoro,
            "noleggio": r["scen"]["noleggio_giorno"], "costoKm": r["scen"]["costo_km"], "costoOra": r["scen"]["costo_ora"]}
            for k, r in ris.items()}),
        **{"FIG_" + k.upper(): v for k, v in fig.items()},
    }
    html = (RADICE / "web" / "modello.html").read_text(encoding="utf-8")
    for k, v in segna.items():
        html = html.replace("{{" + k + "}}", str(v))
    if "{{" in html:
        raise ValueError("Segnaposto non sostituito nella pagina HTML")
    (RADICE / "web" / "index.html").write_text(html, encoding="utf-8")


def main():
    dati = carica_istanza(sys.argv[1] if len(sys.argv) > 1 else RADICE / "dati" / "istanza.json")
    ris = risolvi(dati)
    pari = analisi(ris)
    for k, r in ris.items():
        s = r["sol"]
        print(f'\nScenario {k} - {r["scen"]["nome"]}: {r["generate"]} soluzioni, {len(r["valide"])} ammissibili')
        for giro, q in zip(s.percorsi, s.carichi):
            print(f"  {nomi(giro, dati)}  [{q} kg]")
        print(f"  {s.km:.2f} km, guida {s.ore_guida*60:.0f} min, lavoro {s.ore_lavoro:.2f} h, turno massimo {s.ore_max:.2f} h")
        print("  " + ", ".join(f"{v} {x:.2f} EUR" for v, x in r["costo"].items()))
        print("  stesso giro minimizzando il tempo:", r["sol_tempo"] == s, "| minimizzando il costo:", r["sol_costo"] == s)
    print("\nPunti di pareggio (AB = fattore comune ai due scenari)")
    for (ch, chi), x in pari.items():
        print(f"  {ch:16} {chi:2} ", "nessuno" if x is None else f"{x:.2f}")
    fig = figure(dati, ris, pari)
    out = RADICE / "output"
    scrivi_csv(dati, ris, out)
    for k, v in fig.items():
        (out / f"{k}.svg").write_text(v, encoding="utf-8")
    pagina(dati, ris, fig)
    print("\nPagina scritta in web/index.html")


if __name__ == "__main__":
    main()
