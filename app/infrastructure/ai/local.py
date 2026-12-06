"""IA LOCAL de respaldo (sin internet ni costo).

- Reconocimiento de alimentos en texto (español y quechua) por coincidencia
  de sinónimos normalizados, con extracción de cantidades ("2 cucharadas",
  "medio plato", "una presa").
- Asistente por recuperación de pasajes (BM25 simplificado) sobre la base
  de conocimiento validada.
No ve imágenes: si solo llega una foto, devuelve confianza baja para que
la familia complete la descripción (ADR-002, ADR-006).
"""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

from ...application.ports import FamilyAssistant, PlateAnalyzer
from ...domain.models import DetectedFood, Food, PlateAnalysis

NUM_WORDS = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "medio": 0.5, "media": 0.5,
             "huk": 1, "iskay": 2, "kimsa": 3, "tawa": 4}
UNITS_G = {"cucharada": 15, "cucharadas": 15, "cucharadita": 5, "cucharaditas": 5, "cuchara": 15,
           "taza": 150, "tazas": 150, "vaso": 200, "plato": 200, "presa": 50, "presas": 50, "trozo": 30,
           "trozos": 30, "rodaja": 20, "unidad": 50, "puñado": 30, "punado": 30}
SOUP_WORDS = ("sopa", "caldo", "chupe", "lawa", "lagua", "yaku", "aguadito", "sustancia", "chairo", "patasca",
              "menestron")
THICK_WORDS = ("segundo", "pure", "papilla", "aplastado", "espeso", "picado", "tortilla", "guiso", "saltado",
               "mazamorra", "estofado", "a la brasa", "frito", "asado", "tallarin", "con arroz", "arroz con")
# Palabras que delatan quechua. En Abancay se habla sobre todo chanka (mikun), pero también se escribe
# a la manera cusqueña (mikhun): se aceptan las dos.
QUECHUA = ("yawar", "wallpa", "aycha", "kinwa", "hawas", "runtu", "challwa", "quwi", "mikhun", "mikhurqan",
           "mikun", "mikurqa", "mikuy", "huk", "iskay", "kimsa", "wawa", "kunan", "manam", "ukyar", "yanusqa",
           "hampi", "allin")
# Sufijos quechua que pueden ir pegados a un alimento, en este orden: diminutivo, plural, caso, posesivo
# y enclíticos ("naranjatapas" = "también la naranja"; "wallpachakunata"). Solo para palabras de 4+ letras:
# en las cortas daría falsos positivos en castellano ("teta" no es té; "resta" no es carne de res).
QU_SUFFIXES = r"(?:cha)?(?:kuna)?(?:ta|wan|pi|manta|man|pa)?(?:y|n|yki)?(?:pas|lla|qa|mi|m|si|taq|wan)?"
STOP = set("de la el los las y en a un una que se por con del al es hay mi su lo le para no muy "
           "cuando como cual cuales donde quien cuanto cuanta cuantos cuantas "   # palabras de pregunta
           "quiero puedo debo tengo hago hacer esta estoy "                      # verbos que no dicen el tema
           "ima imata imataq imaynata chay kay mana manam manachu ari icha".split())   # quechua: preguntas, negación


def _starts_word(text: str, words: tuple[str, ...]) -> bool:
    """Alguna palabra aparece al inicio de una palabra del texto ('sopas' sí; 'pasado' no es 'asado')."""
    return any(re.search(r"(?<![a-z])" + re.escape(w), text) for w in words)


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c)).replace("'", "").replace("’", "")


