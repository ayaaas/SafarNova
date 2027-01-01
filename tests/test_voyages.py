"""Création d'un voyage et enregistrement d'un programme validé, par l'API et par l'assistant."""
import pytest

from backend.agent import agent, rag_stub
from db.models_voyage import Reservation
from metier.reservations import ranger_reservations
from shared import llm
from tests.test_agent_chat import ANAS, HIND, api, dans, decider, dire, modele, sessions  # noqa: F401 → fixtures partagées

NOUVEAU = {"X-Dev-User-Id": "9"}                                # → voyageur du seed, ici sans voyage à ces dates
CONSEILLER = {"X-Dev-User-Id": "11"}
SEJOUR = {"destination": "lisbonne", "date_debut": dans(100), "date_fin": dans(102), "nb_voyageurs": 2, "budget_mad": 8000}
PROGRAMME = ("generer_itineraire", {"destination": "lisbonne", "nb_jours": 3})


def valider(**changements):
    return ("enregistrer_voyage", {"date_debut": dans(100), "nb_voyageurs": 2, "budget_mad": 8000, **changements})


def voyages(api, entetes=NOUVEAU):  # noqa: F811
    return api.get("/api/voyages", headers=entetes).json()


def test_creer_un_voyage(api):  # noqa: F811
    reponse = api.post("/api/voyages", json=SEJOUR, headers=NOUVEAU)
    assert reponse.status_code == 201, reponse.text
    voyage = reponse.json()
    assert voyage["titre"] == "Lisbonne — 3 jours" and voyage["budget_mad"] == 8000 and voyage["itineraires"] == []
    assert voyage["id"] in {v["id"] for v in voyages(api)}
    assert api.get(f"/api/voyages/{voyage['id']}", headers=ANAS).status_code == 403
    assert api.post("/api/voyages", json=SEJOUR, headers=CONSEILLER).status_code == 403


@pytest.mark.parametrize("changement, statut", [
    ({"date_fin": dans(99)}, 400), ({"date_debut": dans(-1)}, 400), ({"date_fin": dans(200)}, 400),
    ({"destination": "paris"}, 400), ({"nb_voyageurs": 0}, 422), ({"budget_mad": -5}, 422)])
def test_voyage_invalide(api, changement, statut):  # noqa: F811
    avant = len(voyages(api))
    assert api.post("/api/voyages", json={**SEJOUR, **changement}, headers=NOUVEAU).status_code == statut
    assert len(voyages(api)) == avant


def test_reservation_deja_faite_rangee_dans_le_voyage(api):  # noqa: F811
    reservation = {"reference_offre": "OFF-1001", "date_debut": dans(100), "date_fin": dans(102), "nb_voyageurs": 2}
    assert api.post("/api/reservations", json=reservation, headers=NOUVEAU).status_code == 201
    voyage = api.post("/api/voyages", json=SEJOUR, headers=NOUVEAU).json()
    assert [r["reference_offre"] for r in voyage["reservations"]] == ["OFF-1001"] and voyage["cout_total_mad"] == 1240
    assert voyage["budget_mad"] == 8000 and len([v for v in voyages(api) if v["date_debut"] == dans(100)]) == 1  # → pas de doublon


def test_programme_valide_puis_enregistre(api, modele):  # noqa: F811
    avant = len(voyages(api))
    plan = dire(api, modele, "Trois jours à Lisbonne", [PROGRAMME], "Voici un programme.", entetes=NOUVEAU)
    action = dire(api, modele, "Je valide ce programme", [valider()], conversation=plan["conversation_id"], entetes=NOUVEAU)
    assert "nouveau voyage « Lisbonne — 3 jours »" in action["reponse"] and len(voyages(api)) == avant  # → rien avant le oui
    fin = decider(api, action, entetes=NOUVEAU).json()
    assert "C'est enregistré" in fin["reponse"]
    voyage = next(v for v in voyages(api) if v["date_debut"] == dans(100))
    detail = api.get(f"/api/voyages/{voyage['id']}", headers=NOUVEAU).json()
    assert detail["itineraire"] == plan["itineraire"] and detail["date_fin"] == dans(102)
    assert decider(api, action, entetes=NOUVEAU).status_code == 409                    # → un double clic ne crée qu'un voyage


def test_programme_refuse(api, modele):  # noqa: F811
    avant = len(voyages(api))
    action = dire(api, modele, "Trois jours, je valide", [PROGRAMME, valider()], entetes=NOUVEAU)
    decider(api, action, "refuser", entetes=NOUVEAU)
    assert len(voyages(api)) == avant


def test_programme_range_dans_un_voyage_existant(api, modele):  # noqa: F811
    avant = len(voyages(api, ANAS))
    action = dire(api, modele, "Trois jours à Lisbonne, je valide", [PROGRAMME, valider(date_debut=dans(44))])
    assert "dans votre voyage «" in action["reponse"]
    decider(api, action)
    assert len(voyages(api, ANAS)) == avant and api.get("/api/voyages/1", headers=ANAS).json()["itineraire"]


def test_sans_programme_ou_date_passee(api, modele):  # noqa: F811
    reponse = dire(api, modele, "Enregistre", [valider()], "Quel programme ?", entetes=NOUVEAU)
    assert reponse["outils_appeles"][0]["statut"] == "erreur" and reponse["action_en_attente"] is None
    reponse = dire(api, modele, "Enregistre pour hier", [PROGRAMME, valider(date_debut=dans(-1))], "À quelle date ?", entetes=NOUVEAU)
    assert reponse["action_en_attente"] is None


