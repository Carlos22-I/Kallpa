"""Apoyo al diagnóstico (ADR-008): bordes de la Tabla 1 y la Tabla 13 de la NTS 213 (RM 429-2024) y flujo del panel."""
import copy
import json
from datetime import timedelta
from pathlib import Path

import pytest

from app.domain.models import HbStatus
from app.domain.services.hemoglobin import HbClassifier, HbNorm, OutOfNorm
from tests.conftest import AUTH, TODAY

NORM_FILE = Path(__file__).resolve().parents[1] / "data" / "norma_hb.json"
RAW = json.loads(NORM_FILE.read_text(encoding="utf-8"))
HB = HbClassifier(HbNorm.from_dict(RAW))
S, MO, L, N = HbStatus.SEVERA, HbStatus.MODERADA, HbStatus.LEVE, HbStatus.SIN_ANEMIA


# ---------- Tabla 1: ajuste por altura ----------

@pytest.mark.parametrize("altitude, subtract", [
    (0, 0.0), (1, 0.0), (499, 0.0),
    (500, 0.4), (999, 0.4), (1000, 0.8), (1499, 0.8), (1500, 1.1), (1999, 1.1),
    (2000, 1.4), (2499, 1.4), (2500, 1.8), (2999, 1.8), (3000, 2.1), (3499, 2.1),
    (3500, 2.5), (3999, 2.5), (4000, 2.9), (4499, 2.9), (4500, 3.3), (4999, 3.3), (5000, 4.0), (5500, 4.0),
])
def test_tabla_1_bordes_de_cada_tramo(altitude, subtract):
    assert HB.altitude_band(altitude).subtract == subtract


@pytest.mark.parametrize("altitude", [-1, 5501])
def test_tabla_1_fuera_de_rango(altitude):
    with pytest.raises(OutOfNorm):
        HB.altitude_band(altitude)


# ---------- Tabla 13: umbrales (a nivel del mar, sin ajuste) ----------

@pytest.mark.parametrize("months, hb, expected", [
    # 6 a 23 meses: severa < 7.0 · moderada 7.0–9.4 · leve 9.5–10.4 · sin anemia ≥ 10.5
    (6, 6.9, S), (6, 7.0, MO), (6, 9.4, MO), (6, 9.5, L), (6, 10.4, L), (6, 10.5, N),
    (23, 6.9, S), (23, 9.4, MO), (23, 9.5, L), (23, 10.5, N),
    # 24 a 59 meses: severa < 7.0 · moderada 7.0–9.9 · leve 10.0–10.9 · sin anemia ≥ 11.0
    (24, 6.9, S), (24, 7.0, MO), (24, 9.9, MO), (24, 10.0, L), (24, 10.9, L), (24, 11.0, N),
    (59, 6.9, S), (59, 9.9, MO), (59, 10.0, L), (59, 11.0, N),
])
def test_tabla_13_bordes_con_niveles(months, hb, expected):
    r = HB.classify(hb, 0, months)
    assert r.suggested == expected and r.anemia == (expected != N) and not r.needs_level


@pytest.mark.parametrize("months, hb, anemia", [
    (0, 13.4, True), (0, 13.5, False), (1, 13.4, True), (1, 13.5, False),   # menor de 2 meses
    (2, 9.4, True), (2, 9.5, False), (5, 9.4, True), (5, 9.5, False),       # 2 a 5 meses
])
def test_menores_de_6_meses_sin_niveles(months, hb, anemia):
    r = HB.classify(hb, 0, months)
    assert r.anemia == anemia
    assert r.suggested is (None if anemia else N)
    assert r.needs_level == anemia and "elige el nivel" in r.rule


def test_edad_fuera_de_la_tabla():
    with pytest.raises(OutOfNorm):
        HB.classify(11.0, 0, 60)


# ---------- Ajuste + umbral: casos de Abancay ----------

def test_abancay_resta_1_4_y_compara_el_valor_ajustado():
    assert HB.classify(11.9, 2377, 10).adjusted == 10.5 and HB.classify(11.9, 2377, 10).suggested == N
    r = HB.classify(11.8, 2377, 10)
    assert (r.adjustment, r.adjusted, r.suggested) == (1.4, 10.4, L)
    assert "2000–2499" in r.rule and "restar 1.4" in r.rule and "6 a 23 meses" in r.rule


