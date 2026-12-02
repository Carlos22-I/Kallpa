"""ADR-010: sesión del panel firmada, con vencimiento verificado en el servidor."""
from app.api.sesion import PanelSessions
from tests.conftest import AUTH


def _open(client):
    r = client.post("/api/panel/sesion", headers=AUTH)
    assert r.status_code == 201
    return r.json


def test_ingreso_con_token_devuelve_sesion_de_8_horas_y_30_min_de_inactividad(client):
    s = _open(client)
    assert s["duracion_s"] == 8 * 3600 and s["inactividad_min"] == 30
    assert client.get("/api/panel/resumen", headers={"X-Panel-Session": s["sesion"]}).status_code == 200


def test_ingreso_sin_token_o_con_token_incorrecto(client):
    assert client.post("/api/panel/sesion").status_code == 401
    assert client.post("/api/panel/sesion", headers={"X-Panel-Token": "x"}).status_code == 401


def test_una_sesion_no_puede_renovarse_a_si_misma(client):
    s = _open(client)
    assert client.post("/api/panel/sesion", headers={"X-Panel-Session": s["sesion"]}).status_code == 401


def test_sesion_vencida_se_rechaza_con_su_codigo(client, app):
    s = _open(client)
    sesiones = app.extensions["kallpa_sesiones"]
    real = sesiones.now
    sesiones.now = lambda: real() + 8 * 3600 + 1
    r = client.get("/api/panel/resumen", headers={"X-Panel-Session": s["sesion"]})
    assert r.status_code == 401 and r.json["codigo"] == "sesion_vencida"


def test_sesion_falsificada_o_mal_formada(client):
    s = _open(client)
    exp, _, sig = s["sesion"].partition(".")
    for fake in [f"{int(exp) + 9999}.{sig}", f"{exp}.{'0' * 64}", "abc", "", "1.2.3"]:
        assert client.get("/api/panel/resumen", headers={"X-Panel-Session": fake}).status_code == 401


def test_cambiar_el_token_invalida_las_sesiones():
    a, b = PanelSessions("token-1", 8, now=lambda: 1000), PanelSessions("token-2", 8, now=lambda: 1000)
    s, exp = a.issue()
    assert exp == 1000 + 8 * 3600
    assert a.check(s) == "ok" and b.check(s) == "invalida"


def test_limite_exacto_de_la_sesion():
    t = [0.0]
    ps = PanelSessions("k", 1, now=lambda: t[0])
    s, exp = ps.issue()
    t[0] = exp - 1
    assert ps.check(s) == "ok"
    t[0] = exp
    assert ps.check(s) == "vencida"


def test_sesiones_falsas_suman_al_bloqueo_y_las_vencidas_no(client, app, cfg):
    sesiones = app.extensions["kallpa_sesiones"]
    s = _open(client)
    real = sesiones.now
    sesiones.now = lambda: real() + 10 * 3600
    for _ in range(cfg.failed_lookups_per_hour + 2):
        client.get("/api/panel/resumen", headers={"X-Panel-Session": s["sesion"]})
    sesiones.now = real
    assert client.get("/api/panel/resumen", headers=AUTH).status_code == 200     # vencidas: sin bloqueo
    for _ in range(cfg.failed_lookups_per_hour):
        client.get("/api/panel/resumen", headers={"X-Panel-Session": "1.falsa"})
    assert client.get("/api/panel/resumen", headers=AUTH).status_code == 429     # falsas: bloqueo por IP


def test_el_token_sigue_sirviendo_para_scripts(client):
    assert client.get("/api/panel/resumen", headers=AUTH).status_code == 200
