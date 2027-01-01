# Safarnova — planificateur de voyage intelligent

Projet de fin de module, version 5 · Applications avancées de l'IA · 3ACINFO

Safarnova est l'assistant d'une agence de voyages marocaine. Un voyageur discute avec un agent IA qui
propose un itinéraire à partir des guides de l'agence (avec les sources), cherche des offres, calcule le
budget et effectue des réservations, toujours après confirmation.

## Équipe

| Rôle | Nom | Branche | Périmètre |
|---|---|---|---|
| Personne A — « Connaissances » | Fatima Zahra Ait Lamine | `partie-a-connaissances` | Corpus, RAG, itinéraires, authentification, socle Angular |
| Personne B — « Actions » | Aya Anam | `partie-b-actions` | Base de données, règles métier, serveur MCP, agent, réservations |

Répartition détaillée et contrats communs : [docs/PLAN_TRAVAIL.md](docs/PLAN_TRAVAIL.md).

## Architecture prévue

```
Angular (4200) ──► API FastAPI (8000) ──► Agent LangGraph ──┬─► rag/api.py ──► ChromaDB (corpus)
                        │                                   │
                        │                                   └─► Serveur MCP (8001)
                        │                                             │
                        └────────────► metier/ ◄──────────────────────┘
                                          │
                                       SQLite (safarnova.db)
```

Les règles de réservation, de budget et d'annulation sont écrites une seule fois, dans `metier/`.
L'API et le serveur MCP les utilisent toutes les deux.

## Technologies

Python 3.11 · FastAPI · SQLAlchemy 2 · Pydantic 2 · SQLite · LangChain / LangGraph · MCP (FastMCP) ·
ChromaDB · Angular

## Installation

```bash
git clone git@github.com:ayaaas/SafarNova.git
cd SafarNova
python3 -m venv .venv              # avec Python 3.11
source .venv/bin/activate          # Linux/macOS ; Windows (Git Bash) : source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env               # puis choisir le modèle et renseigner la clé
```

Le serveur MCP utilise FastMCP, qui n'existe que dans la version 1 du SDK : `pip install "mcp<2"`.

Toutes les commandes Python se lancent depuis la racine du dépôt.

```bash
python -m db.init_db                              # crée les tables
uvicorn backend.main:app --reload --port 8000     # API, Swagger sur http://localhost:8000/docs
```

## Avancement

| Partie | État |
|---|---|
| Commit 0 (squelette commun et contrats) | fait |
| Partie A | en cours, voir les branches `partie-a-…` |
| Partie B, étape 1 : base de données, règles métier, jeu de démonstration | fait |
| Partie B, étape 2 : serveur MCP et API voyages, offres, réservations | fait |
| Partie B, étape 3 : agent LangGraph, confirmation, chat et journal | fait |
| Partie B, étape 4 : écrans Angular de B | à venir |

## Partie B — base de données et règles métier

### Lancer et tester

```bash
python -m db.seed_voyage      # crée les tables et recharge les données de démo
python -m pytest -v           # tests, sur une base en mémoire
```

`db.seed_voyage` efface les voyages et réservations existants. Les dates sont calculées à partir du jour
du lancement : il faut donc relancer cette commande le jour de la démonstration.

### Fichiers

| Fichier | Rôle |
|---|---|
| `db/models_voyage.py` | Voyageurs, préférences, destinations, offres, voyages, itinéraires, étapes, réservations |
| `db/models_agent.py` | Conversations, messages, actions en attente de confirmation, journal de l'agent |
| `db/seed_voyage.py` | 6 destinations, 45 offres, 10 voyageurs, 11 voyages, 20 réservations |
| `metier/disponibilites.py` | Recherche d'offres, contrôle des dates, places restantes |
| `metier/budget.py` | Budget d'un voyage, frais d'annulation, propositions d'ajustement |
| `metier/reservations.py` | Création, modification et annulation |

### Règles

- **Montant :** hébergement = tarif × nuits (une chambre pour le groupe) ; transport et activité = tarif × voyageurs.
- **Annulation :** 0 % à plus de 7 jours du début, 20 % de 7 jours avant jusqu'au jour du début, 100 % après.
- **Capacité :** un hébergement est occupé chaque nuit (le jour du départ est libre), un transport le jour de
  l'aller et celui du retour, une activité un seul jour.
- **Budget :** une réservation est rattachée au voyage qui contient ses dates. Elle est refusée si elle fait
  dépasser le budget de ce voyage.
- **Accès :** un voyageur ne peut modifier ou annuler que ses propres réservations.
- **Limite connue :** une réservation peut être reportée sans frais, même à moins de 7 jours du début.

Les erreurs ont toutes le même format : `{"ok": false, "erreur": {"code": "...", "message": "..."}}`.

### Cas utiles pour la démonstration

| Cas | Données | Résultat attendu |
|---|---|---|
| Scénario 1 (Anas) | `OFF-1003` + `OFF-1004` + `OFF-1006`, 3 nuits, 2 personnes | 7 300 MAD sur un budget de 9 000 |
| Scénario 2 (Hind) | Annuler `RSV-3012` | 540 MAD de frais |
| Annulation gratuite (Anas) | Annuler `RSV-3017` | 0 MAD de frais |
| Offre complète | `OFF-1007` à J+45 | `OFFRE_COMPLETE` |
| Accès refusé | Anas annule `RSV-3012` | `ACCES_REFUSE` |

## Partie B — serveur MCP et API REST

### Lancer

Dans deux terminaux, avec l'environnement activé :

