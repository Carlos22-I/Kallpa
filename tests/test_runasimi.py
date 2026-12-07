"""Modo runasimi de la app familiar: consejos y recetas en quechua, lo técnico y médico en castellano."""
from itertools import combinations
from pathlib import Path

import pytest

from app.api import runasimi
from app.domain.models import DetectedFood, SupplementLog
from app.domain.services.nutrition import build_items, evaluate_meal, meal_verdict
from app.domain.services.recommender import recommend
from app.infrastructure.adapters import JsonFoodCatalog

DATA = Path(__file__).resolve().parents[1] / "data"
CATALOG = JsonFoodCatalog(DATA / "alimentos.json", DATA / "recetas.json")
CAT = CATALOG.by_id()


def all_tips() -> set[str]:
    """Todos los consejos que el dominio puede generar: alimentos de 1 y 2 en 2, consistencias, edades y rotación."""
    tips: set[str] = set()
    singles = [(f,) for f in CAT]
    pairs = list(combinations(sorted(CAT), 2))
    for foods in singles + pairs:
        for grams in (10, 40):
            items = build_items(tuple(DetectedFood(f, grams) for f in foods), CAT)
            for consistency in ("espesa", "sopa", "desconocida"):
                for age in (4, 7, 10, 24):
                    for rotation in range(6):
                        tips.update(evaluate_meal(items, CAT, 7.0, consistency, age, rotation)["tips"])
    tips.update(evaluate_meal([], CAT, 7.0)["tips"])
    return tips


def test_todo_consejo_posible_tiene_traduccion():
    tips = all_tips()
    assert len(tips) > 15
    missing = [t for t in tips if runasimi.tip(t) == t]
    assert not missing, missing


def test_todo_motivo_de_receta_tiene_traduccion_y_toda_receta_sus_pasos():
    recipes = CATALOG.recipes()
    assert all(r.get("pasos_qu") for r in recipes)
    reasons = set()
    for age in (6, 9, 12, 36):
        for missing in (0.0, 1.0, 5.0):
            for eaten in (set(), {"sangrecita", "papa"}):
                for week in ({}, {"higado_pollo": 3}, {"sangrecita": 2, "bazo": 1}):
                    for day in range(5):
                        for r in recommend(recipes, CAT, age, missing, eaten, k=5, eaten_week=week, day=day):
                            reasons.add(r["motivo"])
    missing_qu = [m for m in reasons if runasimi.recipe_reason(m) == m]
    assert not missing_qu, missing_qu


def test_titulares_del_plato():
    for score in (0, 30, 50, 80, 95):
        es = meal_verdict(score, True)
        assert runasimi.verdict(es) != es
    assert runasimi.verdict(meal_verdict(0, False)) == "Mana mikunakuna riqsikurqachu"


def test_los_alimentos_y_las_cifras_no_se_traducen():
    qu = runasimi.tip("Para más hierro, cambia un poco de pollo por 2 cucharadas de hígado de pollo o sangrecita, "
                      "o súmalas al plato.")
    assert "hígado de pollo utaq sangrecita" in qu and "hierro" in qu
    assert "(~1.2 mg hierro)" in runasimi.recipe_reason("Cubre lo que le falta hoy (~1.2 mg de hierro).")


def test_texto_desconocido_queda_en_castellano():
    assert runasimi.tip("Un consejo nuevo sin traducir.") == "Un consejo nuevo sin traducir."
    assert runasimi.recipe({"pasos": "Cocina."})["pasos"] == "Cocina."


def test_api_en_quechua_traduce_consejos_y_recetas_pero_no_lo_tecnico(client, family):
    es = client.post(f"/api/familias/{family}/comidas", data={"descripcion": "arroz con huevo"}).json
    qu = client.post(f"/api/familias/{family}/comidas?idioma=qu", data={"descripcion": "arroz con huevo"}).json
    assert qu["veredicto"] != es["veredicto"]
    assert qu["consejos"] and qu["consejos"] != es["consejos"]
    assert not set(qu["consejos"]) & set(es["consejos"])          # ninguno quedó en castellano
    # Técnico: razones del puntaje, cifras y alimentos quedan igual
    assert qu["razones"] == es["razones"] and qu["puntaje"] == es["puntaje"]
    assert [a["nombre"] for a in qu["alimentos"]] == [a["nombre"] for a in es["alimentos"]]

    s_es = client.get(f"/api/familias/{family}").json
    s_qu = client.get(f"/api/familias/{family}?idioma=qu").json
    assert s_qu["recetas"][0]["pasos"] != s_es["recetas"][0]["pasos"]
    assert s_qu["recetas"][0]["nombre"] == s_es["recetas"][0]["nombre"]
    assert s_qu["nino"]["estado_hb_texto"] == s_es["nino"]["estado_hb_texto"]      # médico: sin traducir
    assert s_qu["comidas_hoy"][0]["consejos"] == qu["consejos"]


@pytest.mark.parametrize("nota", ["aqtun", "wiksan nanan", "qicha hapirun", "hampita mana munanchu"])
def test_molestia_escrita_en_quechua_avisa_al_personal(nota):
    from datetime import date
    assert SupplementLog("c1", date(2026, 12, 6), True, nota).has_side_effect


def test_nota_sin_molestia_no_avisa():
    from datetime import date
    assert not SupplementLog("c1", date(2026, 12, 6), True, "allinmi, ukyarqa banana jugowan").has_side_effect


def test_pagina_familiar_carga_el_diccionario(client):
    html = client.get("/familia").get_data(as_text=True)
    assert "/static/js/i18n.js" in html and 'id="idioma"' in html
    js = client.get("/static/js/i18n.js").get_data(as_text=True)
    assert "Runasimi" in html and "Castellano" in js