def test_sector_alto_resta_1_8():
    r = HB.classify(11.9, 2612, 10)   # Tamburco
    assert (r.adjustment, r.adjusted, r.suggested) == (1.8, 10.1, L)


def test_sin_error_de_coma_flotante_en_el_borde():
    # 10.9 - 1.4 en coma flotante es 9.500000000000002; tiene que quedar en 9.5 (leve) y no pasar a otro nivel
    assert HB.classify(10.9, 2377, 10).adjusted == 9.5
    assert HB.classify(10.9, 2377, 10).suggested == L
    assert HB.classify(9.45, 0, 10).observed == 9.5   # se informa con un decimal: mitad hacia arriba


def test_la_regla_cita_la_norma():
    r = HB.classify(9.0, 2377, 30)
    assert "RM 429-2024" in r.rule and "Tabla 1" in r.rule and "Tabla 13" in r.rule
    assert "RM 429-2024" in r.norm_version


# ---------- El archivo de la norma se valida al cargar ----------

def test_archivo_con_hueco_en_la_tabla_1_falla():
    bad = copy.deepcopy(RAW)
    bad["ajuste_altitud"]["tramos"][5]["desde_m"] = 2600
    with pytest.raises(ValueError, match="Tabla 1"):
        HbNorm.from_dict(bad)


def test_archivo_con_umbrales_desordenados_falla():
    bad = copy.deepcopy(RAW)
    bad["umbrales"]["grupos"][2]["moderada_menor_a"] = 11.0
    with pytest.raises(ValueError, match="Tabla 13"):
        HbNorm.from_dict(bad)


# ---------- Flujo del panel ----------

def _kid(client, sector="Tamburco", days_old=300):
    r = client.post("/api/panel/ninos", headers=AUTH, json={
        "alias": "Sumaq", "nacimiento": (TODAY - timedelta(days=days_old)).isoformat(), "sector": sector,
        "cuidador": "mamá", "consentimiento": True})
    assert r.status_code == 201, r.json
    return r.json["id"]


def test_sugerencia_usa_la_altura_del_sector_y_no_guarda(client):
    kid = _kid(client)
    r = client.post(f"/api/panel/ninos/{kid}/hemoglobina/sugerencia", headers=AUTH, json={"hb_valor": 11.9})
    assert r.status_code == 200
    assert (r.json["altitud_msnm"], r.json["ajuste_altitud"], r.json["hb_ajustada"], r.json["sugerencia"]) == (2612, 1.8, 10.1, "leve")
    assert "sugerida" in r.json["aviso"]
    assert client.get(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH).json == []


def test_altura_de_residencia_distinta_al_sector(client):
    kid = _kid(client)
    r = client.post(f"/api/panel/ninos/{kid}/hemoglobina/sugerencia", headers=AUTH,
                    json={"hb_valor": 11.9, "altitud_msnm": 3400})
    assert (r.json["ajuste_altitud"], r.json["hb_ajustada"], r.json["sugerencia"]) == (2.1, 9.8, "leve")


def test_confirmar_la_sugerencia_actualiza_al_nino(client):
    kid = _kid(client)
    r = client.post(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH,
                    json={"hb_valor": 10.0, "estado_final": "moderada", "profesional": "Lic. Quispe"})
    assert r.status_code == 201, r.json
    reg = r.json["registro"]
    assert (reg["hb_observada"], reg["hb_ajustada"], reg["sugerencia"], reg["estado_final"], reg["corregida"]) == \
        (10.0, 8.2, "moderada", "moderada", False)
    assert reg["profesional"] == "Lic. Quispe" and reg["fecha"] == TODAY.isoformat()
    assert (r.json["nino"]["estado_hb"], r.json["nino"]["hb_valor"]) == ("moderada", 10.0)
    assert len(client.get(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH).json) == 1


def test_corregir_la_sugerencia_exige_motivo_y_queda_registrado(client):
    kid = _kid(client)
    body = {"hb_valor": 10.0, "estado_final": "leve", "profesional": "Lic. Quispe"}
    r = client.post(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH, json=body)
    assert r.status_code == 400 and "motivo" in r.json["error"]
    r = client.post(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH,
                    json={**body, "motivo": "Repetir dosaje: muestra capilar dudosa"})
    assert r.status_code == 201 and r.json["registro"]["corregida"] is True
    assert r.json["registro"]["sugerencia"] == "moderada" and r.json["nino"]["estado_hb"] == "leve"
    events = [e["evento"] for e in client.get("/api/panel/eventos", headers=AUTH).json]
    assert "HbClassificationOverridden" in events


