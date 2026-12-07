import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.domain.models import Child, DetectedFood, Food, GeoPoint, HbStatus, Meal, SupplementLog, local_date
from app.domain.services.nutrition import (TIP_NO_OFFAL, TIP_UNDER_6, build_items, evaluate_meal, meal_verdict,
                                           rich_suggestion)
from app.domain.services.recommender import main_source, recipe_iron, recommend
from app.domain.services.risk import adherence, adherence_trend, score_child
from app.domain.services.routing import plan_visits

T = date(2026, 11, 22)
CAT = {f.id: f for f in [
    Food("sangrecita", "Sangrecita", ("sangrecita",), 29.5, True, "animal_hierro", 30),
    Food("arroz", "Arroz", ("arroz",), 0.2, False, "cereal", 80),
    Food("naranja", "Naranja", ("naranja",), 0.1, False, "fruta", 100, vitamin_c=True),
    Food("te", "Té", ("te",), 0.0, False, "bebida", 150, inhibitor=True),
    Food("pollo", "Pollo", ("pollo",), 1.2, True, "animal", 40),
]}


def kid(months=10, **kw):
    return Child("Killa", T - timedelta(days=int(months * 30.5) + 3), "Las Américas", **kw)


def test_edad_y_referencia_de_hierro():
    assert kid(8).age_months(T) == 8
    assert kid(8).daily_iron_reference_mg(T) == 11.0
    assert kid(20).daily_iron_reference_mg(T) == 7.0
    assert kid(3).daily_iron_reference_mg(T) == 0.0


def test_ia_propone_alimento_fuera_de_catalogo_se_ignora_y_gramos_se_acotan():
    items = build_items((DetectedFood("sangrecita", 30), DetectedFood("inventado", 50), DetectedFood("arroz", 9999)), CAT)
    assert [i.food_id for i in items] == ["sangrecita", "arroz"]
    assert items[0].iron_mg == pytest.approx(8.85)
    assert items[1].grams == 400


def test_plato_ideal_obtiene_puntaje_alto():
    items = build_items((DetectedFood("sangrecita", 30), DetectedFood("arroz", 80), DetectedFood("naranja", 100)), CAT)
    ev = evaluate_meal(items, CAT, 11.0, "espesa")
    assert ev["score"] >= 90 and not ev["tips"]


def test_te_penaliza_y_genera_consejo():
    base = build_items((DetectedFood("sangrecita", 30), DetectedFood("naranja", 100)), CAT)
    con_te = base + build_items((DetectedFood("te", 150),), CAT)
    a, b = evaluate_meal(base, CAT, 11, "espesa"), evaluate_meal(con_te, CAT, 11, "espesa")
    assert b["score"] < a["score"] and b["absorbable_iron_mg"] < a["absorbable_iron_mg"]
    assert any("infusiones" in t for t in b["tips"])


def test_sopa_sin_fuente_animal():
    ev = evaluate_meal(build_items((DetectedFood("arroz", 80),), CAT), CAT, 7, "sopa")
    assert ev["score"] < 30 and len(ev["tips"]) == 3


def test_plato_vacio():
    assert evaluate_meal([], CAT, 7)["score"] == 0


def logs(days_given, child_id="x"):
    return [SupplementLog(child_id, T - timedelta(days=d), True) for d in days_given]


def test_adherencia():
    adh, since = adherence(logs(range(7)), T)
    assert adh == pytest.approx(0.5) and since == 0
    assert adherence([], T)[1] == 999


def test_prioridad_explicable_mayor_para_quien_abandona():
    meals = []
    c1, c2 = kid(9, hb_status=HbStatus.MODERADA), kid(9, hb_status=HbStatus.MODERADA)
    s_bien, _, _ = score_child(c1, meals, logs(range(14)), T)
    s_aband, reasons, m = score_child(c2, meals, logs(range(8, 14)), T)
    assert s_aband > s_bien
    assert any("Sin registrar el suplemento" in r for r in reasons)
    assert m["dias_sin_registro"] == 8


def test_sin_anemia_y_buena_dieta_baja_prioridad():
    c = kid(30, hb_status=HbStatus.SIN_ANEMIA)
    meals = [Meal(c.id, [], score=90, created_at=datetime.now(timezone.utc))]
    s, _, _ = score_child(c, meals, [], date.today())
    assert s < 15


def test_control_vencido_y_molestias_suman():
    c = kid(15, hb_status=HbStatus.LEVE, next_control=T - timedelta(days=5))
    l = logs(range(14)) + [SupplementLog(c.id, T - timedelta(days=1), True, "vomitó un poco")]
    _, reasons, _ = score_child(c, [], l, T)
    assert any("Control vencido" in r for r in reasons) and any("molestias" in r for r in reasons)


