# ADR-008: Apoyo al diagnóstico — clasificación de la hemoglobina según la norma

- **Estado:** Propuesta (implementada el 2026-12-01; ver "Por qué sigue en propuesta") · **Fecha:** 2026-11-30 · **Modifica:** [ADR-006](006-privacidad-y-no-diagnostico.md)
- **Fuente normativa:** NTS N.° 213-MINSA/DGIESP-2024, aprobada por la RM N.° 251-2024-MINSA y **modificada por la RM N.° 429-2024-MINSA**, que reemplaza las Tablas 1 y 13 ([`docs/referencias/`](../referencias/)).

## Contexto
- El docente del curso señaló que un sistema de este tipo debería relacionarse con el diagnóstico.
- Hoy el personal registra el **valor** de hemoglobina y, por separado, elige a mano el **estado** (sin dato, normal, leve, moderada, severa). El sistema no relaciona uno con el otro, así que puede quedar un valor normal con estado "severa" sin que nadie lo note.
- La norma obliga a ajustar la hemoglobina según la altura en zonas por encima de 500 m s. n. m., considerando dónde vivió el niño los **últimos 4 meses** (NTS 213, 5.3.2). Kallpa no aplica ese ajuste.
- La misma norma indica que el sistema HIS **ajusta automáticamente** el valor observado (5.3.3). Que Kallpa también lo calcule va en línea con la práctica del MINSA.
- [ADR-006](006-privacidad-y-no-diagnostico.md) prohíbe que la app diagnostique. Esa prohibición sigue en pie para la **IA**.

## Opciones
| Opción | Ventaja | Problema |
|---|---|---|
| Seguir sin relación entre valor y estado | Nada que construir | Errores de registro invisibles; no responde al pedido del docente |
| **Clasificación determinista con la norma, confirmada por el profesional** | Trazable, auditable, se puede probar con los casos de la norma | Hay que transcribir y verificar los umbrales |
| Que la IA estime la anemia (por ejemplo, a partir de fotos o síntomas) | Llamativo | Sin validación clínica; contradice ADR-004 y ADR-006 |

## Decisión
1. **Servicio de dominio puro** `HbClassifier`. Recibe el valor observado, la altura del sector y la edad en meses. Devuelve la **hemoglobina ajustada**, la **clasificación sugerida** y la **regla aplicada** (tabla y fila de la norma).
2. **Ajuste por altura** con la Tabla 1 de la RM 429-2024. La cantidad indicada se **resta** del valor observado:

   | Altura (m s. n. m.) | Restar (g/dL) |
   |---|---|
   | 1 – 499 | 0 |
   | 500 – 999 | 0.4 |
   | 1000 – 1499 | 0.8 |
   | 1500 – 1999 | 1.1 |
   | **2000 – 2499** | **1.4** ← Abancay (~2,377 m) |
   | 2500 – 2999 | 1.8 |
   | 3000 – 3499 | 2.1 |
   | 3500 – 3999 | 2.5 |
   | 4000 – 4499 | 2.9 |
   | 4500 – 4999 | 3.3 |
   | 5000 – 5500 | 4.0 |

   La norma también da una fórmula, `((0.0056384 × alt) + (0.0000003 × alt²)) / 10`, que para 2,377 m da 1.51. **Usamos la tabla por rangos**, que es la que la norma fija para aplicar.
3. **Umbrales** con la Tabla 13 de la RM 429-2024 (hasta 500 m s. n. m.), comparando la **hemoglobina ya ajustada**. Solo las filas que corresponden a Kallpa:

   | Edad | Severa | Moderada | Leve | Sin anemia |
   |---|---|---|---|---|
   | Menor de 2 meses (a término) | — | — | < 13.5 *(anemia, sin nivel)* | 13.5 – 18.5 |
   | 2 a 5 meses | — | — | < 9.5 *(anemia, sin nivel)* | 9.5 – 13.5 |
   | **6 a 23 meses** | < 7.0 | 7.0 – 9.4 | 9.5 – 10.4 | ≥ 10.5 |
   | **24 a 59 meses** | < 7.0 | 7.0 – 9.9 | 10.0 – 10.9 | ≥ 11.0 |

   - En menores de 6 meses la norma no da niveles: el sistema sugiere "con anemia" y **el profesional elige el nivel**.
   - **Prematuros:** la app no registra la prematuridad, así que el profesional los clasifica a mano.