```bash
python -m mcp_server.server                       # serveur MCP : http://127.0.0.1:8001/mcp
uvicorn backend.main:app --reload --port 8000     # API : http://localhost:8000/docs
```

### Outils MCP

| Outil | Type | Rôle |
|---|---|---|
| `rechercher_offres` | lecture | Offres d'une destination, avec tarifs et places restantes |
| `consulter_voyages` | lecture | Préférences, itinéraires ou réservations du voyageur connecté |
| `gerer_reservation` | écriture | Créer, modifier ou annuler une réservation |

- **Réponse :** `{"ok": true, ...}`, ou le format d'erreur unique décrit plus haut.
- **Identité :** le backend envoie l'en-tête `X-Utilisateur-Id`, tiré de la session. Les outils n'ont aucun
  paramètre d'identité : le modèle ne peut pas agir au nom d'un autre voyageur.
- **Limite connue :** le serveur fait confiance à cet en-tête. Il n'écoute donc que sur `127.0.0.1` et ne doit
  pas être exposé sur le réseau.
- **Essai à la main :** `npx @modelcontextprotocol/inspector`, transport « Streamable HTTP », l'URL ci-dessus et
  l'en-tête `X-Utilisateur-Id: 1`.

### Routes de l'API

| Route | Rôle autorisé |
|---|---|
| `GET /api/destinations` | tous |
| `GET` · `PUT /api/preferences` | voyageur |
| `GET /api/voyages` · `GET /api/voyages/{id}` · `PUT /api/voyages/{id}/itineraire` | voyageur (les siens), conseiller (tous) |
| `GET /api/offres` | tous |
| `GET /api/offres/catalogue` · `POST /api/offres` · `PATCH /api/offres/{reference}` | conseiller |
| `GET` · `POST /api/reservations` · `PATCH /api/reservations/{ref}` · `POST /api/reservations/{ref}/annuler` | voyageur |

- **Erreurs :** `{"detail": "...", "code": "offre_complete"}`, le même format que le reste de l'API.
- **Plusieurs destinations :** `GET /api/voyages/{id}` renvoie `itineraire` (le premier, comme dans le contrat) et
  `itineraires` (tous, par exemple Fès puis Chefchaouen).
- **Utilisateur de test :** en `AUTH_MODE=dev`, l'en-tête `X-Dev-User-Id` choisit le compte (1 = Anas, 2 = Hind,
  11 = conseiller, 13 = admin).

### Tests

| Fichier | Contenu |
|---|---|
| `tests/test_metier_reservations.py` | Règles de budget, de disponibilité et de réservation |
| `tests/test_metier_api.py` | Routes de l'API, rôles et accès aux dossiers |
| `tests/test_mcp_serveur.py` | Les 3 outils, avec un vrai client MCP en HTTP |
| `tests/test_agent_chat.py` | Agent, mémoire, confirmation, accès, pannes et injection (modèle simulé, sans clé) |

## Partie B — agent conversationnel

### Configurer et lancer

Dans `.env` (jamais envoyé sur GitHub), choisir un fournisseur compatible avec le Tool Calling et sa clé :

```dotenv
LLM_PROVIDER=groq
LLM_MODEL=openai/gpt-oss-20b
GROQ_API_KEY=...
USE_RAG_STUB=true
```

Lancer le serveur MCP puis l'API (voir plus haut), et envoyer un message avec `POST /api/chat`.
Avec `USE_RAG_STUB=true`, les réponses tirées des guides sont fictives ; `false` utilise le RAG de la partie A.

### Fonctionnement

```
message ──► modèle ──► outils ──► modèle ──► réponse
                         └── réservation : action en attente ──► « oui » du voyageur ──► serveur MCP
```

| Fichier de `backend/agent/` | Rôle |
|---|---|
| `agent.py` | Graphe LangGraph, consignes du modèle, mémoire de la conversation |
| `outils.py` | 7 outils locaux : guides, destinations, conditions, itinéraires, budget, frais d'annulation |
| `client_mcp.py` | Découverte et appel des 3 outils du serveur MCP |
| `confirmation.py` | Actions en attente, décision du voyageur, exécution |
| `journal.py` | Trace et résumé de chaque appel d'outil |
| `rag_stub.py` | Bouchon du RAG, mêmes fonctions que `rag/api.py` |

- **Confirmation :** le modèle ne peut que proposer une écriture. Les règles et le montant sont vérifiés avant
  d'afficher la proposition, et seul un « oui » (bouton ou message) l'exécute, une seule fois.
- **Autre réponse que oui ou non :** la proposition est abandonnée, pour qu'un « oui » ultérieur ne la valide pas.
- **Plusieurs réservations :** elles sont confirmées une par une.
- **Mémoire :** les 10 derniers messages, les derniers appels d'outils et le dernier itinéraire, relus dans la base.
  Elle survit à un redémarrage.
- **Pannes :** sans serveur MCP, l'agent répond encore sur les guides et signale que les réservations sont
  indisponibles. Après une limite gratuite (erreur 429), il réessaie deux fois.

### Routes

| Route | Rôle autorisé |
|---|---|
| `POST /api/chat` : `{"message", "conversation_id"}` (`conversation_id` absent = nouvelle conversation) | voyageur |
| `POST /api/chat/confirmer` : `{"conversation_id", "action_id", "decision"}` (`confirmer` ou `refuser`) | voyageur |
| `GET /api/conversations` · `GET /api/conversations/{id}` | voyageur (les siennes) |
| `GET /api/admin/journal-agent` | admin |

Statuts du journal : `succes`, `erreur`, `en_attente` (écriture proposée) et `refuse` (refusée par le voyageur).
