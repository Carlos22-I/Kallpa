"""Recomendador de recetas locales.

Elige las recetas que mejor cubren el hierro que le falta al niño hoy, aptas
para su edad y variadas:
- penaliza los ingredientes que ya comió hoy y la fuente de hierro que más
  repitió en la semana (así no sale siempre sangrecita);
- no repite la misma fuente principal de hierro dentro de la lista, y en una
  lista de 3 o más deja al menos una receta sin menudencias (no todas las
  familias las dan);
- rota un poco cada día, para que la familia vea recetas distintas;
- explica en una frase por qué sugiere cada receta ("motivo").
Todo es determinista: el mismo día y el mismo historial dan la misma lista.
"""
from __future__ import annotations

import zlib
from collections.abc import Mapping

from ..models import Food

RICH_BONUS = 1.5            # fuente animal rica en hierro
RICH_BONUS_TREATMENT = 2.5  # si el establecimiento registró anemia o un esquema de suplemento
REPEAT_TODAY = 0.7          # por ingrediente ya comido hoy
REPEAT_WEEK = 0.5           # por día de la semana en que ya comió la fuente principal (hasta 3)
ROTATION = 0.8              # variación diaria máxima


def recipe_iron(recipe: dict, catalog: Mapping[str, Food]) -> float:
    return round(sum(catalog[f].iron_per_100g * g / 100 for f, g in recipe["ingredientes"].items() if f in catalog), 2)


def main_source(recipe: dict, catalog: Mapping[str, Food]) -> str:
    """El ingrediente que más hierro aporta a la receta."""
    known = [(catalog[f].iron_per_100g * g, f) for f, g in recipe["ingredientes"].items() if f in catalog]
    return max(known)[1] if known else ""


def short_name(food: Food) -> str:
    """'Pollo (pulpa)' → 'pollo'; 'Carnero / cordero' → 'carnero'."""
    return food.name.split("(")[0].split("/")[0].strip().lower()


def _rotation(recipe_id: str, day: int) -> float:
    return ROTATION * (zlib.crc32(f"{recipe_id}:{day}".encode()) % 1000) / 1000


def recommend(recipes: list[dict], catalog: Mapping[str, Food], age_months: int, missing_mg: float,
              eaten_food_ids: set[str], k: int = 3, *, eaten_week: Mapping[str, int] | None = None,
              day: int = 0, on_treatment: bool = False) -> list[dict]:
    week = eaten_week or {}
    scored = []
    for r in recipes:
        if age_months < r.get("edad_min_meses", 6):
            continue
        iron = recipe_iron(r, catalog)
        main = main_source(r, catalog)
        rich = any(catalog[f].group == "animal_hierro" for f in r["ingredientes"] if f in catalog)
        repeat_today = len(set(r["ingredientes"]) & eaten_food_ids)
        repeat_week = min(3, week.get(main, 0))
        utility = (min(iron, max(missing_mg, 1.0))
                   + ((RICH_BONUS_TREATMENT if on_treatment else RICH_BONUS) if rich else 0)
                   - REPEAT_TODAY * repeat_today - REPEAT_WEEK * repeat_week + _rotation(r["id"], day))
        scored.append((utility, r, iron, main, rich, repeat_today))
    scored.sort(key=lambda x: -x[0])

    # Variedad: primero una receta por fuente principal de hierro; si faltan, se completa con el resto.
    first = {}
    for item in scored:
        first.setdefault(item[3], item)
    chosen = {id(x) for x in first.values()}
    picked = list(first.values()) + [x for x in scored if id(x) not in chosen]
    top = picked[:k]
    if k >= 3 and all(x[4] for x in top):
        plain = next((x for x in picked[k:] if not x[4]), None)
        if plain:
            top[-1] = plain

    out = []
    for _, r, iron, main, rich, repeat_today in top:
        out.append({**r, "hierro_mg": iron,
                    "ingredientes_nombres": [catalog[f].name for f in r["ingredientes"] if f in catalog],
                    "acompanar_nombre": catalog[r["acompanar"]].name if r.get("acompanar") in catalog else "",
                    "motivo": _reason(catalog.get(main), rich, iron, missing_mg, week, repeat_today)})
    return out


def _reason(main: Food | None, rich: bool, iron: float, missing_mg: float, week: Mapping[str, int],
            repeat_today: int) -> str:
    name = short_name(main) if main else ""
    if rich and week and main and week.get(main.id, 0) == 0:   # solo si hay comidas registradas esta semana
        return f"Esta semana no comió {name}: cambiar de alimento también ayuda."
    if missing_mg > 0.5 and iron >= missing_mg:
        return f"Cubre lo que le falta hoy (~{missing_mg:.1f} mg de hierro)."
    if rich:
        return f"Con {name}: hierro de origen animal, el que mejor se aprovecha."
    if main and main.heme:
        return f"Sin menudencias: {name}, que también tiene hierro de origen animal."
    if not repeat_today:
        return "Distinta a lo que comió hoy, para variar."
    return "Apta para su edad y con alimentos de la zona."