def test_menor_de_6_meses_el_profesional_elige_el_nivel(client):
    kid = _kid(client, sector="Las Américas", days_old=100)   # ~3 meses
    s = client.post(f"/api/panel/ninos/{kid}/hemoglobina/sugerencia", headers=AUTH, json={"hb_valor": 10.5})
    assert s.json["hb_ajustada"] == 9.1 and s.json["sugerencia"] is None and s.json["requiere_nivel"] is True
    ok = client.post(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH,
                     json={"hb_valor": 10.5, "estado_final": "leve", "profesional": "Lic. Quispe"})
    assert ok.status_code == 201 and ok.json["registro"]["corregida"] is False
    # descartar una anemia que la norma marca es una corrección: pide motivo
    no = client.post(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH,
                     json={"hb_valor": 10.5, "estado_final": "sin_anemia", "profesional": "Lic. Quispe"})
    assert no.status_code == 400


def test_dosaje_antiguo_no_reemplaza_al_mas_reciente(client):
    kid = _kid(client)
    base = {"profesional": "Lic. Quispe"}
    client.post(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH,
                json={**base, "hb_valor": 12.5, "estado_final": "sin_anemia", "hb_fecha": (TODAY - timedelta(days=5)).isoformat()})
    client.post(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH,
                json={**base, "hb_valor": 10.0, "estado_final": "moderada", "hb_fecha": (TODAY - timedelta(days=40)).isoformat()})
    nino = next(r["nino"] for r in client.get("/api/panel/ninos", headers=AUTH).json if r["nino"]["id"] == kid)
    assert nino["estado_hb"] == "sin_anemia" and nino["hb_valor"] == 12.5
    hist = client.get(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH).json
    assert [h["estado_final"] for h in hist] == ["sin_anemia", "moderada"]   # del más reciente al más antiguo


@pytest.mark.parametrize("body, msg", [
    ({"hb_valor": 25, "estado_final": "leve", "profesional": "Lic. Q"}, "fuera de rango"),
    ({"hb_valor": "", "estado_final": "leve", "profesional": "Lic. Q"}, "valor de hemoglobina"),
    ({"hb_valor": 10, "estado_final": "sin_dato", "profesional": "Lic. Q"}, "clasificación final"),
    ({"hb_valor": 10, "estado_final": "moderada", "profesional": ""}, "profesional"),
    ({"hb_valor": 10, "estado_final": "moderada", "profesional": "Lic. Q", "hb_fecha": "2099-01-01"}, "futura"),
    ({"hb_valor": 10, "estado_final": "moderada", "profesional": "Lic. Q", "hb_fecha": "2001-01-01"}, "nacimiento"),
    ({"hb_valor": 10, "estado_final": "moderada", "profesional": "Lic. Q", "altitud_msnm": 9000}, "Altura"),
])
def test_validaciones_del_registro(client, body, msg):
    r = client.post(f"/api/panel/ninos/{_kid(client)}/hemoglobina", headers=AUTH, json=body)
    assert r.status_code == 400 and msg in r.json["error"]


def test_hemoglobina_requiere_token_y_nino_existente(client):
    kid = _kid(client)
    assert client.post(f"/api/panel/ninos/{kid}/hemoglobina/sugerencia", json={"hb_valor": 10}).status_code == 401
    assert client.post("/api/panel/ninos/nin_x/hemoglobina/sugerencia", headers=AUTH, json={"hb_valor": 10}).status_code == 404
    assert client.get("/api/panel/ninos/nin_x/hemoglobina", headers=AUTH).status_code == 404


def test_todos_los_sectores_tienen_altura(client):
    sectores = client.get("/api/config").json["sectores"]
    assert sectores and all(2000 <= s["altitud_msnm"] <= 3000 for s in sectores)


def test_historial_trae_el_umbral_de_la_edad_para_el_grafico(client):
    kid = _kid(client)   # ~10 meses: grupo 6 a 23 meses
    client.post(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH,
                json={"hb_valor": 10.0, "estado_final": "moderada", "profesional": "Lic. Quispe"})
    hist = client.get(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH).json
    assert hist[0]["umbral_sin_anemia"] == 10.5
