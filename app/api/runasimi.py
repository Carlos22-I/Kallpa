"""Textos para la familia en quechua chanka (modo "Runasimi" de la app familiar).

Alcance, decidido con el equipo: se traducen los consejos, el titular del plato
y las recetas (pasos y motivo). Lo técnico y médico NO se traduce: las cifras,
las razones del puntaje, la clasificación de hemoglobina, el esquema del
suplemento y los avisos de dosis siguen en castellano. "Hierro", "anemia",
"suplemento" y los nombres de alimentos se usan como préstamos, como en los
materiales de salud en quechua.

Va en la capa de presentación: el dominio sigue produciendo castellano y aquí
solo se cambia la salida. Si un texto no tiene traducción, se devuelve en
castellano (nunca un texto vacío); las pruebas verifican que todo consejo y
motivo que el dominio puede generar tenga su traducción.

BORRADOR POR VALIDAR con un hablante nativo de Apurímac (ver
docs/ia-responsable.md §4.1).
"""
from __future__ import annotations

import re
from collections.abc import Callable

from ..domain.services import nutrition as n

QU = "qu"


def wants_quechua(lang: str | None) -> bool:
    return (lang or "").strip().lower() == QU


VERDICTS = {
    "No se reconocieron alimentos": "Mana mikunakuna riqsikurqachu",
    "¡Excelente plato con hierro!": "¡Hierroyuq sumaq mikuna!",
    "Buen plato, puede tener más hierro": "Allin mikuna, aswan hierroyuq kanman",
    "Le falta hierro": "Hierron pisin",
    "Muy poco hierro": "Hierron ancha pisi",
}

STATIC_TIPS = {
    n.TIP_NO_OFFAL: "Menudenciata mana munaptinqa, waka aychapas, alpacapas, charquipas, cuypas uywamanta "
                    "hierroyuqmi.",
    n.TIP_VIT_C: "Naranjawan, mandarinawan, papayawan, tunawan utaq aslla limónwan qaray.",
    n.TIP_SOUP: "Segundota utaq sanku papillata qaray: sopaqa wiksata huntachin, ichaqa pisillatam kallpanchan.",
    n.TIP_SUGARY: "Gaseosa rantinpi yakuta utaq naranja, limón refrescota qaray: chaymi hierrotapas yanapan.",
    n.TIP_UNDER_6: "6 killayuqkamaqa ñuñullatam ñuñunan. Huk mikunakunata manaraq quspa, establecimiento de "
                   "saludpi tapukuy.",
    n.TIP_TEXTURE_6_8: "Kay killankunapiqa tenedorwan saqtasqata qaray: purépi utaq sanku papillapi.",
    n.TIP_TEXTURE_9_11: "Kay killankunapiqa uchuy uchuyta kuchuspa qaray, kachuyta yachananpaq.",
    "Sube a 2 cucharadas (unos 30 g) el alimento de origen animal: es lo que más hierro le da al plato.":
        "Uywamanta mikunata 2 cucharakama (30 g hina) yapay: chaymi mikunaman aswan hierrota qun.",
    "Toma la foto desde arriba y con buena luz, o escribe qué comió el niño.":
        "Fotota hanaqmanta, achikpi hurquy, utaq qillqay imatam wawa mikurqa.",
}

INHIBITOR_GIVE = {
    "las infusiones": "Matikunata (té, café, mate)",
    "la leche": "Lecheta",
    "las infusiones y la leche": "Matikunata (té, café, mate), lechetapas",
}


def suggestion(es: str) -> str:
    """'hígado de pollo o sangrecita' → 'hígado de pollo utaq sangrecita' (los alimentos quedan como préstamos)."""
    es = es.replace(", que van bien con las menestras", ", menestrawan allin kaqkuna")
    return es.replace(" o ", " utaq ")