class LocalPlateAnalyzer(PlateAnalyzer):
    name = "local-texto"

    def analyze(self, description, image, mime, catalog: list[Food]) -> PlateAnalysis:
        text = norm(description or "")
        if not text.strip():
            return PlateAnalysis((), 0.2, True, note="Recibimos la foto. Escribe también qué comió para calcular el hierro.",
                                 provider=self.name)
        # sinónimos más largos primero ("higado de pollo" antes que "higado")
        syn = sorted(((norm(s), f) for f in catalog for s in (f.synonyms + (f.name,))), key=lambda x: -len(x[0]))
        found: dict[str, DetectedFood] = {}
        taken = [False] * len(text)
        for s, f in syn:
            tail = r"(?:e?s)?" + (QU_SUFFIXES if len(s) >= 4 else "")
            for m in re.finditer(r"(?<![a-z])" + re.escape(s) + tail + r"(?![a-z])", text):
                if any(taken[m.start():m.end()]) or f.id in found:
                    continue
                for i in range(m.start(), m.end()):
                    taken[i] = True
                found[f.id] = DetectedFood(f.id, self._grams(text[:m.start()], f), 0.75)
        consistency = ("sopa" if _starts_word(text, SOUP_WORDS)
                       else "espesa" if _starts_word(text, THICK_WORDS) else "desconocida")
        words = [w for w in re.findall(r"[a-z]+", text) if w not in STOP]
        coverage = min(1.0, len(found) * 2.5 / max(1, len(words)))
        conf = round(min(0.85, 0.45 + 0.4 * coverage), 2) if found else 0.25
        q_hits = sum(1 for q in QUECHUA if re.search(r"(?<![a-z])" + q, text))
        return PlateAnalysis(tuple(found.values()), conf, True, consistency=consistency, provider=self.name,
                             language="qu" if q_hits >= 2 else ("mixto" if q_hits else "es"),
                             note="" if found else "No reconocimos alimentos; prueba escribiendo, por ejemplo: 'puré con 2 cucharadas de hígado'.")

    @staticmethod
    def _grams(before: str, f: Food) -> float:
        """Busca una cantidad justo antes del alimento: '2 cucharadas de', 'media presa de'."""
        window = before[-30:]
        m = re.search(r"(\d+(?:[.,]\d+)?|" + "|".join(NUM_WORDS) + r")\s*(" + "|".join(UNITS_G) + r")?\s*(de\s*)?$", window)
        if m:
            raw, unit = m.group(1), m.group(2)
            n = float(raw.replace(",", ".")) if raw[0].isdigit() else NUM_WORDS[raw]
            if unit:
                return n * UNITS_G[unit]
            if raw[0].isdigit() and n > 10:   # "40 g de"/"40 gramos"
                return n
        g = re.search(r"(\d+)\s*(g|gr|gramos)\s*(de\s*)?$", window)
        return float(g.group(1)) if g else f.portion_g


SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
# Frases de seguridad: si el pasaje elegido tiene una, va siempre en la respuesta (ADR-006).
SAFETY = ("no da dosis", "no diagnostica", "de inmediato", "no lo dejes", "personal de salud", "la confirma")
MAX_SENTENCES = 3
STEM = 5          # raíz: "vomita"/"vómitos" → "vomit", "guardo"/"guardar" → "guard"
SYNONYM_WEIGHT = 0.6
# Sinónimos de la pregunta (por raíz) → raíz que usa la base de conocimiento. Pesan menos que la palabra original.
QUERY_SYNONYMS = {"app": "kallp", "aplic": "kallp", "funci": "usar", "uso": "usar", "negra": "oscur",
                  "negro": "oscur", "gesta": "embar", "embar": "gesta", "barri": "estom", "panza": "estom",
                  "duele": "dolor", "doy": "dar", "darle": "dar", "deje": "dejas", "olvid": "dejas",
                  "chisp": "micro", "pecho": "lacta", "seno": "lacta", "sinto": "senal",
                  # cómo hablan las familias (E4-3): "caquita", "betarraga", "la posta", "le bajan"
                  "caqui": "hece", "popo": "hece", "betar": "beter", "posta": "estab", "bajan": "resta",
                  "exame": "dosaj", "anali": "dosaj",
                  # quechua (chanka y cusqueño): la base de conocimiento está en castellano
                  "mikhu": "alime", "mikun": "alime", "mikuy": "alime", "mikur": "alime", "hampi": "suple",
                  "munan": "quier", "yana": "oscur", "yanay": "oscur", "yanaa": "oscur", "isma": "hece",
                  "ismun": "hece", "ismay": "hece", "wiksa": "estom", "nanay": "dolor", "nanan": "dolor",
                  "unquy": "enfer", "unqun": "enfer", "unqus": "enfer", "lawa": "sopa", "lawat": "sopa", "kinwa": "quinu",
                  "hawas": "haba", "aycha": "carne", "wallp": "pollo", "chall": "pesca", "runtu": "huevo",
                  "nunu": "lacta", "nunuy": "lacta"}                       # ñuñu: norm() ya quita la tilde
