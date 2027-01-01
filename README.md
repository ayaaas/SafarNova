# Safarnova — planificateur de voyage intelligent

Projet de fin de module, version 5 · Applications avancées de l'IA · 3ACINFO

Safarnova est l'assistant d'une agence de voyages marocaine. Le voyageur discute avec un agent IA qui :

- répond à partir des documents de l'agence, en citant ses sources ;
- propose un itinéraire jour par jour dont chaque étape vient d'un guide ;
- cherche des offres, vérifie les disponibilités et calcule le budget ;
- crée, modifie ou annule une réservation, **toujours après confirmation du voyageur**.

## Sommaire

1. [Équipe](#équipe)
2. [Avancement](#avancement)
3. [Architecture](#architecture)
4. [Installation](#installation)
5. [Lancement](#lancement)
6. [Comptes de démonstration](#comptes-de-démonstration)
7. [Essayer l'agent](#essayer-lagent)
8. [Partie A : connaissances](#partie-a--connaissances)
9. [Partie B : actions](#partie-b--actions)
10. [Routes de l'API](#routes-de-lapi)
11. [Tests](#tests)
12. [Problèmes fréquents](#problèmes-fréquents)

## Équipe

| Rôle | Nom | Périmètre |
|---|---|---|
| Personne A, « Connaissances » | Fatima Zahra Ait Lamine | Corpus, RAG, itinéraires, authentification, socle Angular |
| Personne B, « Actions » | Aya Anam | Base de données, règles métier, serveur MCP, agent, réservations |

Répartition détaillée et contrats communs : [docs/PLAN_TRAVAIL.md](docs/PLAN_TRAVAIL.md).

## Avancement

| Partie | État |
|---|---|
| A : corpus, RAG, réponses sourcées et itinéraires | fait |
| A : authentification, comptes et documents | fait |
| B : base de données, règles métier, jeu de démonstration | fait |
| B : serveur MCP et API voyages, offres, réservations | fait |
| B : agent LangGraph, confirmation, chat et journal | fait |
| A : socle Angular, connexion, voyages et écrans d'administration | fait |
| B : écrans assistant, offres, préférences et espace conseiller | fait |
| Intégration : vrai RAG et connexion JWT activés par défaut | à faire |

## Architecture

```
Angular (4200) ──► API FastAPI (8000) ──► Agent LangGraph ──┬─► rag/api.py ──► ChromaDB (corpus)
                        │                                   │
                        │                                   └─► Serveur MCP (8001)
                        │                                             │
                        └────────────► metier/ ◄──────────────────────┘
                                          │
                                       SQLite (safarnova.db)
```

Les règles de réservation, de budget et d'annulation sont écrites une seule fois, dans `metier/`. L'API et le
serveur MCP les utilisent toutes les deux.

| Dossier | Contenu |
|---|---|
| `corpus/` | Documents de l'agence (PDF, DOCX, MD) et leur catalogue |
| `rag/` | Indexation, recherche, réponses sourcées, itinéraires |
| `db/` | Connexion, tables et jeux de démonstration |
| `metier/` | Disponibilités, budget, réservations, dossiers, offres |
| `mcp_server/` | Serveur MCP (3 outils) |
| `backend/` | API FastAPI, authentification et agent (`backend/agent/`) |
| `shared/` | Types communs et choix du modèle de langage |
| `tests/` | Tests automatiques |

**Technologies :** Python, FastAPI, SQLAlchemy 2, Pydantic 2, SQLite, LangChain, LangGraph, MCP (FastMCP),
ChromaDB, sentence-transformers, Angular.

## Installation

Python 3.11 est la version du projet ; les tests passent aussi avec Python 3.14. Toutes les commandes se lancent
depuis la racine du dépôt.

```bash
git clone https://github.com/ayaaas/SafarNova.git
cd SafarNova
python3 -m venv .venv
source .venv/bin/activate          # Windows (PowerShell) : .venv\Scripts\Activate.ps1
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
cp .env.example .env               # Windows (PowerShell) : Copy-Item .env.example .env
```

- La ligne `torch` est facultative : elle évite de télécharger plusieurs Go prévus pour les cartes graphiques.
- `mcp` est limité à la version 1 (`mcp<2`) : la version 2 du SDK a supprimé FastMCP.
- `.env.example` doit être **copié**, pas renommé : il reste dans le dépôt, alors que `.env` n'est jamais envoyé.

### Configuration (`.env`)

| Variable | Rôle |
|---|---|
| `LLM_PROVIDER`, `LLM_MODEL` | Fournisseur et modèle, compatibles avec le Tool Calling |
| `MISTRAL_API_KEY`, `GROQ_API_KEY`, `GOOGLE_API_KEY` | Clé du fournisseur choisi |
| `AUTH_MODE` | `dev` : l'en-tête `X-Dev-User-Id` choisit le compte ; `jwt` : connexion obligatoire |
| `JWT_SECRET` | Clé de signature des jetons, à remplacer par une longue valeur aléatoire |
| `USE_RAG_STUB` | `true` : réponses fictives des guides pour l'agent ; `false` : vrai RAG |
| `MCP_URL` | Adresse du serveur MCP |
| `EMBEDDING_MODEL`, `CHROMA_DIR` | Modèle d'embeddings local et dossier de l'index |

Configurations déjà essayées :

| Fournisseur | `LLM_PROVIDER` | `LLM_MODEL` | Essayé avec |
|---|---|---|---|
| Mistral AI | `mistralai` | `ministral-14b-latest` | RAG et itinéraires |
| Groq | `groq` | `openai/gpt-oss-20b` | Agent et serveur MCP |

**Si l'assistant ne répond pas**, lancer `python -m backend.verifier` : il contrôle le fichier `.env`, la base, le serveur
MCP, le modèle et l'index des guides, et indique quoi corriger (sans afficher les clés).

Le nom du modèle doit correspondre au fournisseur. L'API lit `.env` au démarrage : il faut la relancer après un
changement.

## Lancement

**1. Préparer les données** (une fois, puis le jour de la démonstration)

```bash
python -m db.seed_auth        # 13 comptes de démonstration
python -m db.seed_voyage      # offres, voyages et réservations
python -m rag.indexer         # index du corpus, nécessaire avec USE_RAG_STUB=false
python -m db.seed_itineraires # itinéraires de démonstration pour 4 voyages (après l'index)
```

`db.seed_voyage` efface les voyages, réservations et itinéraires existants. Ses dates sont calculées à partir du
jour du lancement. La première indexation télécharge le modèle d'embeddings. `db.seed_itineraires` n'appelle pas le
modèle : il choisit des lieux des guides et passe par le même validateur que l'assistant, donc chaque étape garde sa
source. Le « Week-end à Marrakech » d'Anas reste sans itinéraire, pour le créer en direct avec l'assistant.

**2. Démarrer les serveurs**, chacun dans son terminal, avec l'environnement activé

```bash
python -m mcp_server.server                       # serveur MCP : http://127.0.0.1:8001/mcp
```

```bash
uvicorn backend.main:app --reload --port 8000     # API : http://localhost:8000/docs
```

Les deux doivent rester ouverts. Ils n'ont pas de page d'accueil : un `404` sur `/` est normal.

## Comptes de démonstration

Mot de passe fictif de tous les comptes : `Demo1234!`. Ils ne sont plus proposés sur l'écran de connexion : il faut saisir
l'email et le mot de passe.

Un nouveau voyageur crée son compte sur `/inscription` (nom, email, téléphone, genre, date de naissance, mot de passe ;
18 ans au minimum). Lancer `python -m db.seed_auth` **avant** la première inscription : il réserve les identifiants 1 à 13.

| Id | Compte | Rôle | Usage |
|---|---|---|---|
| 1 | `anas@safarnova.test` | voyageur | Scénario 1 : Lisbonne, 2 personnes, 9 000 MAD |
| 2 | `hind@safarnova.test` | voyageur | Scénario 2 : annulation tardive de `RSV-3012` |
| 3 | `bennani@safarnova.test` | voyageur | Scénario 3 : Fès et Chefchaouen, mobilité réduite |
| 4 à 10 | `voyageur4@safarnova.test` à `voyageur10@safarnova.test` | voyageur | Données variées |
| 11, 12 | `conseiller1@safarnova.test`, `conseiller2@safarnova.test` | conseiller | Dossiers et catalogue d'offres |
| 13 | `admin@safarnova.test` | admin | Comptes, documents et journal de l'agent |

### Cas utiles pour la démonstration

| Cas | Données | Résultat attendu |
|---|---|---|
| Budget (Anas) | `OFF-1003` + `OFF-1004` + `OFF-1006`, 3 nuits, 2 personnes | 7 300 MAD sur un budget de 9 000 |
| Annulation tardive (Hind) | Annuler `RSV-3012` | 540 MAD de frais |
| Annulation gratuite (Anas) | Annuler `RSV-3017` | 0 MAD de frais |
| Offre complète | `OFF-1007`, 45 jours après le chargement des données | `OFFRE_COMPLETE` |
| Accès refusé | Anas annule `RSV-3012` | `ACCES_REFUSE` |

## Essayer l'agent

Dans Swagger (http://localhost:8000/docs), ouvrir `POST /api/chat`. En `AUTH_MODE=dev`, mettre `2` dans
`x-dev-user-id` pour parler au nom de Hind :

```json
{"message": "Annule ma réservation RSV-3012"}
```

L'agent annonce 540 MAD de frais et attend. Rien n'est annulé avant la réponse, à envoyer avec le
`conversation_id` reçu :

```json
{"message": "oui", "conversation_id": 1}
```

Autres messages à essayer :

- « Organise-moi un week-end » : l'agent demande les informations qui manquent.
- « Je cherche un hôtel à Lisbonne du 12 au 15 février 2027 pour 2 personnes, maximum 1000 MAD la nuit » : il
  utilise le serveur MCP.
- « Prépare-moi trois jours à Lisbonne », puis « Ajoute une journée plus calme » : il garde le contexte.

## Partie A : connaissances

- **Corpus :** 16 documents (PDF, DOCX, MD) décrits dans `corpus/catalogue.json`. Une ancienne version des
  conditions est inactive : elle n'est jamais citée.
- **Découpage :** par lieu dans les guides et par clause dans les conditions, avec des métadonnées (destination,
  thème, accessibilité, version, page).
- **Réponses sourcées :** le modèle ne cite que des numéros de passages, et le code retrouve les vraies sources.
  Sans source valide, la réponse indique que l'information est absente.
- **Itinéraires :** chaque étape est reconstruite à partir d'un passage du guide. Une étape sans source est retirée.
- **Injection :** le contenu d'un document est traité comme une donnée, jamais comme une consigne.
- **Authentification :** mots de passe hachés avec bcrypt, jetons JWT et contrôle du rôle sur chaque route.

L'interface utilisée par l'agent est `rag/api.py`.

## Partie B : actions

### Base de données et règles métier

| Fichier | Rôle |
|---|---|
| `db/models_voyage.py` | Voyageurs, préférences, destinations, offres, voyages, itinéraires, étapes, réservations |
| `db/models_agent.py` | Conversations, messages, actions en attente de confirmation, journal de l'agent |
| `db/seed_voyage.py` | 6 destinations, 45 offres, 10 voyageurs, 11 voyages, 20 réservations |
| `db/seed_itineraires.py` | Itinéraires de démonstration (Lisbonne, Agadir, Fès et Chefchaouen, Tanger), étapes tirées des guides |
| `metier/disponibilites.py` | Recherche d'offres, contrôle des dates, places restantes |
| `metier/budget.py` | Budget d'un voyage, frais d'annulation, propositions d'ajustement |
| `metier/reservations.py` | Création, modification, annulation et simulation |
| `metier/voyages.py` | Préférences, dossiers, itinéraires et contrôle d'accès |
| `metier/offres.py` | Gestion du catalogue par les conseillers |

- **Montant :** hébergement = tarif × nuits (une chambre pour le groupe) ; transport et activité = tarif × voyageurs.
- **Annulation :** 0 % à plus de 7 jours du début, 20 % de 7 jours avant jusqu'au jour du début, 100 % après.
- **Capacité :** un hébergement est occupé chaque nuit (le jour du départ est libre), un transport le jour de
  l'aller et celui du retour, une activité un seul jour.
- **Budget :** une réservation est rattachée au voyage qui contient ses dates. Elle est refusée si elle fait
  dépasser le budget de ce voyage.
- **Accès :** un voyageur ne voit et ne modifie que ses propres dossiers.
- **Modification :** sans frais tant que la réservation n'a pas commencé ; le montant est recalculé.

### Serveur MCP

| Outil | Type | Rôle |
|---|---|---|
| `rechercher_offres` | lecture | Offres d'une destination, avec tarifs et places restantes |
| `consulter_voyages` | lecture | Préférences, itinéraires ou réservations du voyageur connecté |
| `gerer_reservation` | écriture | Créer, modifier ou annuler une réservation |

- **Réponse :** `{"ok": true, ...}` ou `{"ok": false, "erreur": {"code": "...", "message": "..."}}`.
- **Codes d'erreur :** `DESTINATION_INCONNUE`, `DATES_INVALIDES`, `OFFRE_COMPLETE`, `BUDGET_INSUFFISANT`,
  `RESERVATION_DEJA_ANNULEE`, `RESERVATION_INTROUVABLE`, `ACCES_REFUSE`, `PARAMETRE_INVALIDE`, et `ERREUR_INTERNE`
  pour une panne imprévue.
- **Identité :** le backend envoie l'en-tête `X-Utilisateur-Id`, tiré de la session. Les outils n'ont aucun
  paramètre d'identité : le modèle ne peut pas agir au nom d'un autre voyageur.
- **Limite connue :** le serveur fait confiance à cet en-tête. Il n'écoute donc que sur `127.0.0.1` et ne doit pas
  être exposé sur le réseau.
- **Essai à la main :** `npx @modelcontextprotocol/inspector`, transport « Streamable HTTP », URL
  `http://127.0.0.1:8001/mcp` et en-tête `X-Utilisateur-Id: 1`.

### Agent conversationnel

```
message ──► modèle ──► outils ──► modèle ──► réponse
                         └── réservation : action en attente ──► « oui » du voyageur ──► serveur MCP
```

| Fichier de `backend/agent/` | Rôle |
|---|---|
| `agent.py` | Graphe LangGraph, consignes du modèle, mémoire de la conversation |
| `outils.py` | 7 outils locaux : guides, destinations, conditions, itinéraires (2), budget, frais d'annulation |
| `client_mcp.py` | Découverte et appel des 3 outils du serveur MCP |
| `confirmation.py` | Actions en attente, décision du voyageur, exécution |
| `journal.py` | Trace et résumé de chaque appel d'outil |
| `rag_stub.py` | Bouchon du RAG, mêmes fonctions que `rag/api.py` |

- **Confirmation :** le modèle ne peut que proposer une écriture. Les règles et le montant sont vérifiés avant
  d'afficher la proposition, et seul un « oui » (bouton ou message) l'exécute, une seule fois.
- **Autre réponse que oui ou non :** la proposition est abandonnée, pour qu'un « oui » ultérieur ne la valide pas.
- **Plusieurs réservations :** elles sont confirmées une par une.
- **Mémoire :** les 10 derniers messages, les derniers appels d'outils et le dernier itinéraire, relus dans la
  base. Elle survit à un redémarrage.
- **Pannes :** sans serveur MCP, l'agent répond encore sur les guides et signale que les réservations sont
  indisponibles. Après une limite gratuite (erreur 429), il réessaie deux fois.

### Écrans Angular de la partie B

| Écran | Adresse | Rôle | Contenu |
|---|---|---|---|
| Assistant | `/assistant` | voyageur | Conversations, sources, outils utilisés, itinéraire à enregistrer, boutons Confirmer et Refuser |
| Offres | `/offres` | voyageur, conseiller | Recherche avec places restantes ; réservation après un récapitulatif (voyageur) |
| Préférences | `/preferences` | voyageur | Centres d'intérêt, rythme, mobilité, groupe et budget |
| Espace conseiller | `/conseiller` | conseiller | Dossiers à suivre, tarifs, capacités, mise en vente et nouvelles offres |

- Un dossier est « à suivre » s'il part dans 7 jours ou moins, n'a aucune réservation ou atteint 90 % de son budget.
- L'adresse garde la conversation ouverte (`/assistant?conversation=4`) : elle est relue après un rechargement.
- Le raisonnement interne du modèle n'est jamais affiché.

## Routes de l'API

| Route | Rôle autorisé |
|---|---|
| `POST /api/auth/login` | public |
| `POST /api/auth/inscription` | public (crée toujours un voyageur) |
| `GET /api/auth/moi` | tous |
| `GET` · `POST /api/admin/utilisateurs` · `PATCH /api/admin/utilisateurs/{id}` | admin |
| `GET` · `POST /api/documents` · `PATCH /api/documents/{document_id}` · `POST /api/documents/reindexer` | admin |
| `GET /api/admin/journal-agent` | admin |
| `GET /api/destinations` · `GET /api/offres` | tous |
| `GET /api/offres/catalogue` · `POST /api/offres` · `PATCH /api/offres/{reference}` | conseiller |
| `POST /api/voyages` | voyageur |
| `GET /api/voyages` · `GET /api/voyages/{id}` · `PUT /api/voyages/{id}/itineraire` | voyageur (les siens), conseiller (tous) |
| `GET` · `PUT /api/preferences` | voyageur |
| `GET` · `POST /api/reservations` · `PATCH /api/reservations/{ref}` · `POST /api/reservations/{ref}/annuler` | voyageur |
| `POST /api/chat` · `POST /api/chat/confirmer` | voyageur |
| `GET /api/conversations` · `GET /api/conversations/{id}` | voyageur (les siennes) |

- **Erreurs :** `{"detail": "message lisible", "code": "offre_complete"}`.
- **Nouveau voyage :** `POST /api/voyages` avec `{destination, date_debut, date_fin, nb_voyageurs, budget_mad?, itineraire?}`.
  Les réservations déjà faites à ces dates vers cette ville y sont rangées.
- **Réservation et voyage :** une réservation va dans un voyage de sa ville à ces dates ; s'il n'y en a pas, il est créé.
  Pour une base plus ancienne : `python -m db.ranger_reservations` (ne supprime rien).
- **Itinéraire d'un voyage :** `POST /api/voyages/{id}/itineraire` le crée à partir des guides et des préférences.
- **Programme validé dans le chat :** l'assistant propose `enregistrer_voyage` ; rien n'est créé avant la confirmation.
- **Plusieurs destinations :** `GET /api/voyages/{id}` renvoie `itineraire` (le premier) et `itineraires` (tous, par
  exemple Fès puis Chefchaouen).
- **Confirmation par bouton :** `POST /api/chat/confirmer` avec `{"conversation_id", "action_id", "decision"}`, où
  `decision` vaut `confirmer` ou `refuser`.
- **Statuts du journal :** `succes`, `erreur`, `en_attente` (écriture proposée) et `refuse` (refusée par le voyageur).

## Tests

```bash
python -m pytest -q
```

Résultat attendu : 142 tests réussis et 7 ignorés. Ils n'utilisent ni clé, ni `safarnova.db`, ni serveur à lancer.
Les 7 tests ignorés utilisent les vrais modèles ; ils sont lents et demandent une clé :

```bash
RAG_TESTS_LENTS=1 python -m pytest -q          # PowerShell : $env:RAG_TESTS_LENTS = "1"; python -m pytest -q
```

| Fichiers | Contenu |
|---|---|
| `tests/test_rag_*.py` | Découpage, recherche, réponses sourcées, itinéraires, pertinence |
| `tests/test_voyages.py` | Création d'un voyage, programme enregistré par l'assistant, messages d'erreur du modèle |
| `tests/test_inscription.py` | Inscription : profil enregistré, email déjà pris, champs invalides, âge, rôle imposé |
| `tests/test_auth.py`, `tests/test_documents.py` | Connexion, rôles, comptes, import et versions obsolètes |
| `tests/test_metier_reservations.py` | Budget, disponibilités et réservations |
| `tests/test_metier_api.py` | Routes de la partie B, rôles et accès aux dossiers |
| `tests/test_mcp_serveur.py` | Les 3 outils, avec un vrai client MCP en HTTP |
| `tests/test_agent_chat.py` | Mémoire, confirmation, accès, pannes et injection, avec un modèle simulé |

## Problèmes fréquents

| Message | Solution |
|---|---|
| `No module named 'db'` ou `'backend'` | Se placer à la racine du dépôt |
| `No module named 'bcrypt'`, `'chromadb'`… | Activer `.venv`, puis relancer l'installation |
| `No module named 'mcp.server.fastmcp'` | `pip install "mcp<2"` |
| `agent_indisponible` | Lire la dernière ligne du terminal de l'API ; souvent un `LLM_MODEL` qui ne correspond pas au fournisseur, ou une clé absente |
| `mcp_indisponible` | Démarrer le serveur MCP |
| L'agent ne trouve rien dans les guides | Lancer `python -m rag.indexer` et vérifier `USE_RAG_STUB` |
