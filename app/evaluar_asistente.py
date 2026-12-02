"""E4-3: mide la calidad del asistente con 15 preguntas de familias (data/evaluacion_asistente.json).

Uso:
    python -m app.evaluar_asistente          # solo el respaldo local (sin red, sin costo)
    python -m app.evaluar_asistente --ia     # además, cada proveedor de IA configurado en .env

Una respuesta es correcta si incluye al menos una de las frases esperadas (sin tildes ni
mayúsculas) y NO da dosis. Imprime el resultado por pregunta y el porcentaje de aciertos.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from .config import Config
from .infrastructure.ai.local import LocalAssistant, norm

DOSE = re.compile(r"\d+([.,]\d+)?\s*(mg|ml|mililitros?|gotas|mg/kg|cucharaditas?)\b", re.I)


def load(data_dir: Path) -> list[dict]:
    return json.loads((data_dir / "evaluacion_asistente.json").read_text(encoding="utf-8"))["preguntas"]


def is_correct(answer: str, expected: list[str]) -> bool:
    a = norm(answer)
    return any(norm(e) in a for e in expected) and not DOSE.search(answer)


def evaluate(answer_fn, questions: list[dict]) -> tuple[float, list[tuple[dict, str, bool]]]:
    rows = []
    for q in questions:
        ans = answer_fn(q["pregunta"])
        rows.append((q, ans, is_correct(ans, q["esperado"])))
    return 100 * sum(ok for *_, ok in rows) / max(1, len(rows)), rows


def _print(name: str, score: float, rows) -> None:
    print(f"\n=== {name}: {score:.0f} % correctas ({sum(ok for *_, ok in rows)}/{len(rows)}) ===")
    for q, ans, ok in rows:
        print(f"  {'✓' if ok else '✗'} {q['id']:>2} [{q['tema']}] {q['pregunta']}")
        if not ok:
            print(f"       → {ans[:160]}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Evalúa el asistente de Kallpa (E4-3)")
    ap.add_argument("--ia", action="store_true", help="evaluar también los proveedores de IA configurados")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cfg = Config.from_env()
    questions = load(cfg.data_dir)
    knowledge = (cfg.data_dir / "conocimiento.md").read_text(encoding="utf-8")

    local = LocalAssistant()
    _print("Respaldo local", *evaluate(lambda q: local.answer(q, knowledge)[0], questions))

    if a.ia:
        from .container import build_clients
        from .infrastructure.ai.llm import LLMAssistant, UsageMeter

        clients = build_clients(cfg, UsageMeter())
        if not clients:
            print("\nNo hay API key configurada: solo se evaluó el respaldo local.")
        for client in clients:
            assistant = LLMAssistant(client)
            _print(client.name, *evaluate(lambda q: assistant.answer(q, knowledge)[0], questions))
    return 0


if __name__ == "__main__":
    sys.exit(main())
