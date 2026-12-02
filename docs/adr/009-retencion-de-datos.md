# ADR-009: Retención y eliminación de datos

- **Estado:** Propuesta (puntos 2, solo fotos, y 3 implementados el 2026-12-01) · **Fecha:** 2026-11-30 · **Relacionada con:** [ADR-003](003-sqlite-a-postgresql.md), [ADR-006](006-privacidad-y-no-diagnostico.md)

## Contexto
- Con PostgreSQL en Neon ([ADR-003](003-sqlite-a-postgresql.md)) los datos ya **persisten**. Pero no hay una política que diga **cuánto tiempo** se guardan ni **cuándo se borran**.
- El único borrado que existe es `python -m app.seed --reset`, que vacía toda la base.
- Son datos de salud de menores: datos sensibles según la Ley N.° 29733 de Protección de Datos Personales. Los titulares tienen derecho a acceder a sus datos y a pedir que se eliminen.
- Las fotos son lo más pesado y lo más sensible, y Neon gratuito tiene 1 GB.

## Decisión
1. **Plazos de conservación** en la configuración (`RETENTION_*`), no fijos en el código. Valores propuestos, **a confirmar por el equipo** (decisión D4 de [`vision.md`](../vision.md)):

   | Dato | Plazo propuesto | Después |
   |---|---|---|
   | Fotos de platos | 90 días | Se borra la foto; la comida queda con su análisis |
   | Comidas y suplemento | 24 meses desde el último registro de la familia | Se borran |
   | Niño y datos clínicos | 24 meses de inactividad | Se borran; solo quedan los agregados anónimos por sector |
   | Bitácora de auditoría (próximo paso, después de las cuentas) | Lo que indique la DIRESA | — |

2. **Caso de uso `PurgeExpiredData`**, con el reloj inyectado como el resto del dominio. Se ejecuta al iniciar la app y, en producción, con una tarea programada.
3. **"Eliminar mis datos"** en la app familiar: con el código familiar y una confirmación se borran el niño, sus comidas, el suplemento y las fotos, en una sola transacción. **Implementado (2026-12-01):** `DELETE /api/familias/{codigo}` con `{"confirmacion": "<código>"}`. También borra los dosajes de hemoglobina (ADR-008). El código de demostración (`DEMO_CODE`) está protegido para que el jurado no lo pierda. Los agregados anónimos antes de borrar quedan para después del 7/12.
4. **"Descargar mis datos"** en JSON (prioridad *debería*).

## Estado (2026-12-01)
| Punto | Estado |
|---|---|
| 1. Plazos de conservación | **Sin decidir:** depende de la decisión D4 de [`vision.md`](../vision.md) y, en un piloto, del convenio con la DIRESA |
| 2. `PurgeExpiredData` | **Implementado para las fotos** (`PurgeExpiredPhotos`, E5-1): `RETENTION_PHOTO_DAYS` (90 por defecto; 0 lo desactiva). Se ejecuta al iniciar la app; la comida y su análisis quedan. Comidas, suplemento y niños: pendientes del punto 1 |
| 3. Eliminar mis datos | **Implementado** (PR #26): `DELETE /api/familias/{codigo}`, una transacción, código de demo protegido |
| 4. Descargar mis datos | No implementado; queda para después del 7/12 |

Sigue en propuesta porque los plazos (punto 1) son una decisión del equipo y de la DIRESA, no técnica.

## Consecuencias
- ➕ Cumple la minimización de datos y da control a la familia.
- ➕ Mantiene la base dentro del 1 GB gratuito.
- ➖ Borrar a la familia también la quita de los indicadores históricos. Se mitiga guardando agregados anónimos antes de borrar.
- ➖ En un piloto real, los plazos los define el convenio con la DIRESA, no el equipo.
