"""E5-1 (ADR-009): las fotos de platos se borran pasado el plazo; la comida y su análisis quedan."""
from datetime import timedelta

from app.application.use_cases import PurgeExpiredPhotos
from app.infrastructure.adapters import FixedClock
from tests.conftest import TODAY
from tests.test_api import meal


def _purge(app, days_later, days=90):
    k = app.extensions["kallpa"]
    return PurgeExpiredPhotos(k.meals, k.photos, k.bus, FixedClock(TODAY + timedelta(days=days_later)), days).execute()


def _with_photo(client, family, jpeg):
    r = meal(client, family, photo=jpeg)
    assert r.status_code == 201 and r.json["foto"]
    return r.json


def test_antes_del_plazo_no_borra(app, client, family, jpeg_with_exif, vision):
    m = _with_photo(client, family, jpeg_with_exif)
    assert _purge(app, 90) == 0          # justo 90 días después todavía no venció
    assert client.get(m["foto"]).status_code == 200


def test_pasado_el_plazo_borra_la_foto_y_deja_la_comida(app, client, family, jpeg_with_exif, vision):
    m = _with_photo(client, family, jpeg_with_exif)
    meal(client, family)                  # comida sin foto: no se toca
    assert _purge(app, 91) == 1
    assert client.get(m["foto"]).status_code == 404
    hist = client.get(f"/api/familias/{family}").json["historial"]
    same = next(x for x in hist if x["id"] == m["id"])
    assert same["foto"] is None and same["hierro_total_mg"] == m["hierro_total_mg"] and same["puntaje"] == m["puntaje"]
    assert len(hist) == 2
    events = [e for e in app.extensions["kallpa"].bus.recent if e["evento"] == "ExpiredPhotosPurged"]
    assert events and events[0]["photos"] == 1


def test_repetir_no_hace_nada(app, client, family, jpeg_with_exif, vision):
    _with_photo(client, family, jpeg_with_exif)
    assert _purge(app, 120) == 1
    assert _purge(app, 120) == 0


def test_plazo_cero_desactiva_la_purga(app, client, family, jpeg_with_exif, vision):
    m = _with_photo(client, family, jpeg_with_exif)
    assert _purge(app, 5000, days=0) == 0
    assert client.get(m["foto"]).status_code == 200