4. Los valores van en un archivo versionado (`data/norma_hb.json`) que cita la RM, la tabla y la página. Las pruebas cubren **los bordes de cada rango** (por ejemplo, 9.4 y 9.5 a los 6–23 meses) y de cada tramo de altura.
5. La pantalla dice **"Clasificación sugerida según la NTS 213"**, nunca "diagnóstico". El profesional **confirma o corrige** la sugerencia, indicando un motivo si la cambia. Se guardan el valor observado, el ajustado, la sugerencia, la decisión final, quién registró y la fecha.
6. **La IA no participa** en este flujo. Tampoco cambia la regla de "no dosificar".

## Consecuencias
- ➕ Responde al pedido del docente sin que el sistema reemplace al profesional.
- ➕ Detecta inconsistencias entre el valor y el estado, y la prioridad (ADR-005) se basa en un dato más confiable.
- ➖ Saber quién confirmó requiere cuentas (no entran antes del 7/12). **Mientras tanto** se registra el nombre del profesional en un campo de texto.
- ➖ Si la norma cambia, hay que actualizar el archivo y las pruebas. Se mitiga guardando la versión de la norma junto a cada clasificación.

## Implementación (2026-12-01)
- Dominio: `app/domain/services/hemoglobin.py` (`HbClassifier`). Valida el archivo de la norma al iniciar: tramos contiguos y umbrales ordenados.
- Casos de uso: `ClassifyHemoglobin` (vista previa, no guarda) y `RecordHemoglobin` (confirma o corrige). Tabla `hb_readings` con el valor observado, la altura, el ajuste, el valor ajustado, la sugerencia, la decisión, el profesional, el motivo, la regla y la versión de la norma.
- La edad se calcula a la **fecha del dosaje**, no a la de hoy. Un dosaje antiguo cargado tarde queda en el historial, pero no reemplaza el estado actual del niño.
- Si el profesional cambia la sugerencia, el motivo es obligatorio y se publica el evento `HbClassificationOverridden`.
- La altura por defecto es la del sector, y el profesional puede indicar otra si el niño vivió en otro lugar los últimos 4 meses.
- `PATCH /api/panel/ninos/{id}` todavía acepta `estado_hb` por compatibilidad, pero el panel ya no lo usa para la hemoglobina.

## Por qué sigue en propuesta (2026-12-01)
El código está terminado y probado (PR #25), pero una decisión clínica no se acepta solo porque el código funciona. Se pasa a **Aceptada** cuando se cumplan los dos puntos abiertos de abajo: la revisión de la transcripción por un profesional de salud o por el docente, y la confirmación del docente de que esto es lo que esperaba por "diagnóstico". Hasta entonces la app ya lo dice: la clasificación es **sugerida**.

## Pendiente antes de aceptarla
- ~~**Altura de cada sector**~~: hecho. Se tomó del modelo de elevación Copernicus GLO-90 para el punto aproximado de cada sector. **Villa Ampay (2,534 m) y Tamburco (2,612 m) pasan los 2,500 m, así que se les resta 1.8.** Bellavista (2,492 m) queda a 8 m del cambio de tramo. Hay que verificarlo con la Red de Salud Abancay.
- **Revisar la transcripción:** que un profesional de salud o el docente compare las tablas de arriba contra los PDF. El texto de la RM 429 es un escaneo y la tabla tuvo que reconstruirse.
- Confirmar con el docente que esto es lo que espera por "diagnóstico".
