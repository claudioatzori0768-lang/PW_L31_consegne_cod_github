"""Controlli automatici: python -m unittest"""
import copy
import unittest
from math import factorial
from pathlib import Path

from routing import (ammissibile, carica_istanza, costo, enumera, genera_due_veicoli,
                     genera_un_veicolo, lunghezza, ottima, pareggio)

DATI = carica_istanza(Path(__file__).parent / "dati" / "istanza.json")
A, B = DATI["scenari"]["A"], DATI["scenari"]["B"]


class TestRouting(unittest.TestCase):
    def test_numero_soluzioni(self):
        self.assertEqual(len(set(genera_un_veicolo((1, 2, 3, 4, 5)))), factorial(5))
        giri = list(genera_due_veicoli((1, 2, 3, 4, 5)))
        distinti = {frozenset(g) for g in giri}          # l'ordine dei furgoni non conta
        self.assertEqual(len(giri), 240)
        self.assertEqual(len(distinti), 240)

    def test_istanza_semplice(self):
        """Clienti su una retta: l'ottimo e' andata e ritorno."""
        m = [[abs(i - j) for j in range(4)] for i in range(4)]
        self.assertEqual(min(lunghezza(p[0], m) for p in genera_un_veicolo((1, 2, 3))), 6)

    def test_programmazione_dinamica(self):
        """Held-Karp, metodo esatto indipendente, deve dare lo stesso minimo."""
        d = DATI["distanze_m"]
        def hk(clienti):
            stato = {(frozenset([c]), c): d[0][c] for c in clienti}
            for _ in range(len(clienti) - 1):
                nuovo = {}
                for (ins, u), v in stato.items():
                    for c in clienti - ins:
                        k = (ins | {c}, c)
                        nuovo[k] = min(nuovo.get(k, float("inf")), v + d[u][c])
                stato = nuovo
            return min(v + d[u][0] for (_, u), v in stato.items())
        _, sa = enumera(DATI, A)
        self.assertAlmostEqual(min(s.km for s in sa), hk(frozenset(range(1, 6))) / 1000)
        q = [n["domanda_kg"] for n in DATI["nodi"]]
        migliore = float("inf")
        for bit in range(1, 31):
            g1 = frozenset(c for c in range(1, 6) if bit >> (c - 1) & 1)
            g2 = frozenset(range(1, 6)) - g1
            if max(sum(q[c] for c in g) for g in (g1, g2)) <= B["capacita_kg"]:
                migliore = min(migliore, hk(g1) + hk(g2))
        _, sb = enumera(DATI, B)
        self.assertAlmostEqual(min(s.km for s in sb), migliore / 1000)

    def test_vincoli(self):
        self.assertFalse(ammissibile(((1, 2), (3, 4)), DATI, 9999))       # manca un cliente
        self.assertFalse(ammissibile(((1, 2, 3, 4, 5),), DATI, 900))      # portata superata
        self.assertTrue(ammissibile(((3, 2, 1), (4, 5)), DATI, 900))
        self.assertGreater(sum(n["domanda_kg"] for n in DATI["nodi"]), B["capacita_kg"])

    def test_nessuna_soluzione(self):
        with self.assertRaises(ValueError):
            enumera(DATI, {**B, "capacita_kg": 400})

    def test_pareggio(self):
        sa, sb = ottima(enumera(DATI, A)[1]), ottima(enumera(DATI, B)[1])
        for chiave in ("noleggio_giorno", "costo_ora", "costo_km"):
            x = pareggio(sa, sb, A, B, chiave, "A")
            self.assertAlmostEqual(costo(sa, {**A, chiave: x})["totale"], costo(sb, B)["totale"])

    def test_dati_errati(self):
        import json, tempfile
        d = copy.deepcopy(DATI)
        d["distanze_m"][0][1] = -1
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "x.json"
            f.write_text(json.dumps(d), encoding="utf-8")
            with self.assertRaises(ValueError):
                carica_istanza(f)


if __name__ == "__main__":
    unittest.main()
