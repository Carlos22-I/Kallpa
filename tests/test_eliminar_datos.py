"""E5-2 (ADR-009): la familia elimina sus datos con su código, en una sola transacción."""
import pytest

from app.infrastructure.persistence.sqlite import SqlFamilyDataEraser
from tests.conftest import AUTH
from tests.test_api import meal


def _kallpa(app):
    return app.extensions["kallpa"]


def _with_everything(client, code, jpeg):
    assert meal(client, code, photo=jpeg).status_code == 201
    assert meal(client, code).status_code == 201
    assert client.post(f"/api/familias/{code}/suplemento", json={"dado": True}).status_code == 201
    kid = next(r["nino"]["id"] for r in client.get("/api/panel/ninos", headers=AUTH).json if r["nino"]["codigo"] == code)
    r = client.post(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH,
                    json={"hb_valor": 12.5, "estado_final": "sin_anemia", "profesional": "Lic. Quispe"})
    assert r.status_code == 201, r.json
    return kid


def test_eliminar_mis_datos_borra_todo(client, family, jpeg_with_exif, vision):
    kid = _with_everything(client, family, jpeg_with_exif)
    photo = client.get(f"/api/familias/{family}").json["historial"][-1]["foto"]
    assert client.get(photo).status_code == 200

    r = client.delete(f"/api/familias/{family}", json={"confirmacion": family.lower()})
    assert r.status_code == 200, r.json
    assert r.json["borrados"] == {"comidas": 2, "suplemento": 1, "dosajes_hb": 1, "fotos": 1}

    assert client.get(f"/api/familias/{family}").status_code == 404
    assert client.get(photo).status_code == 404
    assert all(x["nino"]["id"] != kid for x in client.get("/api/panel/ninos", headers=AUTH).json)
    assert client.get(f"/api/panel/ninos/{kid}/hemoglobina", headers=AUTH).status_code == 404
    events = client.get("/api/panel/eventos", headers=AUTH).json
    assert events[0]["evento"] == "FamilyDataErased" and events[0]["meals"] == 2


def test_sin_confirmacion_no_borra_nada(client, family):
    meal(client, family)
    for body in ({}, {"confirmacion": ""}, {"confirmacion": "K-OTRO1"}):
        r = client.delete(f"/api/familias/{family}", json=body)
        assert r.status_code == 400 and "código" in r.json["error"]
    assert len(client.get(f"/api/familias/{family}").json["historial"]) == 1


def test_no_toca_a_otras_familias(client, family):
    other = client.post("/api/familias", json={"alias": "Inti", "nacimiento": "2025-09-01", "sector": "Tamburco",
                                               "consentimiento": True}).json["codigo"]
    meal(client, family)
    meal(client, other)
    assert client.delete(f"/api/familias/{family}", json={"confirmacion": family}).status_code == 200
    assert len(client.get(f"/api/familias/{other}").json["historial"]) == 1


def test_codigo_inexistente_da_404(client):
    assert client.delete("/api/familias/K-NOPE0", json={"confirmacion": "K-NOPE0"}).status_code == 404


def test_el_codigo_de_demo_no_se_puede_borrar(app, client, family):
    k = _kallpa(app)
    k.db.execute("UPDATE children SET family_code=? WHERE family_code=?", (k.cfg.demo_code, family))
    r = client.delete(f"/api/familias/{k.cfg.demo_code}", json={"confirmacion": k.cfg.demo_code})
    assert r.status_code == 400 and "demostración" in r.json["error"]
    assert client.get(f"/api/familias/{k.cfg.demo_code}").status_code == 200


def test_si_falla_a_la_mitad_no_se_borra_nada(app, client, family):
    """Todo o nada: si la base falla al borrar al niño, las comidas y el suplemento siguen ahí."""
    meal(client, family)
    client.post(f"/api/familias/{family}/suplemento", json={"dado": True})
    k = _kallpa(app)
    child = k.children.by_code(family)

    class FailingDb:
        def __init__(self, db):
            self.db = db

        def transaction(self):
            return self.db.transaction()

        def query(self, sql, params=()):
            return self.db.query(sql, params)

        def execute(self, sql, params=()):
            if sql.startswith("DELETE FROM children"):
                raise RuntimeError("se cortó la conexión")
            return self.db.execute(sql, params)

    with pytest.raises(RuntimeError):
        SqlFamilyDataEraser(FailingDb(k.db)).erase(child.id, [])
    assert k.children.by_code(family) is not None
    assert len(k.meals.for_child(child.id)) == 1 and len(k.supplements.for_child(child.id)) == 1