def test_tendencia_detecta_abandono():
    tr = adherence_trend(logs(range(8, 21)), T)
    assert tr[0] == 1.0 and tr[-1] < 0.2
    assert adherence_trend([], T) == []


def test_ruta_visitas_no_peor_que_linea_base():
    import random

    random.seed(3)
    pts = [(f"n{i}", GeoPoint(-13.62 - random.random() * 0.03, -72.87 - random.random() * 0.03)) for i in range(10)]
    r = plan_visits(GeoPoint(-13.6318, -72.8752), pts, 8)
    assert len(r.stops) == 8 and r.total_km <= r.baseline_km


def test_recomendador_respeta_edad_y_prioriza_hierro():
    recipes = [{"id": "a", "nombre": "A", "ingredientes": {"sangrecita": 30}, "acompanar": "naranja", "edad_min_meses": 6},
               {"id": "b", "nombre": "B", "ingredientes": {"arroz": 80}, "acompanar": "naranja", "edad_min_meses": 6},
               {"id": "c", "nombre": "C", "ingredientes": {"sangrecita": 30}, "acompanar": "naranja", "edad_min_meses": 24}]
    out = recommend(recipes, CAT, 10, 8.0, set())
    assert out[0]["id"] == "a" and all(r["id"] != "c" for r in out)


def test_fecha_local_peru():
    # 02:00 UTC del 23 = 21:00 del 22 en Lima
    assert local_date(datetime(2026, 11, 23, 2, 0, tzinfo=timezone.utc)) == date(2026, 11, 22)


# --- Puntaje "Plato con hierro": textos, orden de consejos y edad (P6) ---
CAT2 = {**CAT, **{f.id: f for f in [
    Food("papa", "Papa", ("papa",), 0.5, False, "tuberculo", 100),
    Food("lechuga", "Lechuga", ("lechuga",), 1.0, False, "verdura", 15),
    Food("tomate", "Tomate", ("tomate",), 0.3, False, "verdura", 30, vitamin_c=True),
    Food("pepino", "Pepino", ("pepino",), 0.3, False, "verdura", 20),
    Food("leche", "Leche", ("leche",), 0.1, False, "lacteo", 150, inhibitor=True),
    Food("gaseosa", "Gaseosa", ("gaseosa",), 0.0, False, "bebida", 200, sugary=True),
    Food("huevo", "Huevo", ("huevo",), 1.8, False, "animal", 50),
]}}


def plato(*pares, cons="espesa", ref=7.0, edad=None):
    items = build_items(tuple(DetectedFood(i, g) for i, g in pares), CAT2)
    return evaluate_meal(items, CAT2, ref, cons, edad)


def suma_razones(ev):
    return sum(int(m.group(1)) for r in ev["reasons"] if (m := re.search(r"\(([+-]\d+)\)$", r)))


def test_pollo_a_la_brasa_con_ensalada_no_dice_preparacion_espesa():
    """El caso de la captura (82/100): un segundo no es una "preparación espesa para el estómago pequeño"."""
    ev = plato(("pollo", 90), ("papa", 100), ("lechuga", 30), ("tomate", 40), ("pepino", 30), edad=20)
    assert ev["score"] == 82
    assert not any("estómago" in r for r in ev["reasons"])
    assert any(r.startswith("Es un segundo, puré o papilla, no una sopa") for r in ev["reasons"])
    assert ev["tips"][0] == ("Para más hierro, cambia un poco de pollo por 2 cucharadas de hígado de pollo o sangrecita, "
                             "o súmalas al plato.")
    assert meal_verdict(ev["score"]) == "Buen plato, puede tener más hierro"


@pytest.mark.parametrize("pares,cons", [
    ((("pollo", 90), ("papa", 100), ("tomate", 40)), "espesa"),
    ((("sangrecita", 30), ("arroz", 80), ("naranja", 100)), "espesa"),
    ((("arroz", 80), ("leche", 150)), "sopa"),
    ((("sangrecita", 10), ("gaseosa", 200)), "desconocida"),
    ((("huevo", 50), ("papa", 100)), "desconocida"),
])
def test_las_razones_suman_el_puntaje(pares, cons):
    ev = plato(*pares, cons=cons)
    assert max(0, suma_razones(ev)) == ev["score"]        # el puntaje no baja de 0


def test_consejos_ordenados_por_lo_que_mas_suma():
    ev = plato(("arroz", 80), ("te", 150), cons="sopa")
    assert ev["tips"][0].startswith("Agrega 2 cucharadas")          # +25 y más cobertura
    assert len(ev["tips"]) == 3 and TIP_NO_OFFAL not in ev["tips"]      # el de menos puntos queda fuera


