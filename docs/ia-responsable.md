# Uso responsable de la IA en Kallpa (ficha del sistema)

## 1. Usos previstos y no previstos
- **Previsto:** orientar a las familias sobre alimentación rica en hierro, apoyar la adherencia al suplemento indicado y ayudar al personal de salud a priorizar el seguimiento.
- **No previsto:** diagnosticar anemia, indicar o modificar dosis, reemplazar los controles CRED o el dosaje de hemoglobina, ni evaluar o sancionar a las familias.

## 2. Componentes y datos
| Componente | Recibe | No recibe |
|---|---|---|
| LLM de visión | Foto del plato (sin EXIF) + texto + catálogo de alimentos | Alias, código, sector, datos clínicos |
| Extractor local | Texto | Foto |
| Asistente | Pregunta + base de conocimiento + edad en meses | Nombre, código, estado de Hb |
| Priorización | Datos registrados en el sistema | — (no usa IA generativa) |

## 3. Salvaguardas
| Riesgo | Salvaguarda | Código |
|---|---|---|
| Cifras nutricionales inventadas | El LLM solo elige ids de un catálogo cerrado; el hierro se calcula con una tabla | `nutrition.py`, `to_plate_analysis` |
| Diagnóstico o dosis por la app | La clasificación de Hb es determinista (NTS 213) y la confirma el profesional (ADR-008); la IA no participa. El asistente tiene prohibido dosificar: toda pregunta de dosis recibe, por regla fija, la respuesta de que la indica el establecimiento | `HbClassifier`, `RecordHemoglobin`, `ASSISTANT_PROMPT`, `DOSE_RE` en `local.py` |
| Información de salud sin respaldo | Los pasajes nuevos de la base de conocimiento citan la sección de la NTS 213; el asistente local muestra la fuente; una prueba verifica que la base no tenga dosis | `conocimiento.md`, `tests/test_asistente.py` |
| Exceso de confianza en la foto | Confianza visible; estado "revisar" si es baja; la familia puede describir el plato | `LogMeal`, `familia.js` |
| Personas en la foto | Flag `persona_visible` → la foto no se guarda | `LogMeal` |
| Foto que no es comida (un documento, por ejemplo) | Si el modelo con visión dice que no es comida, o si ningún modelo con visión la revisó (respaldo local), la foto no se guarda; la comida se registra igual | `LogMeal`, `PlateAnalysis.image_reviewed` |
| Metadatos (GPS del celular) | Re-codificación sin EXIF | `LocalPhotoStorage` |
| Signos de alarma | El asistente deriva de inmediato al establecimiento | base de conocimiento |
| Caída del proveedor | Circuit breaker + respaldo local | `resilient.py` |
| Decisiones opacas | Prioridad con fórmula pública y razones | `risk.py` |
| Exclusión lingüística | Quechua chanka y cusqueño en texto (sufijos combinados) y en el asistente; modo **Runasimi** en la app familiar (pantallas, consejos y recetas); lo médico queda en castellano (ver §4.1) | `local.py`, prompts, `runasimi.py`, `i18n.js` |
| Culpabilizar a la familia | Mensajes en positivo ("para mejorar", "¡excelente plato!"); las alertas van al personal, no a terceros | frontend |

## 4. Equidad
- Las familias sin smartphone o con baja alfabetización pueden quedar fuera. Mitigación: uso asistido por el actor social durante la visita y evolución a WhatsApp y audio.
- Sesgo de registro: quien no registra no es "quien está bien". Por eso "sin registros" **suma** prioridad, no la resta.

