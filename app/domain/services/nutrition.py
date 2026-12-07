"""Cálculo de hierro de un plato y puntaje educativo "Plato con hierro" (0-100).

Decisión clave (ADR-004): la IA solo identifica alimentos y cantidades;
el hierro se calcula aquí, de forma determinista, con una tabla de alimentos
auditable. Así un modelo de lenguaje nunca "inventa" cifras nutricionales.

Absorción: factores educativos simplificados basados en la literatura
(hierro hemínico ~15-35 %, no hemínico ~2-20 % según potenciadores e
inhibidores). Son estimaciones orientativas, NO una prescripción.

Explicabilidad: cada punto del puntaje aparece en una razón con su signo
(las razones suman el puntaje), y los consejos se ordenan por cuántos
puntos sumaría seguirlos: el primero es siempre el cambio que más ayuda.
"""
from __future__ import annotations

from collections.abc import Mapping

from ..models import DetectedFood, Food, MealItem

HEME_ABSORPTION = 0.25
NONHEME_ABSORPTION = 0.05
VIT_C_BOOST = 1.6
INHIBITOR_FACTOR = 0.6
MEAL_SHARE = 1 / 3          # un almuerzo debería cubrir ~1/3 de la referencia diaria
RICH_PORTION_G = 30         # 2 cucharadas de sangrecita, bazo, hígado o bofe

PTS_COVER, PTS_RICH, PTS_ANIMAL, PTS_VIT_C, PTS_THICK, PTS_UNKNOWN = 50, 25, 12, 15, 10, 5
PEN_INHIBITOR, PEN_SUGARY = 15, 5

# Qué alimento rico en hierro sugerir: primero, uno que vaya con lo que ya hay en el plato (se compra
# o se cocina junto); si no hay pista, rota cada día para no recomendar siempre lo mismo.
PAIRINGS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("pollo",), "hígado de pollo o sangrecita"),
    (("carne_res", "corazon", "charqui"), "bazo, hígado o bofe de res"),
    (("alpaca", "carnero", "cerdo", "cuy"), "hígado o riñón"),
    (("pescado", "trucha"), "hígado o sangrecita"),
    (("lentejas", "frijol", "habas", "arveja"), "hígado o sangrecita, que van bien con las menestras"),
)
RICH_ROTATION = (("sangrecita", "sangrecita"), ("bazo", "bazo"), ("higado_pollo", "hígado de pollo"),
                 ("bofe", "bofe"), ("higado_res", "hígado de res"), ("rinon", "riñón"))
TIP_NO_OFFAL = ("Si no le gustan las menudencias, la carne de res, la alpaca, el charqui o el cuy también tienen "
                "hierro de origen animal.")
TIP_VIT_C = "Acompaña con naranja, mandarina, papaya, tuna o unas gotas de limón."
TIP_SOUP = "Prefiere segundos o papillas espesas; las sopas llenan pero alimentan poco."
TIP_SUGARY = "Cambia la gaseosa por agua o un refresco natural de naranja o limón, que además ayuda a absorber el hierro."
TIP_UNDER_6 = ("Hasta los 6 meses solo necesita leche materna. Antes de darle otros alimentos, consulta en tu "
               "establecimiento de salud.")
TIP_TEXTURE_6_8 = "A esta edad sírvelo aplastado con tenedor, en puré o papilla espesa."
TIP_TEXTURE_9_11 = "A esta edad sírvelo picado en trozos pequeños, para que aprenda a masticar."
# Carnes con más hierro que pollo, pescado o cerdo, para quien no da menudencias.
MEATS_MORE_IRON = "carne de res, alpaca o charqui"
LOW_IRON_MEAT_MG = 1.5      # mg/100 g: por debajo, conviene sugerir una carne con más hierro
STARCH_PHRASE = {"arroz": "del arroz", "fideos": "de los fideos", "papa": "de la papa", "yuca": "de la yuca"}


def build_items(detected: tuple[DetectedFood, ...], catalog: Mapping[str, Food]) -> list[MealItem]:
    items: list[MealItem] = []
    for d in detected:
        f = catalog.get(d.food_id)
        if not f:
            continue  # la IA propuso algo fuera del catálogo: se ignora
        grams = max(1.0, min(400.0, d.grams))
        items.append(MealItem(f.id, f.name, round(grams), round(f.iron_per_100g * grams / 100, 2), f.heme))
    return items


