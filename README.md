# PW_L31_consegne_cod_github
Project Work - Corso di Laurea Triennale in Informatica per le Aziende Digitali (L-31)] - Università Telematica Pegaso.

# Consegne agroalimentari da Sondrio: un autocarro o due furgoni?

Claudio Atzori 0312401260
Project Work n. 23, Informatica per le Aziende Digitali (L-31).

Il programma risolve per enumerazione completa un Traveling Salesman Problem (un veicolo) e un Vehicle Routing Problem con capacità (due veicoli), poi confronta i costi dei due scenari.

## Esecuzione

Serve solo Python 3.9 o successivo, senza librerie esterne.

```
python main.py               # calcola tutto e riscrive web/index.html
python -m unittest           # controlli automatici
python robustezza.py         # prove con dati perturbati (pochi secondi)
```

Per vedere i risultati basta aprire `web/index.html` con un browser. Il file `web/style.css` deve restare nella stessa cartella.

## File

| File | Contenuto |
|---|---|
| `dati/istanza.json` | nodi, domande, distanze, tempi, veicoli e prezzi |
| `routing.py` | enumerazione, vincoli, costi, punti di pareggio |
| `grafica.py` | grafi e diagrammi in SVG |
| `main.py` | esecuzione completa |
| `robustezza.py` | analisi con dati perturbati |
| `test_routing.py` | test, compreso il confronto con Held-Karp |
| `web/` | pagina HTML, modello e foglio di stile |
| `output/` | figure SVG e tutte le soluzioni ammissibili in CSV |

## Dati

Distanze e tempi: OSRM su dati © OpenStreetMap contributors (ODbL), interrogazione del 26/12/2026 fra i municipi dei sei comuni. Quantità, portate e prezzi sono ipotesi modificabili in `dati/istanza.json`; non provengono dall'impresa.