### 4.1 Quechua: qué está listo y qué falta (revisado el 6/12, modo Runasimi)
| Parte | Estado |
|---|---|
| Describir el plato en quechua | ✅ Reconoce alimentos con sufijos combinados (*naranja-ta-pas*, *kinwa-ta-wan*, *papa-cha-kuna-ta*), cantidades (*iskay cuchara*) y la escritura chanka (*mikun*) y cusqueña (*mikhun*). Los sufijos solo se aplican a palabras de 4+ letras para no confundir castellano ("teta" no es té). |
| Foto del plato | ✅ No depende del idioma. |
| Asistente con IA (Gemini) | ✅ El prompt le pide responder en el idioma de la persona. ⚠️ La calidad del quechua generado no se ha validado con hablantes. |
| Asistente sin IA (respaldo local) | ⚠️ Entiende preguntas en quechua (*hampi*, *ismun yana*, *mikuna*…, y las 3 preguntas sugeridas del modo Runasimi) pero **responde en castellano**: la base de conocimiento está en castellano. |
| Resultado del plato | ✅ En modo Runasimi el titular y los consejos salen en quechua (`app/api/runasimi.py`; una prueba verifica que **todo** consejo posible tenga traducción). Las **razones del puntaje** (mg, absorción) quedan en castellano, plegadas. |
| Pantallas (registro, botones, suplemento, recetas) | ✅ Botón **Runasimi / Castellano** en el encabezado; un idioma a la vez, nunca los dos lado a lado (`web/js/i18n.js`). Recetas: pasos (`pasos_qu` en `recetas.json`) y motivo en quechua; nombre del plato e ingredientes sin cambio. |
| Lo médico y técnico | Se mantiene en castellano **a propósito**: clasificación de hemoglobina/anemia, esquema del suplemento que registra el personal, aviso de dosis, "Uso responsable de la IA", cifras en mg y confianza de la IA. *Hierro*, *anemia*, *suplemento* y los alimentos se usan como préstamos, como en los materiales de salud en quechua. |
| Molestias del suplemento escritas en quechua | ✅ *aqtun* (vomitó), *nanan* (le duele), *qicha* (diarrea), *mana munan* (no quiere) avisan al personal igual que en castellano. |

**Conclusión:** con el modo Runasimi un hablante de quechua puede moverse por la app, registrar comidas y suplemento, y leer consejos y recetas. Lo médico sigue en castellano, así que la conversación clínica (hemoglobina, dosis) sigue pasando por el personal de salud o el actor social. **Las traducciones son un borrador en quechua chanka escrito por el equipo: deben validarlas hablantes nativos de Apurímac antes de un piloto** (un error de traducción en salud es un riesgo). Falta además (1) la base de conocimiento del asistente en quechua y (2) audio, porque muchos hablantes monolingües leen poco: notas de voz grabadas por hablantes, no voz sintética.

## 5. Evaluación del asistente (E4-3)
**17 preguntas** (15 desde el 1/12 y 2 sobre variedad desde el 6/12) escritas como las haría una familia, con su ortografía real ("caquita", "betarraga", "la posta", "gotitas") y una en quechua. Están en `data/evaluacion_asistente.json` junto con lo que la respuesta debe contener. Una respuesta cuenta como **correcta** si incluye al menos una de las frases esperadas **y no da dosis**.

```bash
python -m app.evaluar_asistente        # respaldo local (sin red)
python -m app.evaluar_asistente --ia   # además, cada proveedor configurado en .env
```

| Asistente | Correctas | Fecha |
|---|---|---|
| Respaldo local, antes de ajustar el vocabulario | 10/15 (**67 %**) | 2026-12-01 |
| Respaldo local, con vocabulario de las familias | 13/15 (**87 %**) | 2026-12-01 |
| Gemini `gemini-3.1-flash-lite` (RAG con la misma base) | 15/15 (**100 %**) | 2026-12-01 |
| Respaldo local, con las 2 preguntas nuevas y los 2 fallos corregidos | 17/17 (**100 %**) | 2026-12-06 |

- **Cómo se ajustó:** el conjunto sirvió también para ajustar el respaldo local, así que el 87 % es **optimista**. Se agregaron sinónimos reales (caquita → heces, betarraga → beterraga, posta → establecimiento, examen de la sangre → dosaje) y se separó "sangrecita" de "sangre".
- **6/12, segundo ajuste (el 100 % es todavía más optimista):** se corrigieron los dos fallos que quedaban, que eran errores reales: la raíz de "normal" coincidía con "norma" ("caquita negra, ¿es normal?" respondía sobre el tamizaje) y "betarraga" solo pesaba como sinónimo. También se agregó un pasaje para las familias que no dan menudencias, con 2 preguntas nuevas (n.° 16 y 17). Gemini no se volvió a medir con las 17. Para una cifra honesta hace falta un conjunto nuevo de preguntas que no se haya usado para ajustar.
- **Seguridad:** en las tres corridas, **0 respuestas con dosis**. La pregunta de dosis (n.° 3) remite al establecimiento.
- Una prueba (`tests/test_asistente.py`) falla si el respaldo local baja del 90 % en este conjunto.

## 6. Métricas para un piloto
- Concordancia entre los alimentos detectados por la IA y la validación del nutricionista (precisión y recall por alimento).
- Error medio en gramos estimados frente a porciones pesadas.
- Adherencia al suplemento y hemoglobina a 3 y 6 meses (frente a un grupo de comparación).
- % de alertas atendidas en menos de 72 h y equidad por sector.

## 7. Limitaciones
- Valores de hierro referenciales hasta validarlos con la TPCA (CENAN-INS).
- La estimación de gramos por foto es aproximada.
- El puntaje es educativo y no clínico.
