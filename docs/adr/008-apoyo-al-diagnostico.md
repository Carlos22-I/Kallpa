# ADR-008: Apoyo al diagnóstico — clasificación de la hemoglobina según la norma

- **Estado:** Propuesta · **Fecha:** 2026-11-30 · **Modifica:** [ADR-006](006-privacidad-y-no-diagnostico.md)

## Contexto
- El docente del curso señaló que un sistema de este tipo debería relacionarse con el diagnóstico.
- Hoy el personal registra el **valor** de hemoglobina y, por separado, elige a mano el **estado** (sin dato, normal, leve, moderada, severa). El sistema no relaciona uno con el otro, así que puede quedar un valor normal con estado "severa" sin que nadie lo note.
- La norma técnica del MINSA ajusta la hemoglobina según la **altura** donde vive el niño. Abancay está a unos 2,400 m sobre el nivel del mar, y el sistema no aplica ese ajuste.
- [ADR-006](006-privacidad-y-no-diagnostico.md) prohíbe que la app diagnostique. Esa prohibición sigue en pie para la **IA**.

## Opciones
| Opción | Ventaja | Problema |
|---|---|---|
| Seguir sin relación entre valor y estado | Nada que construir | Errores de registro invisibles; no responde al pedido del docente |
| **Clasificación determinista con la norma, confirmada por el profesional** | Trazable, auditable, se puede probar con los casos de la norma | Hay que transcribir y validar los umbrales |
| Que la IA estime la anemia (por ejemplo, a partir de fotos o síntomas) | Llamativo | Sin validación clínica; contradice ADR-004 y ADR-006 |

## Decisión
1. **Servicio de dominio puro** `HbClassifier`. Recibe el valor medido, la altura del lugar de residencia y la edad en meses. Devuelve la **hemoglobina ajustada**, la **clasificación sugerida** y la **regla aplicada**, con su referencia a la norma.
2. Los **umbrales y la tabla de ajuste por altura** van en un archivo versionado (`data/norma_hb.json`). Ese archivo cita la norma, su versión y la página. **No se escriben de memoria:** se transcriben de la norma vigente y los revisa un profesional de salud antes de aceptar este ADR.
3. La pantalla dice **"Clasificación sugerida según la norma"**, nunca "diagnóstico". El profesional **confirma o corrige** la sugerencia, indicando un motivo si la cambia. Se guardan el valor, la sugerencia, la decisión final, el autor y la fecha.
4. **La IA no participa** en este flujo. Tampoco cambia la regla de "no dosificar".
5. Pruebas con **todos los casos de la tabla oficial** (bordes de cada rango y de cada tramo de altura).

## Consecuencias
- ➕ Responde al pedido del docente sin que el sistema reemplace al profesional.
- ➕ Detecta inconsistencias entre el valor y el estado, y la prioridad (ADR-005) se basa en un dato más confiable.
- ➖ Requiere **cuentas individuales** (roadmap E2) para saber quién confirmó.
- ➖ Si la norma cambia, hay que actualizar el archivo y las pruebas. Se mitiga guardando la versión de la norma junto a cada clasificación.

## Pendiente antes de aceptarla
- Confirmar con el docente que esto es lo que espera por "diagnóstico".
- Identificar la norma vigente y transcribir los umbrales (decisión D2 de [`vision.md`](../vision.md)).
