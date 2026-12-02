"""Sesión del panel de salud (ADR-010): sesión firmada con HMAC y vencimiento verificado en el servidor.

El token del panel (`PANEL_TOKEN`) solo se envía una vez, al ingresar. El navegador guarda una sesión con
formato `<vence_epoch>.<firma>`, que vence a las `PANEL_SESION_HORAS`. La clave de firma se deriva del token:
si se cambia `PANEL_TOKEN`, todas las sesiones abiertas dejan de valer. No hay estado en el servidor, así que
funciona con varios procesos y sobrevive a los reinicios de Render.
"""
from __future__ import annotations

import hashlib
import hmac
import time
from typing import Callable


class PanelSessions:
    SALT = b"kallpa-panel-sesion-v1"

    def __init__(self, panel_token: str, hours: float, now: Callable[[], float] = time.time) -> None:
        self._key = hmac.new(panel_token.encode(), self.SALT, hashlib.sha256).digest()
        self.ttl_s = int(hours * 3600)
        self.now = now

    def _sign(self, exp: str) -> str:
        return hmac.new(self._key, exp.encode(), hashlib.sha256).hexdigest()

    def issue(self) -> tuple[str, int]:
        """Devuelve (sesión, vence_epoch)."""
        exp = int(self.now()) + self.ttl_s
        return f"{exp}.{self._sign(str(exp))}", exp

    def check(self, session: str) -> str:
        """'ok', 'vencida' (firma válida pero fuera de plazo) o 'invalida' (firma falsa o mal formada)."""
        exp, _, sig = session.partition(".")
        if not exp.isdigit() or not hmac.compare_digest(sig, self._sign(exp)):
            return "invalida"
        return "ok" if self.now() < int(exp) else "vencida"