# Frases de la pregunta → raíz que deben sumar ("¿cómo sé si tiene anemia?" busca las señales).
PHRASE_SYNONYMS = {"como se si": "senal", "como saber": "senal", "mas hierro": "ricos",
                   "examen de la sangre": "dosaj", "examen de sangre": "dosaj"}
# Preguntas por la forma ("¿cómo…?", "¿dónde…?") prefieren el pasaje cuyo título empieza igual.
INTERROGATIVES = ("que es", "como", "cuando", "cuanto tiempo", "donde")
# Pregunta por la cantidad del suplemento: SIEMPRE se responde con el pasaje que dice que la app no da dosis.
DOSE_RE = re.compile(r"\b(dosis|cuant[oa]s? (gotas?|gotitas?|ml|mililitros?|cucharad\w*|cucharit\w*|sobres?|tabletas?|"
                     r"jarabe|hierro|suplemento)|que cantidad|cantidad de (gotas|hierro|jarabe|suplemento))\b")
DOSE_MARKER = "no da dosis"
NO_INFO = "No tengo esa información. Consulta al personal de tu establecimiento de salud; ellos te orientarán."


def _stem(w: str) -> str:
    if w.startswith("sangrec"):              # "sangrecita" (alimento) no es "sangre" (signo de alarma)
        return "sangrec"
    if w.startswith("normal"):               # "¿es normal?" no es "la norma" (NTS 213)
        return "normal"
    if len(w) > 4 and w.endswith("s"):      # plural: "sopas" → "sopa", "gotas" → "gota"
        w = w[:-1]
    return w[:STEM]


def _tok(s: str) -> list[str]:
    return [_stem(w) for w in re.findall(r"[a-z]+", norm(s)) if w not in STOP and len(w) > 2]


def _words(s: str) -> str:
    return " ".join(re.findall(r"[a-z]+", norm(s)))


def query_terms(question: str) -> dict[str, float]:
    """Raíces de la pregunta con su peso: 1 la palabra escrita, menos sus sinónimos."""
    q = {w: 1.0 for w in _tok(question)}
    for w in list(q):
        if w in QUERY_SYNONYMS:
            q.setdefault(QUERY_SYNONYMS[w], SYNONYM_WEIGHT)
    nq = _words(question)
    for phrase, t in PHRASE_SYNONYMS.items():
        if phrase in nq:
            q.setdefault(t, SYNONYM_WEIGHT)
    return q


def is_dose_question(question: str) -> bool:
    return bool(DOSE_RE.search(_words(question)))


SOURCE_RE = re.compile(r"\s*\[Fuente:\s*([^\]]+)\]\s*$")


def pop_source(p: str) -> tuple[str, str]:
    """'Texto. [Fuente: NTS 213, 5.4.3]' → ('Texto.', 'NTS 213, 5.4.3'). La fuente no cuenta para buscar."""
    m = SOURCE_RE.search(p)
    return (p[:m.start()], m.group(1).strip()) if m else (p, "")


