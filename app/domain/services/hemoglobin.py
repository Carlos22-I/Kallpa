"""Apoyo al diagnóstico (ADR-008): clasificación SUGERIDA de la hemoglobina según la NTS 213.

- Determinista y sin IA: aplica la Tabla 1 (ajuste por altura) y la Tabla 13 (umbrales)
  de la RM 429-2024-MINSA, que se cargan de ``data/norma_hb.json``.
- Solo sugiere. La decisión final la confirma o corrige el profesional de salud.
- La hemoglobina se informa con un decimal, así que el valor observado y el ajustado
  se redondean a 0.1 g/dL (mitad hacia arriba) antes de comparar con los umbrales.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from ..models import HbStatus

MAX_ALTITUDE_M = 5500


class OutOfNorm(ValueError):
    """El caso no está cubierto por las tablas de la norma (edad o altura fuera de rango)."""


def round1(x: float) -> float:
    return float(Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _fmt(x: float) -> str:
    return f"{x:.1f}"


@dataclass(frozen=True)
class AltitudeBand:
    from_m: int
    to_m: int
    subtract: float


@dataclass(frozen=True)
class AgeGroup:
    label: str
    from_months: int
    to_months: int
    anemia_below: float                     # por debajo de este valor hay anemia
    severe_below: float | None = None       # solo en los grupos con niveles (6 a 59 meses)
    moderate_below: float | None = None

    @property
    def has_levels(self) -> bool:
        return self.severe_below is not None

    def ranges_text(self) -> str:
        if not self.has_levels:
            return f"con anemia < {_fmt(self.anemia_below)}; sin anemia ≥ {_fmt(self.anemia_below)}"
        s, m, l = self.severe_below, self.moderate_below, self.anemia_below
        return (f"severa < {_fmt(s)}; moderada {_fmt(s)}–{_fmt(round1(m - 0.1))}; "
                f"leve {_fmt(m)}–{_fmt(round1(l - 0.1))}; sin anemia ≥ {_fmt(l)}")


@dataclass(frozen=True)
class HbNorm:
    version: str
    altitude_source: str
    threshold_source: str
    altitude_bands: tuple[AltitudeBand, ...]
    age_groups: tuple[AgeGroup, ...]

    def __post_init__(self) -> None:
        # Un error de transcripción (un hueco o un traslape entre tramos) debe fallar al iniciar, no en consulta.
        bands = self.altitude_bands
        if not bands or any(b.to_m < b.from_m for b in bands):
            raise ValueError("Tabla 1 inválida: tramos vacíos o invertidos")
        if any(b2.from_m != b1.to_m + 1 or b2.subtract < b1.subtract for b1, b2 in zip(bands, bands[1:])):
            raise ValueError("Tabla 1 inválida: los tramos de altura deben ser contiguos y crecientes")
        groups = self.age_groups
        if not groups or groups[0].from_months != 0:
            raise ValueError("Tabla 13 inválida: debe empezar en 0 meses")
        if any(g2.from_months != g1.to_months + 1 for g1, g2 in zip(groups, groups[1:])):
            raise ValueError("Tabla 13 inválida: los grupos de edad deben ser contiguos")
        for g in groups:
            if g.has_levels and not (g.severe_below < g.moderate_below < g.anemia_below):
                raise ValueError(f"Tabla 13 inválida en {g.label}: umbrales desordenados")

    @classmethod
    def from_dict(cls, d: dict) -> "HbNorm":
        alt, thr = d["ajuste_altitud"], d["umbrales"]
        bands = tuple(AltitudeBand(int(t["desde_m"]), int(t["hasta_m"]), float(t["restar"])) for t in alt["tramos"])
        groups = []
        for g in thr["grupos"]:
            levels = bool(g["con_niveles"])
            groups.append(AgeGroup(
                label=g["grupo"], from_months=int(g["desde_meses"]), to_months=int(g["hasta_meses"]),
                anemia_below=float(g["leve_menor_a"] if levels else g["anemia_menor_a"]),
                severe_below=float(g["severa_menor_a"]) if levels else None,
                moderate_below=float(g["moderada_menor_a"]) if levels else None))
        return cls(d["version"], alt["fuente"], thr["fuente"], bands, tuple(groups))


@dataclass(frozen=True)
class HbClassification:
    observed: float
    altitude_m: int
    adjustment: float
    adjusted: float
    age_months: int
    age_group: str
    suggested: HbStatus | None      # None: hay anemia pero la norma no da niveles (menores de 6 meses)
    anemia: bool
    rule: str
    norm_version: str

    @property
    def needs_level(self) -> bool:
        return self.anemia and self.suggested is None


class HbClassifier:
    def __init__(self, norm: HbNorm):
        self.norm = norm

    def altitude_band(self, altitude_m: int) -> AltitudeBand:
        if altitude_m < 0 or altitude_m > MAX_ALTITUDE_M:
            raise OutOfNorm(f"Altura fuera de la Tabla 1 (0 a {MAX_ALTITUDE_M} m s. n. m.).")
        first = self.norm.altitude_bands[0]
        if altitude_m < first.from_m:          # nivel del mar: sin ajuste, igual que el primer tramo
            return first
        return next(b for b in self.norm.altitude_bands if b.from_m <= altitude_m <= b.to_m)

    def age_group(self, age_months: int) -> AgeGroup:
        for g in self.norm.age_groups:
            if g.from_months <= age_months <= g.to_months:
                return g
        raise OutOfNorm("La Tabla 13 que usa Kallpa cubre de 0 a 59 meses.")

    def classify(self, observed: float, altitude_m: int, age_months: int) -> HbClassification:
        obs = round1(observed)
        band = self.altitude_band(int(altitude_m))
        group = self.age_group(int(age_months))
        adj = round1(obs - band.subtract)

        if adj >= group.anemia_below:
            suggested, anemia = HbStatus.SIN_ANEMIA, False
        elif not group.has_levels:
            suggested, anemia = None, True
        elif adj < group.severe_below:
            suggested, anemia = HbStatus.SEVERA, True
        elif adj < group.moderate_below:
            suggested, anemia = HbStatus.MODERADA, True
        else:
            suggested, anemia = HbStatus.LEVE, True

        rule = (f"{self.norm.altitude_source}: {band.from_m}–{band.to_m} m s. n. m. → restar {_fmt(band.subtract)} g/dL. "
                f"{self.norm.threshold_source}, {group.label}: {group.ranges_text()} g/dL.")
        if not group.has_levels:
            rule += " En este grupo la norma no da niveles: el profesional elige el nivel."
        return HbClassification(obs, int(altitude_m), band.subtract, adj, int(age_months), group.label,
                                suggested, anemia, rule, self.norm.version)