def test_inhibidor_dice_lo_que_se_tomo():
    leche = plato(("sangrecita", 30), ("naranja", 100), ("leche", 150))
    assert any(r.startswith("Tomó leche con la comida") for r in leche["reasons"])
    assert "Da la leche lejos del almuerzo (al menos 1 hora)." in leche["tips"]
    te = plato(("sangrecita", 30), ("naranja", 100), ("te", 150))
    assert any(r.startswith("Tomó té, café o mate con la comida") for r in te["reasons"])


def test_gaseosa_resta_y_sugiere_agua():
    base = plato(("sangrecita", 30), ("naranja", 100))
    con = plato(("sangrecita", 30), ("naranja", 100), ("gaseosa", 200))
    assert con["score"] == base["score"] - 5
    assert any("gaseosa" in t for t in con["tips"])
    assert con["absorbable_iron_mg"] == base["absorbable_iron_mg"]   # no es inhibidor


def test_huevo_solo_recibe_consejo_propio():
    ev = plato(("huevo", 50), ("papa", 100))
    assert ev["tips"][0].startswith("El huevo es nutritivo")


def test_porcion_chica_de_sangrecita_sugiere_subirla():
    ev = plato(("sangrecita", 5), ("naranja", 100), ref=11.0)
    assert ev["tips"][0].startswith("Sube a 2 cucharadas")
    assert not any(t.startswith("Sube") for t in plato(("sangrecita", 30), ("naranja", 100))["tips"])


def test_porcion_completa_que_no_alcanza_tambien_da_consejo():
    higado = Food("higado_res", "Hígado de res", ("higado",), 5.4, True, "animal_hierro", 30)
    items = build_items((DetectedFood("higado_res", 30), DetectedFood("naranja", 100)), {**CAT2, "higado_res": higado})
    ev = evaluate_meal(items, {**CAT2, "higado_res": higado}, 11.0, "espesa", 8)
    assert ev["score"] < 90 and ev["tips"][0].startswith("Para su edad aún le falta hierro")


def test_menor_de_6_meses_primero_lactancia():
    ev = plato(("sangrecita", 30), ("arroz", 80), edad=4)
    assert ev["tips"][0] == TIP_UNDER_6


@pytest.mark.parametrize("edad,inicio", [(7, "A esta edad sírvelo aplastado"), (10, "A esta edad sírvelo picado"),
                                         (20, None)])
def test_textura_segun_edad_solo_si_hay_espacio(edad, inicio):
    ev = plato(("sangrecita", 30), ("arroz", 80), ("naranja", 100), ref=11.0, edad=edad)
    textura = [t for t in ev["tips"] if t.startswith("A esta edad")]
    assert textura == ([] if inicio is None else [textura[0]]) and (inicio is None or textura[0].startswith(inicio))



def test_textura_no_desplaza_consejos_de_hierro():
    tips = plato(("arroz", 80), ("te", 150), edad=7)["tips"]       # animal, té y vitamina C pesan más
    assert len(tips) == 3 and not any(t.startswith("A esta edad") for t in tips)


def test_veredicto_por_puntaje():
    assert [meal_verdict(s) for s in (95, 82, 50, 10)] == [
        "¡Excelente plato con hierro!", "Buen plato, puede tener más hierro", "Le falta hierro", "Muy poco hierro"]
    assert meal_verdict(0, has_items=False) == "No se reconocieron alimentos"


# --- Sin sesgo hacia un solo alimento: sugerencias según el plato y que rotan ---
def test_sugerencia_va_con_lo_que_hay_en_el_plato():
    assert rich_suggestion({"pollo", "papa"}) == "hígado de pollo o sangrecita"
    assert rich_suggestion({"carne_res"}) == "bazo, hígado o bofe de res"
    assert "menestras" in rich_suggestion({"lentejas", "arroz"})


def test_sugerencia_rota_y_no_es_siempre_sangrecita():
    vistas = {rich_suggestion({"arroz"}, dia) for dia in range(6)}
    assert len(vistas) == 6
    assert sum("sangrecita" in v for v in vistas) == 2                 # 2 de 6 días, no siempre
    assert "sangrecita" not in rich_suggestion({"sangrecita"}, 0)      # no sugiere lo que ya comió


def test_sin_fuente_animal_ofrece_alternativa_sin_menudencias():
    ev = plato(("papa", 100), ("naranja", 100))
    assert TIP_NO_OFFAL in ev["tips"]