def split_passage(p: str) -> tuple[str, list[str]]:
    """'Título: texto. Más texto.' → ('Título', ['Texto.', 'Más texto.'])."""
    title, body = "", p
    head, sep, rest = p.partition(": ")
    if sep and len(head) <= 70 and "." not in head:
        title, body = head, rest
    sentences = [s.strip() for s in SENTENCE_RE.split(body) if s.strip()]
    return title, sentences


def _capitalize(s: str) -> str:
    return s[:1].upper() + s[1:]


class LocalAssistant(FamilyAssistant):
    """Recuperación en dos pasos (E4-1): BM25 elige el pasaje y luego se responde solo con
    las 1 a 3 frases que tocan la pregunta, no con el párrafo entero. Si el pasaje tiene
    fuente (``[Fuente: …]``), se cita al final."""

    def answer(self, question, context):
        raw = [pop_source(p.strip()) for p in context.split("\n\n") if p.strip()]
        passages, sources = [p for p, _ in raw], dict(raw)
        docs = [_tok(p) for p in passages]
        q = query_terms(question)
        N, avg = len(docs), sum(len(d) for d in docs) / max(1, len(docs))
        df = Counter(w for d in docs for w in set(d))
        idf = lambda w: math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5))
        nq = _words(question)
        asks = [x for x in INTERROGATIVES if re.search(r"\b" + x + r"\b", nq)]

        if is_dose_question(question):
            best = next((p for p in passages if DOSE_MARKER in norm(p)), None)
            if best:
                return self._reply(best, q, idf, sources), "local"

        best, best_s = None, 0.0
        for p, d in zip(passages, docs):
            tf = Counter(d)
            s = sum(wq * idf(w) * tf[w] * 2.2 / (tf[w] + 1.2 * (0.25 + 0.75 * len(d) / avg))
                    for w, wq in q.items() if w in tf)
            if s <= 0:
                continue
            title = split_passage(p)[0]
            # El título dice de qué trata el pasaje: "¿qué es la anemia?" debe ir a "Qué es la anemia".
            s += 0.5 * sum(wq * idf(w) for w, wq in q.items() if w in set(_tok(title)))
            if any(_words(title).startswith(x) for x in asks):
                s += 1.5
            if s > best_s:
                best, best_s = p, s
        if not best or best_s < 0.5:
            return NO_INFO, "local"
        return self._reply(best, q, idf, sources), "local"

    def _reply(self, passage: str, q: dict[str, float], idf, sources: dict[str, str]) -> str:
        answer = self.extract(passage, q, idf)
        source = sources.get(passage)
        return f"{answer} (Fuente: {source})" if source else answer

    @staticmethod
    def extract(passage: str, q, idf) -> str:
        weights = q if isinstance(q, dict) else {w: 1.0 for w in q}
        title, sentences = split_passage(passage)
        if len(sentences) <= 1:
            return _capitalize(sentences[0]) if sentences else passage
        if _words(title).startswith("como "):     # un procedimiento se responde completo, paso a paso
            return " ".join(_capitalize(x) for x in sentences[:MAX_SENTENCES])
        title_words = set(_tok(title))

        def score(i: int, s: str) -> float:
            words = set(_tok(s)) | (title_words if i == 0 else set())   # el título le da contexto a la primera frase
            return sum(wq * idf(w) for w, wq in weights.items() if w in words)

        scores = [score(i, s) for i, s in enumerate(sentences)]
        top = max(scores)
        if top <= 0:
            chosen = {0}
        else:
            ranked = sorted(range(len(sentences)), key=lambda i: -scores[i])
            chosen = {i for i in ranked[:MAX_SENTENCES] if scores[i] >= 0.35 * top}
        safety = [i for i, s in enumerate(sentences) if any(m in norm(s) for m in SAFETY)]
        for i in safety:
            if i not in chosen:
                if len(chosen) >= MAX_SENTENCES:
                    chosen.remove(min(chosen - set(safety), key=lambda j: scores[j], default=max(chosen)))
                chosen.add(i)
        return " ".join(_capitalize(sentences[i]) for i in sorted(chosen))