def test_reglage_du_modele_explique(monkeypatch):
    for nom, valeur in {"LLM_PROVIDER": "mistralai", "LLM_MODEL": "ministral-14b-latest", "MISTRAL_API_KEY": "",
                        "GROQ_API_KEY": "cle-secrete", "GOOGLE_API_KEY": ""}.items():
        monkeypatch.setenv(nom, valeur)
    with pytest.raises(llm.ModeleMalConfigure) as erreur:
        llm.get_llm()
    assert "MISTRAL_API_KEY est vide" in str(erreur.value) and "LLM_PROVIDER=groq" in str(erreur.value)
    assert "cle-secrete" not in str(erreur.value)


@pytest.mark.parametrize("code, attendu", [(401, "refuse la clé"), (404, "LLM_MODEL"), (500, "momentanément")])
def test_panne_du_modele_expliquee(api, modele, code, attendu):  # noqa: F811
    panne = RuntimeError("détail technique")
    panne.status_code = code
    reponse = dire(api, modele, "Bonjour", panne, statut=503)
    assert attendu in reponse["detail"] and "technique" not in reponse["detail"]
    assert agent._explication(panne, True).startswith("La limite gratuite")


# --- Une réservation va dans un voyage de sa ville ---

def reserver(api, titre, debut, fin, entetes=NOUVEAU):  # noqa: F811
    offres = {o["titre"]: o["reference"] for o in api.get("/api/offres/catalogue", headers=CONSEILLER).json()}
    reponse = api.post("/api/reservations", headers=entetes, json={
        "reference_offre": offres[titre], "date_debut": dans(debut), "date_fin": dans(fin), "nb_voyageurs": 2})
    assert reponse.status_code == 201, reponse.text
    return reponse.json()["reference_reservation"]


def contenu(api, entetes=NOUVEAU):  # noqa: F811
    """{titre du voyage: [titres des réservations]} pour les voyages à plus de 90 jours."""
    details = [api.get(f"/api/voyages/{v['id']}", headers=entetes).json() for v in voyages(api, entetes) if v["date_debut"] > dans(90)]
    return {d["titre"]: [r["titre"] for r in d["reservations"]] for d in details}


def test_deux_villes_aux_memes_dates_font_deux_voyages(api):  # noqa: F811
    reserver(api, "Pension Graça", 100, 103)
    reserver(api, "Hôtel Malabata", 100, 103)
    assert contenu(api) == {"Lisbonne — 4 jours": ["Pension Graça"], "Tanger — 4 jours": ["Hôtel Malabata"]}


def test_meme_ville_a_la_suite_prolonge_le_voyage(api):  # noqa: F811
    reserver(api, "Visite de la kasbah", 101, 101)
    reserver(api, "Hôtel Malabata", 100, 103)
    assert contenu(api) == {"Tanger — 4 jours": ["Visite de la kasbah", "Hôtel Malabata"]}


def test_voyage_a_deux_villes_garde_ses_reservations(api):  # noqa: F811
    bennani = {"X-Dev-User-Id": "3"}
    reserver(api, "Atelier de tissage traditionnel", 32, 32, bennani)
    assert [v["id"] for v in voyages(api, bennani)] == [3]                              # → « Fès et Chefchaouen en famille »


def test_modifier_les_dates_deplace_le_voyage(api):  # noqa: F811
    reference = reserver(api, "Hôtel Malabata", 100, 103)
    assert api.patch(f"/api/reservations/{reference}", headers=NOUVEAU,
                     json={"date_debut": dans(120), "date_fin": dans(121)}).status_code == 200
    assert contenu(api) == {"Tanger — 2 jours": ["Hôtel Malabata"]}


def test_ranger_une_base_existante(api, sessions):  # noqa: F811
    reserver(api, "Pension Graça", 100, 103)
    reference = reserver(api, "Hôtel Malabata", 100, 103)
    with sessions() as db:
        lisbonne = db.get(Reservation, "RSV-3021").voyage_id
        db.get(Reservation, reference).voyage_id = lisbonne                             # → ancien rangement
        db.commit()
        assert ranger_reservations(db) == 1 and ranger_reservations(db) == 0
    assert contenu(api)["Tanger — 4 jours"] == ["Hôtel Malabata"]


# --- Itinéraire créé depuis le voyage ---

def test_itineraire_cree_pour_le_voyage(api):  # noqa: F811
    voyage = api.post("/api/voyages", json=SEJOUR, headers=NOUVEAU).json()
    assert api.post(f"/api/voyages/{voyage['id']}/itineraire", headers=ANAS).status_code == 403
    reponse = api.post(f"/api/voyages/{voyage['id']}/itineraire", headers=NOUVEAU)
    assert reponse.status_code == 201 and len(reponse.json()["itineraire"]["jours"]) == 3
    assert api.get(f"/api/voyages/{voyage['id']}", headers=NOUVEAU).json()["itineraire"] == reponse.json()["itineraire"]


def test_itineraire_impossible_explique(api, monkeypatch):  # noqa: F811
    voyage = api.post("/api/voyages", json={**SEJOUR, "destination": "tanger"}, headers=NOUVEAU).json()
    reponse = api.post(f"/api/voyages/{voyage['id']}/itineraire", headers=NOUVEAU)
    assert reponse.status_code == 400 and "USE_RAG_STUB" in reponse.json()["detail"]

    def panne(_):
        raise RuntimeError("Error code: 429 secret")
    monkeypatch.setattr(rag_stub, "generer_itineraire", panne)
    reponse = api.post(f"/api/voyages/{voyage['id']}/itineraire", headers=NOUVEAU)
    assert reponse.status_code == 503 and "limite gratuite" in reponse.json()["detail"]
