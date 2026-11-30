# Visión del producto — Kallpa

- **Estado:** Borrador para revisión del equipo · **Fecha:** 2026-11-30
- **Por qué existe este documento:** el código avanzó más rápido que la definición del producto. No está escrito para quién es cada pantalla, qué se espera de ella ni qué queda fuera. Este documento hace un **replanteamiento** (volver a la fase de *Inception*): fija la visión, los usuarios y el alcance antes de seguir agregando funciones. La planificación está en [`roadmap.md`](roadmap.md).

---

## 1. Problema
En Apurímac, el 55.8 % de los niños de 6 a 35 meses tenía anemia en 2023 (MIDIS, con datos del INEI/ENDES). Entre un control y otro, el establecimiento de salud no sabe si la familia da el suplemento de hierro ni qué come el niño. Se entera del abandono semanas después.

## 2. Visión
> Que cada familia de Abancay sepa, todos los días, si su niño está recibiendo el hierro que necesita, y que el establecimiento de salud sepa **a quién atender primero, por qué, y con qué evidencia**.

## 3. Usuarios y roles

| Rol | Qué necesita | Qué le damos hoy | Qué falta |
|---|---|---|---|
| **Familia** (madre, padre o cuidador) | Saber si el plato tiene suficiente hierro; recordar el suplemento; resolver dudas | Foto o texto del plato, puntaje, suplemento, recetas, asistente | Un asistente que responda bien (§6.3); ver y borrar sus datos |
| **Enfermera CRED** | Saber a quién visitar, registrar la hemoglobina y clasificar la anemia | Lista priorizada, alertas, ruta, registro del valor y del estado | **Cuenta propia**, **clasificación de la hemoglobina con la norma** (§6.1), ficha del niño |
| **Nutricionista** | Revisar qué comen los niños de riesgo y corregir lo que la IA detectó | Lista de comidas por niño (API) | Pantalla propia, validación de las detecciones, preguntas frecuentes de las familias |
| **Actor social** | Ruta del día y datos mínimos para la visita | Ruta en el panel | Vista simple en el celular, sin datos clínicos |
| **Jefe del establecimiento** | Indicadores por sector | KPIs y riesgo por sector | Reporte exportable e historial de quién registró qué |

> Hoy **los cuatro roles de salud comparten un solo token** y ven la misma pantalla. Por eso "el panel de los médicos no está definido": no se decidió qué ve y qué puede hacer cada uno.

## 4. Alcance

**Dentro**
- La familia registra comidas y el suplemento, y recibe orientación.
- El personal prioriza, registra la hemoglobina y recibe una **clasificación sugerida** según la norma técnica (apoyo al diagnóstico, [ADR-008](adr/008-apoyo-al-diagnostico.md)).
- Una política de retención y eliminación de datos ([ADR-009](adr/009-retencion-de-datos.md)).

**Fuera (no-objetivos)**
- **La IA no diagnostica.** El diagnóstico lo confirma el profesional de salud.
- **No indica ni ajusta dosis** de suplemento.
- No reemplaza el HIS-MINSA, el padrón nominal ni el control CRED.
- No hay app nativa ni WhatsApp en esta etapa.

## 5. Principios
1. **La IA percibe, el dominio calcula** ([ADR-004](adr/004-llm-percibe-dominio-calcula.md)).
2. **El sistema sugiere y el profesional decide.** Toda clasificación clínica es una sugerencia trazable a la norma y la confirma una persona identificada.
3. **Privacidad por diseño:** guardar lo mínimo, borrar a tiempo y dar a la familia control sobre sus datos.
4. **Funciona con mala señal:** respaldo local y fotos livianas.

## 6. Funcionalidades: estado actual y esperado

Leyenda: ✅ hecho · 🟡 parcial · ⬜ no existe

### 6.1 Apoyo al diagnóstico
| Funcionalidad | Estado | Nota |
|---|---|---|
| Registrar el valor de hemoglobina y su fecha | ✅ | `UpdateChildClinical` |
| Clasificar el valor (normal, leve, moderada, severa) | ⬜ | Hoy el estado se elige a mano y **no se relaciona con el valor** |
| Ajuste por altura (Abancay está a unos 2,400 m sobre el nivel del mar) | ⬜ | Lo exige la norma técnica del MINSA |
| Confirmación por el profesional, con autor y fecha | ⬜ | Requiere cuentas (§6.2) |

### 6.2 Panel de salud
| Funcionalidad | Estado | Nota |
|---|---|---|
| Priorización 0–100 con razones | ✅ | [ADR-005](adr/005-priorizacion-explicable.md) |
| Alertas, ruta de visitas, riesgo por sector | ✅ | |
| Cuentas individuales y roles | ⬜ | Hoy hay un solo `PANEL_TOKEN` compartido |
| Ficha del niño (historial de hemoglobina, comidas y suplemento) | 🟡 | Los datos están; la vista no |
| Bitácora de quién cambió qué | ⬜ | |

### 6.3 Asistente para familias
| Funcionalidad | Estado | Nota |
|---|---|---|
| Responder con un LLM y la base de conocimiento (RAG) | 🟡 | Solo con API key; la base tiene 29 párrafos |
| Respaldo sin IA | 🟡 | BM25 devuelve **el párrafo entero** más parecido; por eso las respuestas parecen poco inteligentes |
| Recordar la conversación | ⬜ | Cada pregunta va sola |
| El personal revisa las preguntas sin respuesta | ⬜ | Las preguntas no se guardan |
| Indicador "Kallpa está pensando…" | ✅ | |

### 6.4 Datos
| Funcionalidad | Estado | Nota |
|---|---|---|
| Persistencia en PostgreSQL (Neon) | ✅ | [ADR-003](adr/003-sqlite-a-postgresql.md). Es **persistencia, no retención** |
| Plazos de conservación y borrado automático | ⬜ | [ADR-009](adr/009-retencion-de-datos.md) |
| La familia elimina sus datos | ⬜ | |

## 7. Decisiones abiertas (para conversar en equipo)
| # | Pregunta | Por qué importa |
|---|---|---|
| D1 | ¿La población es **menores de 5 años** (lo que valida el registro) o **6 a 35 meses** (lo que dice el panel y las cifras)? | Hoy el código y los textos dicen cosas distintas |
| D2 | ¿Qué norma técnica de hemoglobina usamos, en qué versión, y quién valida los umbrales? | Es la base de ADR-008 |
| D3 | ¿Qué roles entran en la Fase 2? ¿Los cuatro, o enfermera y nutricionista primero? | Define el tamaño de la épica de cuentas |
| D4 | ¿Cuánto tiempo guardamos fotos, comidas y datos clínicos? | ADR-009 propone valores, pero hay que acordarlos |
| D5 | ¿Qué espera el docente por "diagnóstico"? | Confirmar que el apoyo al diagnóstico de ADR-008 responde a lo que pidió |

## 8. Cómo sabremos que vamos bien
- **Fase 1 (hackatón, 6/12):** demo pública funcionando, video publicado, Devpost completo.
- **Fase 2 (curso):** cada rol tiene su cuenta y su vista; la hemoglobina se clasifica con la norma y 100 % de los casos de prueba de la norma pasan; el asistente responde la pregunta concreta en lugar de pegar un párrafo; la política de retención está implementada y probada.
- **Piloto (después):** las métricas de [`ia-responsable.md` §5](ia-responsable.md).
