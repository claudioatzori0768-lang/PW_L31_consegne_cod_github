"""Quanto reggono le conclusioni se dati e prezzi sono imprecisi?

Ripete l'enumerazione su istanze perturbate a caso (seme fisso)."""
import copy
import random
from pathlib import Path

from routing import carica_istanza, costo, enumera, ottima

PROVE = 2000


def main():
    random.seed(23)
    base = carica_istanza(Path(__file__).parent / "dati" / "istanza.json")
    rif = {k: ottima(enumera(base, s)[1]) for k, s in base["scenari"].items()}
    gruppi = lambda s: {frozenset(g) for g in s.percorsi}
    uguali = {"A": 0, "B": 0}
    stessi_gruppi = conviene_a = 0
    for _ in range(PROVE):
        d = copy.deepcopy(base)
        n = len(d["nodi"])
        for i in range(n):
            for j in range(n):
                f = random.uniform(0.85, 1.15)      # stesso errore su km e tempi dell'arco
                d["distanze_m"][i][j] *= f
                d["tempi_s"][i][j] *= f
        tot = {}
        for k, s in d["scenari"].items():
            s["noleggio_giorno"] *= random.uniform(0.8, 1.2)
            s["costo_km"] *= random.uniform(0.7, 1.3)
            s["costo_ora"] *= random.uniform(0.85, 1.15)
            sol = ottima(enumera(d, s)[1])
            uguali[k] += sol.percorsi == rif[k].percorsi
            stessi_gruppi += k == "B" and gruppi(sol) == gruppi(rif["B"])
            tot[k] = costo(sol, s)["totale"]
        conviene_a += tot["A"] < tot["B"]
    pc = lambda x: f"{100 * x / PROVE:.1f}%"
    print("Stesso giro A:", pc(uguali["A"]), "| stesso giro B:", pc(uguali["B"]))
    print("Stessa divisione dei clienti in B:", pc(stessi_gruppi))
    print("Conviene l'autocarro:", pc(conviene_a))


if __name__ == "__main__":
    main()