# (patrón sobre el texto en castellano, función que arma el texto en quechua)
_TIP_PATTERNS: tuple[tuple[re.Pattern, Callable[[re.Match], str]], ...] = (
    (re.compile(r"^Para su edad aún le falta hierro: sirve un poco más u otro día alterna con (.+)\.$"),
     lambda m: f"Watanpaqqa hierron pisillanraq: aslla yapaspa qaray, huk punchawtaq kayta qaray: "
               f"{suggestion(m[1])}."),
    (re.compile(r"^Para más hierro, cambia un poco de (.+?) por 2 cucharadas de (.+), o súmalas al plato\.$"),
     lambda m: f"Aswan hierropaq, {m[1]} aslla rantinpi (utaq yapaspa) 2 cuchara churay: {suggestion(m[2])}."),
    (re.compile(r"^Otro día, en vez de (.+), prueba carne de res, alpaca o charqui: tienen más hierro\.$"),
     lambda m: f"Huk punchaw, {m[1]} rantinpi, waka aychata, alpacata utaq charquita qaray: aswan hierroyuqmi."),
    (re.compile(r"^Cambia parte (?:del|de los|de la) (.+) por lentejas, frijoles o habas: también dan hierro, "
                r"y con limón o tomate se absorbe mejor\.$"),
     lambda m: f"{m[1].capitalize()}ta aslla pisiyachispa lentejata, frijolta utaq habasta churay: hierrotam qun; "
               f"limónwan utaq tomatewan aswan allinta cuerpoman yaykun."),
    (re.compile(r"^El huevo es nutritivo, pero su hierro se absorbe poco: suma 2 cucharadas de (.+)\.$"),
     lambda m: f"Runtuqa allinmi, ichaqa hierronqa pisillatam cuerpoman yaykun. 2 cuchara yapay: "
               f"{suggestion(m[1])}."),
    (re.compile(r"^Agrega 2 cucharadas de (.+): el hierro de origen animal es el que mejor se aprovecha\.$"),
     lambda m: f"2 cuchara yapay: {suggestion(m[1])}. Uywamanta hierrom aswan allinta cuerpoman yaykun."),
    (re.compile(r"^Da (.+) lejos del almuerzo \(al menos 1 hora\)\.$"),
     lambda m: f"{INHIBITOR_GIVE.get(m[1], m[1])} almuerzomanta karupi qaray (1 hora hina)."),
)

_REASON_PATTERNS: tuple[tuple[re.Pattern, Callable[[re.Match], str]], ...] = (
    (re.compile(r"^Esta semana no comió (.+): cambiar de alimento también ayuda\.$"),
     lambda m: f"Kay semanapi mana mikurqanchu: {m[1]}. Mikunata tikraypas yanapanmi."),
    (re.compile(r"^Cubre lo que le falta hoy \((.+) de hierro\)\.$"),
     lambda m: f"Kunan punchaw pisiqninta huntachin ({m[1]} hierro)."),
    (re.compile(r"^Con (.+): hierro de origen animal, el que mejor se aprovecha\.$"),
     lambda m: f"{m[1].capitalize()}: uywamanta hierro, aswan allinta cuerpoman yaykuq."),
    (re.compile(r"^Sin menudencias: (.+), que también tiene hierro de origen animal\.$"),
     lambda m: f"Mana menudenciayuq: {m[1]}pas uywamanta hierroyuqmi."),
)
STATIC_REASONS = {
    "Distinta a lo que comió hoy, para variar.": "Kunan mikusqanmanta huknirak, tikranapaq.",
    "Apta para su edad y con alimentos de la zona.": "Watanpaq allin, llaqtanchikpa mikunankunawan.",
}


def _translate(es: str, static: dict[str, str], patterns) -> str:
    if es in static:
        return static[es]
    for pattern, build in patterns:
        m = pattern.match(es)
        if m:
            return build(m)
    return es   # sin traducción: mejor en castellano que vacío


def verdict(es: str) -> str:
    return VERDICTS.get(es, es)


def tip(es: str) -> str:
    return _translate(es, STATIC_TIPS, _TIP_PATTERNS)


def recipe_reason(es: str) -> str:
    return _translate(es, STATIC_REASONS, _REASON_PATTERNS)


def recipe(r: dict) -> dict:
    """La receta con sus pasos y su motivo en quechua. El nombre del plato y los ingredientes no cambian."""
    return {**r, "pasos": r.get("pasos_qu") or r.get("pasos", ""), "motivo": recipe_reason(r.get("motivo", ""))}
