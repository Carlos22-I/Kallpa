# Plan de entrega y verificación

**Fecha límite:** lunes 7 de diciembre de 2026, 17:00 (GMT-5). Recomendado: enviar el **domingo 6** (se puede editar hasta la hora límite).

## 0. Pendientes (actualizado el domingo 6/12 por la noche)
Lo de hoy ya está en `main` y desplegado: ficha del niño con evolución (#43), app familiar con barra inferior y foto como acción principal (#44), capturas y portada nuevas (#45). Desde aquí **solo correcciones de texto** (ver `roadmap.md`).

| # | Pendiente | Quién | Hecho cuando… |
|---|---|---|---|
| P1 | **Grabar y subir el video** (F1-6/F1-7) con el guion ya ajustado a la ficha y las pestañas nuevas | Equipo | URL de YouTube "No listado" |
| P2 | **Devpost:** enlace `kallpa-ieq6`, URL del video, capturas nuevas (`docs/capturas/01`, `07`, `08`) y texto de `devpost.md` | Equipo | Devpost enviado antes del lunes 7/12, 17:00 |
| P3 | Elegibilidad (§1) y ensayo de la defensa (§5) | Los 3 | Casillas marcadas |
| P4 | **Después de la entrega:** Carlos cambia `PANEL_TOKEN` en Render (se usó en capturas y quedó en historiales de terminal) | Carlos | Token nuevo; el anterior ya no entra |
| P5 | Opcional: `ANTHROPIC_API_KEY` en Render para usar Claude antes que Gemini (hoy la IA corre solo con Gemini gratis) | Carlos | `/api/health` lista `claude:…` primero |
| P6 | ✅ 6/12: regla "Preparación espesa (+10)" revisada (ahora "segundo, puré o papilla, no sopa"), con consejos ordenados por impacto, edad, gaseosa, titular del resultado y 24 pruebas nuevas | — | Hecho (PR "puntaje-plato") |

> Render no siempre despliega solo al unir un PR: si a los ~15 min el sitio no cambió, Carlos hace **Manual Deploy → Deploy latest commit**.

## 1. Elegibilidad
- [ ] Todos son estudiantes y mayores de edad, y están registrados en el hackatón y agregados al proyecto.
- [ ] Si para todos es su primera hackatón, postulen al premio de principiantes (US$ 500).
- [ ] Lean las reglas completas: el proyecto debe crearse durante el periodo del evento.

## 2. Requisitos de Devpost → entregable
| # | Requisito | Dónde | Estado |
|---|---|---|---|
| 1 | Nombre y descripción | `docs/devpost.md` | ✅ |
| 2 | Problema y solución (para quién) | `docs/devpost.md` | ✅ |
| 3 | Implementación de IA | `docs/devpost.md`, `README.md` | ✅ |
| 4 | Demo funcional + acceso | `render.yaml`, `docs/despliegue.md` | ✅ https://kallpa-ieq6.onrender.com (Render + Neon, Gemini) |
| 5 | Capturas | `docs/capturas/` | ✅ 6/12 con el diseño nuevo: `01` foto real (pollo a la brasa, 82/100 con Gemini), panel, ruta, ficha con evolución, dosaje y app familiar (`tools/capturas.mjs`) |
| 6 | Repositorio con instrucciones | `README.md` | ✅ https://github.com/Carlos22-I/Kallpa (público) |
| 7 | Video de 2 a 4 min | `docs/guion-video.md` | ⬜ grabar |

## 3. Criterios → evidencia
La página muestra dos versiones de los criterios (30/30/20/20 y 25/25/20/15/15); cubrimos ambas.

| Criterio | Evidencia |
|---|---|
| Innovación y creatividad (30 / 25) | Problema crítico de Apurímac; foto del plato con alimentos andinos y quechua; une familia y establecimiento en un solo flujo |
| Ejecución técnica (30 / 25) | Hexagonal, Bridge + Strategy, circuit breaker, RAG + BM25, priorización, recomendador, 2-opt, 266 pruebas, CI, Docker |
| Diseño y UX (20 / 15) | Resultado con puntaje, iconos y consejos concretos; registro en 3 pasos; panel accionable |
| Presentación e impacto (20 / 20) | 55.8 % de anemia; impacto en la adherencia; listo para un piloto; video con un caso real |
| IA y uso responsable (15) | "La IA percibe, el dominio calcula"; no diagnostica ni dosifica; privacidad; `docs/ia-responsable.md` |

## 4. Para el curso
- [x] `docs/arquitectura.md` v1.1 (drivers, atributos de calidad QA1–QA12, C4, vistas dinámicas de la comida y del dosaje, datos, despliegue, patrones, SOLID, seguridad, pruebas, riesgos).
- [x] `docs/adr/` (9 ADRs) y `docs/diagramas/*.png` (7 diagramas, regenerados el 1/12).
- [ ] Ensayar la defensa (abajo) y dividir las preguntas entre los tres integrantes.

### 4.1 Guion de defensa: "la IA no diagnostica, el sistema sí clasifica"

**Idea en una frase:** *Kallpa no le pregunta a una IA si el niño tiene anemia. Aplica la tabla del MINSA, muestra la regla que usó y deja que la enfermera decida.*

**Demostración (1 minuto, en el panel):**
1. Elegir un niño de **Tamburco** de unos 10 meses y escribir **Hb 11.9** → "Ver clasificación sugerida".
2. Mostrar la línea *"11.9 − 1.8 por altura (2,612 m) = Hb ajustada 10.1 g/dL → Anemia leve"* y abrir "Regla aplicada" (Tabla 1 y Tabla 13 de la RM 429-2024).
3. Remarcar que **sin el ajuste por altura, 11.9 parecería normal**: ese es el error que el sistema evita.
4. Cambiar la clasificación a "Sin anemia" **sin motivo** → el sistema lo rechaza. Escribir un motivo → se guarda y queda en el historial como "corregida".

**Preguntas probables y respuesta corta:**

| Pregunta | Respuesta | Respaldo |
|---|---|---|
| ¿El sistema diagnostica? | No. **Sugiere** la clasificación con la norma, y la decisión y la firma son del profesional. La pantalla dice "sugerida según la NTS 213". | ADR-008, `RecordHemoglobin` |
| ¿Por qué no usar IA para eso? | Porque la norma ya es una regla exacta. Una regla determinista se puede probar contra la norma y auditar; un modelo estadístico podría equivocarse y no explica qué fila aplicó. Además no tenemos validación clínica para un modelo. | ADR-004, ADR-006, QA9 |
| ¿Entonces dónde está la IA? | En la **percepción**: reconocer los alimentos de la foto o del texto (incluso en quechua) y conversar con la familia. Los números (hierro, Hb ajustada, clasificación) los calcula el dominio. | ADR-004, §7 |
| ¿Cómo saben que las tablas están bien? | Están en `data/norma_hb.json` con su fuente y página. El archivo se valida al iniciar: si un tramo queda con un hueco o los umbrales se desordenan, la app no arranca. Hay pruebas para **cada borde** (9.4 y 9.5, 2,499 y 2,500 m…). Falta que un profesional compare la transcripción con el PDF, y por eso el ADR-008 sigue como *Propuesta*. | `tests/test_hemoglobina.py` |
| ¿Y si la norma cambia? | Se edita el archivo versionado, no el código. Cada dosaje guarda la versión de la norma que se usó. | Patrón "reglas como datos" |
| ¿Qué altura usan? | La de residencia de los últimos 4 meses, como pide la norma. Por defecto usamos la del sector, tomada de un modelo de elevación, y el profesional puede cambiarla. | NTS 213, 5.3.2 |
| ¿Qué pasa si la enfermera no está de acuerdo? | Puede corregir, pero tiene que escribir el motivo. Queda registrado y se publica el evento `HbClassificationOverridden` para auditoría. | QA10 |
| ¿Y en menores de 6 meses? | La norma no da niveles: el sistema sugiere "con anemia" y el profesional elige el nivel. | Tabla 13 |
| ¿El asistente puede dar dosis? | No. Una regla fija detecta las preguntas de cantidad y responde que la indica el establecimiento, y una prueba verifica que la base de conocimiento no tenga dosis. | QA12, `DOSE_RE` |
| ¿Qué pasa si cae la IA? | El circuit breaker corta tras 3 fallas y responde el modelo local. El apoyo al diagnóstico no depende de la IA. | ADR-002 |
| ¿Cómo protegen los datos? | Código familiar sin DNI, fotos sin EXIF, la foto se descarta si aparece una persona, y la familia puede **eliminar sus datos** en una sola transacción. | ADR-006, ADR-009, QA11 |
| ¿Qué falta para un piloto? | Validación clínica de las tablas, cuentas con roles para firmar la confirmación, convenio con la DIRESA y plazos de retención. | §12 de `arquitectura.md` |

**Frase de cierre:** *"Usamos la IA donde agrega valor (entender un plato andino descrito en quechua) y reglas donde la norma ya es exacta (clasificar la hemoglobina). Así el sistema ayuda al personal de salud sin reemplazarlo."*

## 5. Cronograma (15 días)
| Fechas | Tarea |
|---|---|
| 22–23 nov | Ejecutar en local, repartir roles, crear el repo |
| 24–27 nov | API key (Claude o Gemini gratis); probar **10+ fotos reales de platos de Abancay** y ajustar el prompt y el catálogo |
| 24–28 nov | **Validar los valores de hierro** con la TPCA (CENAN-INS) y, si pueden, con un nutricionista o enfermera; ampliar sinónimos en quechua |
| 27–30 nov | Personalizar la UI, probar en celulares reales, poner los nombres del equipo |
| 29 nov | Desplegar en Render |
| 30 nov–2 dic | (Muy recomendado) Mostrarlo a personal de un establecimiento de Abancay y citar su opinión |
| 1–3 dic | Grabar y editar el video con subtítulos en inglés |
| 4–5 dic | Capturas finales y completar Devpost |
| **6 dic** | **Enviar** |
| 7–14 dic | Mantener la demo despierta para el jurado |
