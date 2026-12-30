"""Enumerazione completa per TSP (1 veicolo) e VRP con capacita' (2 veicoli).

Usa solo la libreria standard di Python (>= 3.9).
"""
import json
from dataclasses import dataclass
from itertools import combinations, permutations
from pathlib import Path


@dataclass(frozen=True)
class Soluzione:
    percorsi: tuple      # tuple di clienti per ogni veicolo usato
    km: float            # distanza complessiva
    ore_guida: float     # tempo di guida complessivo
    ore_lavoro: float    # guida + scarichi + tempo fisso al deposito
    ore_max: float       # durata del turno piu' lungo
    carichi: tuple       # kg a bordo di ciascun veicolo


def carica_istanza(percorso):
    """Legge il file JSON e ne controlla la coerenza."""
    dati = json.loads(Path(percorso).read_text(encoding="utf-8"))
    n = len(dati["nodi"])
    for nome in ("distanze_m", "tempi_s"):
        m = dati[nome]
        if len(m) != n or any(len(riga) != n for riga in m):
            raise ValueError(f"La matrice {nome} deve essere {n}x{n}")
        if any(m[i][i] != 0 for i in range(n)):
            raise ValueError(f"La diagonale di {nome} deve essere nulla")
        if any(m[i][j] <= 0 for i in range(n) for j in range(n) if i != j):
            raise ValueError(f"{nome} contiene valori non positivi")
    if any(nodo["domanda_kg"] <= 0 for nodo in dati["nodi"][1:]):
        raise ValueError("Ogni cliente deve avere una domanda positiva")
    return dati


def lunghezza(percorso, matrice):
    """Somma gli archi deposito -> clienti -> deposito."""
    tappe = (0, *percorso, 0)
    return sum(matrice[a][b] for a, b in zip(tappe, tappe[1:]))


def genera_un_veicolo(clienti):
    """Tutti gli ordini di visita: n! soluzioni."""
    for ordine in permutations(clienti):
        yield (ordine,)


def genera_due_veicoli(clienti):
    """Tutte le coppie di giri non vuoti, senza contare due volte lo scambio
    dei veicoli: il primo cliente resta sempre assegnato al primo furgone."""
    primo, *altri = clienti
    for k in range(len(altri)):
        for scelti in combinations(altri, k):
            gruppo1 = (primo, *scelti)
            gruppo2 = tuple(c for c in altri if c not in scelti)
            for giro1 in permutations(gruppo1):
                for giro2 in permutations(gruppo2):
                    yield (giro1, giro2)


def ammissibile(percorsi, dati, capacita):
    """Ogni cliente servito una sola volta e carico entro la portata."""
    visitati = sorted(c for giro in percorsi for c in giro)
    if visitati != list(range(1, len(dati["nodi"]))):
        return False
    return all(sum(dati["nodi"][c]["domanda_kg"] for c in giro) <= capacita
               for giro in percorsi)


def valuta(percorsi, dati):
    p = dati["parametri_tempo"]
    guida, lavoro = [], []
    for giro in percorsi:
        ore = lunghezza(giro, dati["tempi_s"]) * p["fattore_tempo_guida"] / 3600
        guida.append(ore)
        fermo = p["scarico_min_per_cliente"] * len(giro) + p["tempo_fisso_deposito_min"]
        lavoro.append(ore + fermo / 60)
    return Soluzione(
        percorsi=percorsi,
        km=sum(lunghezza(g, dati["distanze_m"]) for g in percorsi) / 1000,
        ore_guida=sum(guida), ore_lavoro=sum(lavoro), ore_max=max(lavoro),
        carichi=tuple(sum(dati["nodi"][c]["domanda_kg"] for c in g) for g in percorsi))


def enumera(dati, scenario):
    """Restituisce (numero di soluzioni generate, elenco di quelle ammissibili)."""
    clienti = tuple(range(1, len(dati["nodi"])))
    if scenario["veicoli"] == 1:
        generatore = genera_un_veicolo(clienti)
    elif scenario["veicoli"] == 2:
        generatore = genera_due_veicoli(clienti)
    else:
        raise ValueError("Sono previsti solo uno o due veicoli")
    generate, valide = 0, []
    for percorsi in generatore:
        generate += 1
        if ammissibile(percorsi, dati, scenario["capacita_kg"]):
            valide.append(valuta(percorsi, dati))
    if not valide:
        raise ValueError("Nessuna soluzione ammissibile")
    return generate, valide


def ottima(soluzioni, criterio="km"):
    """Minimo per 'km' o 'ore_guida'.

    Due giri che differiscono di meno di 10 metri sono considerati pari
    (la cartografia non e' cosi' precisa) e decide il tempo di guida."""
    if criterio == "km":
        return min(soluzioni, key=lambda s: (round(s.km, 2), s.ore_guida))
    return min(soluzioni, key=lambda s: (s.ore_guida, s.km))


def costo(sol, scenario):
    """Voci di costo giornaliere dello scenario, in euro IVA esclusa."""
    voci = {"noleggio": scenario["veicoli"] * scenario["noleggio_giorno"],
            "chilometri": sol.km * scenario["costo_km"],
            "autisti": sol.ore_lavoro * scenario["costo_ora"]}
    voci["totale"] = sum(voci.values())
    return voci


def pareggio(sol_a, sol_b, scen_a, scen_b, chiave, chi="AB"):
    """Valore del prezzo 'chiave' che rende uguali i due costi.

    chi = 'A' o 'B': varia il prezzo di un solo scenario;
    chi = 'AB': entrambi i prezzi sono moltiplicati per lo stesso fattore
    (il valore restituito e' il fattore). None se il pareggio non esiste."""
    quantita = {"noleggio_giorno": lambda s, sc: sc["veicoli"],
                "costo_km": lambda s, sc: s.km,
                "costo_ora": lambda s, sc: s.ore_lavoro}[chiave]
    qa, qb = quantita(sol_a, scen_a), quantita(sol_b, scen_b)
    va, vb = qa * scen_a[chiave], qb * scen_b[chiave]
    resto_a = costo(sol_a, scen_a)["totale"] - va
    resto_b = costo(sol_b, scen_b)["totale"] - vb
    if chi == "A":
        x = (resto_b + vb - resto_a) / qa
    elif chi == "B":
        x = (resto_a + va - resto_b) / qb
    else:
        if abs(va - vb) < 1e-12:
            return None
        x = (resto_b - resto_a) / (va - vb)
    return x if x >= 0 else None