# --- Recetas: variadas, explicadas y con datos válidos ---
RECETAS = json.loads((Path(__file__).resolve().parent.parent / "data" / "recetas.json").read_text(encoding="utf-8"))["recetas"]
ALIMENTOS = {a["id"] for a in json.loads((Path(__file__).resolve().parent.parent / "data" / "alimentos.json")
                                         .read_text(encoding="utf-8"))["alimentos"]}


def test_recetas_usan_alimentos_del_catalogo():
    assert len(RECETAS) >= 20 and len({r["id"] for r in RECETAS}) == len(RECETAS)
    for r in RECETAS:
        assert set(r["ingredientes"]) <= ALIMENTOS and r["acompanar"] in ALIMENTOS, r["id"]


@pytest.fixture(scope="module")
def catalogo():
    from app.infrastructure.adapters import JsonFoodCatalog
    data = Path(__file__).resolve().parent.parent / "data"
    return JsonFoodCatalog(data / "alimentos.json", data / "recetas.json").by_id()


def test_recetas_no_repiten_fuente_de_hierro(catalogo):
    out = recommend(RECETAS, catalogo, 18, 5.0, set(), k=4)
    fuentes = [main_source(r, catalogo) for r in out]
    assert len(set(fuentes)) == 4 and all(r["motivo"] for r in out)


def test_recetas_cambian_segun_el_dia(catalogo):
    listas = {tuple(r["id"] for r in recommend(RECETAS, catalogo, 18, 5.0, set(), day=d)) for d in range(10)}
    assert len(listas) >= 3


def test_recetas_evitan_lo_que_repitio_en_la_semana(catalogo):
    base = recommend(RECETAS, catalogo, 18, 5.0, set(), day=1)
    top = main_source(base[0], catalogo)
    otra = recommend(RECETAS, catalogo, 18, 5.0, set(), day=1, eaten_week={top: 5})
    assert main_source(otra[0], catalogo) != top
    assert any(r["motivo"].startswith("Esta semana no comió") for r in otra)


def test_recetas_respetan_edad(catalogo):
    for r in recommend(RECETAS, catalogo, 7, 5.0, set(), k=10):
        assert r["edad_min_meses"] <= 7


def test_recetas_incluyen_una_sin_menudencias(catalogo):
    for d in range(7):
        out = recommend(RECETAS, catalogo, 18, 5.0, set(), day=d)
        assert any(catalogo[main_source(r, catalogo)].group != "animal_hierro" for r in out)


def test_motivo_de_la_semana_solo_con_historial(catalogo):
    nuevos = recommend(RECETAS, catalogo, 18, 7.0, set(), day=3)
    assert not any(r["motivo"].startswith("Esta semana") for r in nuevos)


def test_plato_con_brocoli_y_pimiento_ya_tiene_vitamina_c():
    """Caso real (6/12): pollo, arroz, choclo, brócoli y pimiento. Sin brócoli ni pimiento en el catálogo,
    la app pedía "acompaña con naranja" a un plato que ya tenía vitamina C."""
    from app.infrastructure.adapters import JsonFoodCatalog

    data = Path(__file__).resolve().parents[1] / "data"
    cat = JsonFoodCatalog(data / "alimentos.json", data / "recetas.json").by_id()
    assert cat["brocoli"].vitamin_c and cat["pimiento"].vitamin_c
    items = build_items((DetectedFood("pollo", 75), DetectedFood("arroz", 90), DetectedFood("brocoli", 45),
                         DetectedFood("choclo", 30), DetectedFood("pimiento", 30)), cat)
    ev = evaluate_meal(items, cat, 7.0, "espesa", 18)
    assert ev["score"] >= 70
    assert not any("naranja" in t for t in ev["tips"])
    assert ev["tips"][0].startswith("Para más hierro, cambia un poco de pollo por 2 cucharadas")


def test_consejo_para_plato_con_pollo_y_arroz_varia():
    """Un plato con pollo no debe recibir siempre "cambia un poco de pollo por hígado": rota entre menudencia,
    una carne con más hierro y menestra en lugar de parte del arroz."""
    from app.infrastructure.adapters import JsonFoodCatalog

    data = Path(__file__).resolve().parents[1] / "data"
    cat = JsonFoodCatalog(data / "alimentos.json", data / "recetas.json").by_id()
    items = build_items((DetectedFood("pollo", 75), DetectedFood("arroz", 90), DetectedFood("tomate", 30)), cat)
    vistos = {evaluate_meal(items, cat, 7.0, "espesa", 18, r)["tips"][0] for r in range(6)}
    assert len(vistos) == 3
    assert any("carne de res, alpaca o charqui" in t for t in vistos)
    assert any("Cambia parte del arroz por lentejas" in t for t in vistos)