def _inhibitor_phrase(foods: list[Food]) -> tuple[str, str]:
    """('té, café o mate y leche', 'las infusiones y la leche') según lo que se tomó."""
    dairy = any(f.group == "lacteo" for f in foods)
    infusion = any(f.group != "lacteo" for f in foods)
    said = " y ".join((["té, café o mate"] if infusion else []) + (["leche"] if dairy else []))
    give = " y ".join((["las infusiones"] if infusion else []) + (["la leche"] if dairy else []))
    return said, give


def rich_suggestion(food_ids: set[str], rotation: int = 0) -> str:
    """'hígado de pollo o sangrecita' si hay pollo; si no hay pista, dos alimentos que rotan cada día."""
    for ids, text in PAIRINGS:
        if food_ids & set(ids):
            return text
    options = [name for fid, name in RICH_ROTATION if fid not in food_ids]
    first = rotation % len(options)
    return f"{options[first]} o {options[(first + 1) % len(options)]}"


def evaluate_meal(items: list[MealItem], catalog: Mapping[str, Food], daily_reference_mg: float,
                  consistency: str = "desconocida", age_months: int | None = None, rotation: int = 0) -> dict:
    foods = {i.food_id: catalog[i.food_id] for i in items if i.food_id in catalog}
    total = sum(i.iron_mg for i in items)
    heme = sum(i.iron_mg for i in items if i.heme)
    nonheme = total - heme
    has_c = any(f.vitamin_c for f in foods.values())
    inhibitors = [f for f in foods.values() if f.inhibitor]
    sugary = any(f.sugary for f in foods.values())
    rich_g = sum(i.grams for i in items if i.food_id in foods and foods[i.food_id].group == "animal_hierro")
    egg_only = not heme and any(f.group == "animal" for f in foods.values())
    rich_ids = {fid for fid, f in foods.items() if f.group == "animal_hierro"}
    suggest = rich_suggestion(set(foods) if not rich_ids else rich_ids, rotation)

    nonheme_abs = NONHEME_ABSORPTION * (VIT_C_BOOST if has_c else 1) * (INHIBITOR_FACTOR if inhibitors else 1)
    absorbable = heme * HEME_ABSORPTION * (INHIBITOR_FACTOR if inhibitors else 1) + nonheme * nonheme_abs

    reasons: list[str] = []
    tips: list[tuple[float, str]] = []      # (puntos que sumaría seguirlo, consejo)
    ref = daily_reference_mg or 7.0
    target_meal = ref * MEAL_SHARE

    # 1) Cobertura de hierro del plato (50 pts). Se redondea aquí para que las razones sumen el puntaje.
    cover = min(1.0, total / target_meal) if target_meal else 0
    s_cover = round(PTS_COVER * cover)
    reasons.append(f"Aporta ~{total:.1f} mg de hierro, {cover * 100:.0f} % de lo esperado para una comida (+{s_cover})")
    missing_cover = PTS_COVER - s_cover

    # 2) Fuente animal rica en hierro (25 pts) / animal común (12)
    if rich_g:
        s_animal = PTS_RICH
        reasons.append(f"Incluye un alimento de origen animal rico en hierro (+{PTS_RICH})")
        if missing_cover and rich_g < RICH_PORTION_G:
            tips.append((missing_cover, "Sube a 2 cucharadas (unos 30 g) el alimento de origen animal: "
                                        "es lo que más hierro le da al plato."))
        elif missing_cover:
            tips.append((missing_cover, f"Para su edad aún le falta hierro: sirve un poco más u otro día "
                                        f"alterna con {suggest}."))
    elif heme > 0:
        s_animal = PTS_ANIMAL
        reasons.append(f"Incluye un alimento de origen animal (+{PTS_ANIMAL})")
        main = max((i for i in items if i.heme), key=lambda i: i.grams)
        animal = main.name.split("(")[0].split("/")[0].strip().lower()
        # Varias formas reales de subir el hierro; rotan por día y por comida para no repetir siempre la misma.
        options = [f"Para más hierro, cambia un poco de {animal} por 2 cucharadas de {suggest}, o súmalas al plato."]
        if main.food_id in catalog and catalog[main.food_id].iron_per_100g <= LOW_IRON_MEAT_MG:
            options.append(f"Otro día, en vez de {animal}, prueba {MEATS_MORE_IRON}: tienen más hierro.")
        starch = next((fid for fid in STARCH_PHRASE if fid in foods), None)
        if starch and not any(f.group == "menestra" for f in foods.values()):
            options.append(f"Cambia parte {STARCH_PHRASE[starch]} por lentejas, frijoles o habas: también dan hierro, "
                           f"y con limón o tomate se absorbe mejor.")
        tips.append((PTS_RICH - PTS_ANIMAL + missing_cover, options[rotation % len(options)]))
    else:
        s_animal = 0
        tips.append((PTS_RICH + missing_cover,
                     f"El huevo es nutritivo, pero su hierro se absorbe poco: suma 2 cucharadas de {suggest}."
                     if egg_only else
                     f"Agrega 2 cucharadas de {suggest}: el hierro de origen animal es el que mejor se aprovecha."))
        tips.append((0.4, TIP_NO_OFFAL))

    # 3) Vitamina C (15 pts)
    if has_c:
        s_c = PTS_VIT_C
        reasons.append(f"Tiene fruta o verdura con vitamina C que ayuda a absorber el hierro (+{PTS_VIT_C})")
    else:
        s_c = 0
        tips.append((PTS_VIT_C, TIP_VIT_C))

    # 4) Consistencia (10 pts): "espesa" es cualquier comida que no es sopa (segundo, puré, papilla, mazamorra).
    if consistency == "espesa":
        s_cons = PTS_THICK
        reasons.append(f"Es un segundo, puré o papilla, no una sopa: en poca cantidad lleva más alimento (+{PTS_THICK})")
    elif consistency == "sopa":
        s_cons = 0
        tips.append((PTS_THICK, TIP_SOUP))
    else:
        s_cons = PTS_UNKNOWN
        reasons.append(f"No se pudo ver si es sopa o segundo (+{PTS_UNKNOWN})")

    # Penalidades: inhibidores de la absorción y bebidas azucaradas
    s_pen = 0
    if inhibitors:
        s_pen -= PEN_INHIBITOR
        said, give = _inhibitor_phrase(inhibitors)
        reasons.append(f"Tomó {said} con la comida: reduce la absorción del hierro (-{PEN_INHIBITOR})")
        tips.append((PEN_INHIBITOR, f"Da {give} lejos del almuerzo (al menos 1 hora)."))
    if sugary:
        s_pen -= PEN_SUGARY
        reasons.append(f"Tomó gaseosa o refresco azucarado: llena sin aportar hierro (-{PEN_SUGARY})")
        tips.append((PEN_SUGARY, TIP_SUGARY))

    # Edad: antes de los 6 meses va primero; la textura según la edad, solo si queda espacio.
    if age_months is not None:
        if age_months < 6:
            tips.append((1000, TIP_UNDER_6))
        elif consistency != "sopa" and age_months < 9:
            tips.append((0.5, TIP_TEXTURE_6_8))
        elif consistency != "sopa" and age_months < 12:
            tips.append((0.5, TIP_TEXTURE_9_11))

    score = int(max(0, min(100, s_cover + s_animal + s_c + s_cons + s_pen)))
    ordered = [t for _, t in sorted(tips, key=lambda x: -x[0])]
    if not items:
        score, reasons = 0, ["No se reconocieron alimentos"]
        ordered = ["Toma la foto desde arriba y con buena luz, o escribe qué comió el niño."]
    return {
        "total_iron_mg": round(total, 2),
        "heme_iron_mg": round(heme, 2),
        "absorbable_iron_mg": round(absorbable, 2),
        "score": score,
        "reasons": reasons,
        "tips": ordered[:3],
    }


def meal_verdict(score: int, has_items: bool = True) -> str:
    """Titular del resultado para la familia, con los mismos cortes de color que la app (70 y 40)."""
    if not has_items:
        return "No se reconocieron alimentos"
    if score >= 90:
        return "¡Excelente plato con hierro!"
    if score >= 70:
        return "Buen plato, puede tener más hierro"
    if score >= 40:
        return "Le falta hierro"
    return "Muy poco hierro"
