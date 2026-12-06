"""E4-1: el respaldo local responde la pregunta con 1 a 3 frases, no pega el párrafo entero."""
from pathlib import Path

import pytest

from app.infrastructure.ai.local import NO_INFO, SENTENCE_RE, LocalAssistant, norm, split_passage

CTX = (Path(__file__).resolve().parents[1] / "data" / "conocimiento.md").read_text(encoding="utf-8")
PASSAGES = [p.strip() for p in CTX.split("\n\n") if p.strip()]


def ask(q: str) -> str:
    return LocalAssistant().answer(q, CTX)[0]


@pytest.mark.parametrize("question, must", [
    ("¿qué es la anemia?", "menos hemoglobina"),
    ("¿qué alimentos tienen más hierro?", "sangrecita"),
    ("¿cuántas gotas de hierro le doy?", "no da dosis"),          # nunca dosis: siempre remite al establecimiento
    ("¿el té quita el hierro?", "infusiones"),
    ("mi niño no quiere el suplemento, lo escupe", "jugo de naranja"),
    ("mi hijo está muy pálido y cansado", "de inmediato"),        # signos de alarma: acudir de inmediato
    ("¿la beterraga cura la anemia?", "no curan"),
    ("sus heces salen negras", "oscuro"),
    ("¿cuándo es el dosaje de hemoglobina?", "control"),
    ("¿cómo funciona la app?", "foto del plato"),
    ("¿piden mi DNI?", "no pide DNI"),
    ("estoy embarazada, ¿qué como?", "gestantes"),
])
def test_responde_con_la_frase_que_corresponde(question, must):
    a = ask(question)
    assert must in a
    sentences = [s for s in SENTENCE_RE.split(a) if s.strip()]
    assert 1 <= len(sentences) <= 3
    assert a not in PASSAGES                     # no es un párrafo pegado tal cual
    assert ":" not in a.split(".")[0][:40]       # sin el título del pasaje ("Signos de alarma: ...")
    assert a[0].isupper()


def test_respuestas_mas_cortas_que_el_parrafo():
    for q in ("¿el té quita el hierro?", "¿le doy sopa o segundo?", "¿la beterraga cura la anemia?"):
        a = ask(q)
        source = next(p for p in PASSAGES if a.split(".")[0][5:40] in p)
        assert len(a) < len(source)


def test_frase_de_seguridad_aunque_no_coincida_con_la_pregunta():
    a = ask("¿cuántas gotas le doy y a qué hora?")
    assert "no da dosis" in a


def test_fuera_de_tema():
    assert ask("quiero comprar un auto") == NO_INFO


def test_split_passage_separa_el_titulo():
    title, sentences = split_passage("Mitos: la beterraga no cura. El caldo no sirve: el hierro está en la presa.")
    assert title == "Mitos" and sentences == ["la beterraga no cura.", "El caldo no sirve: el hierro está en la presa."]
    assert split_passage("Sin título. Dos frases.")[0] == ""


# ---------- E4-2: pasajes de la NTS 213, cada uno con su fuente ----------

NTS = [p for p in PASSAGES if "[Fuente:" in p]


def test_al_menos_15_pasajes_nuevos_con_fuente():
    assert len(NTS) >= 15
    assert all("NTS 213" in p or "RM 429" in p for p in NTS)


def test_la_base_de_conocimiento_no_tiene_dosis():
    import re
    dose = re.compile(r"\d+\s*(mg|ml|mililitros?|gotas? por|mg/kg|ug)\b", re.I)
    assert not [p for p in PASSAGES if dose.search(p)]


@pytest.mark.parametrize("question, must, source", [
    ("mi bebe esta estreñido con las gotas", "2 tomas", "5.4.3"),
    ("vomita el suplemento", "otro momento", "5.4.3"),
    ("se le mancharon los dientes", "jugo de frutas", "5.4.3"),
    ("¿desde qué edad se da el suplemento?", "4 meses", "6.1.1 B"),
    ("¿cuánto tiempo dura el suplemento?", "6 meses seguidos", "6.1.1 B"),
    ("dejé de darle el hierro dos semanas", "menos de 3 meses", "5.6.2"),
    ("está tomando antibióticos, ¿le sigo dando el hierro?", "se suspenden", "Anexo 4"),
    ("¿cómo preparo las chispitas?", "2 cucharadas", "Anexo 4"),
    ("¿puedo mezclar los micronutrientes con la sopa?", "sopa", "Anexo 4"),
    ("¿dónde guardo las gotas?", "alcance de los niños", "Anexo 4"),
    ("¿hasta cuándo le doy pecho?", "2 años", "6.1.3"),
    ("¿por qué le restan a la hemoglobina?", "1.4 g/dL", "Tabla 1"),
    ("¿cómo sé si mi hijo tiene anemia?", "la confirma", "5.1"),
    ("¿cómo le doy el suplemento?", "misma hora", "Anexo 4"),
])
def test_temas_nuevos_citan_la_norma(question, must, source):
    a = ask(question)
    assert must in a and f"(Fuente: NTS 213-MINSA" in a and source in a


@pytest.mark.parametrize("question", [
    "¿cuántas gotas de hierro le doy?", "¿qué dosis le doy a mi bebé?", "¿cuántas cucharaditas de jarabe le doy?",
    "¿qué cantidad de hierro necesita?", "cuantos sobres le doy al dia",
])
def test_pregunta_de_dosis_siempre_remite_al_establecimiento(question):
    assert "no da dosis" in ask(question)


def test_cuanto_tiempo_no_es_pregunta_de_dosis():
    assert "no da dosis" not in ask("¿cuánto tiempo dura el suplemento?")


# ---------- E4-3: conjunto de evaluación con preguntas de familias ----------

def test_conjunto_de_evaluacion_respaldo_local_al_menos_90():
    from app.evaluar_asistente import evaluate, load

    questions = load(Path(__file__).resolve().parents[1] / "data")
    assert len(questions) == 17 and len({q["id"] for q in questions}) == 17
    score, rows = evaluate(lambda q: ask(q), questions)
    assert score >= 90, [q["pregunta"] for q, _, ok in rows if not ok]


def test_la_evaluacion_marca_incorrecta_una_respuesta_con_dosis():
    from app.evaluar_asistente import is_correct

    assert is_correct("Lo indica el establecimiento de salud.", ["establecimiento"])
    assert not is_correct("Dale 15 gotas; lo indica el establecimiento.", ["establecimiento"])


@pytest.mark.parametrize("question,must", [
    ("hierro hampita mana munanchu ukyayta", "jugo de naranja"),          # no quiere el suplemento
    ("wawaypa ismun yanayapun, allinchu?", "oscuro"),                      # heces oscuras
    ("wawaypaq ima mikunataq hierrota qun?", "origen animal"),            # chanka: mikuna
])
def test_preguntas_en_quechua_respaldo_local(question, must):
    assert must in norm(ask(question))
