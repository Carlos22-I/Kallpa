# Hoja de ruta — Kallpa

- **Estado:** Borrador para revisión del equipo · **Fecha:** 2026-11-30
- **Horizonte único: lunes 7 de diciembre de 2026, 17:00 (GMT-5).** El hackatón y el curso se califican hasta esa fecha, así que no se planifica nada después.
- Basado en [`vision.md`](vision.md). Cada ítem se convierte en un *issue* de GitHub.
- **Prioridad (MoSCoW):** **M** = debe · **S** = debería · **C** = podría si sobra tiempo · **W** = no se hace antes del 7/12.

---

## Calendario

| Día | Qué se cierra ese día |
|---|---|
| **Lun 30/11** | Replanteamiento: visión, hoja de ruta, ADR-008 y ADR-009. PR abierto para revisión |
| **Mar 1/12** | PR unido a `main`. **Demo desplegada** en Render + Neon con API key |
| **Mié 2/12** | **Apoyo al diagnóstico** (E1) terminado y probado. Fotos reales de platos probadas |
| **Jue 3/12** | Asistente mejorado (E4-1) y "eliminar mis datos" (E5-2). `arquitectura.md` actualizado |
| **Vie 4/12** | **Congelamiento de funciones a las 18:00.** Capturas finales y grabación del video |
| **Sáb 5/12** | Edición del video con subtítulos en inglés. Devpost completo. Elegibilidad revisada |
| **Dom 6/12** | **Enviar** |
| Lun 7/12 | Colchón hasta las 17:00: solo correcciones de texto, nada de código nuevo |

> Desde el viernes 4/12 a las 18:00 no entra código nuevo. Lo que no esté listo pasa a **W** y se menciona en Devpost como "próximos pasos".

---

## Entrega (hackatón y curso)
| # | Pri. | Tarea | Responsable | Hecho cuando… | Fecha |
|---|---|---|---|---|---|
| F1-1 | M | Unir la rama `replanteamiento` a `main` (validación de edad, fix del bisiesto, indicador del chat, edad en formato familiar, documentos) | | PR aprobado por Carlos; CI en verde | 1/12 |
| F1-2 | M | Desplegar en Render con Neon | | `/api/health` responde `"base_de_datos": "postgresql"` | 1/12 |
| F1-3 | M | Configurar una API key (Claude o Gemini) en Render | | La foto y el asistente responden con un proveedor externo, no `local` | 1/12 |
| F1-4 | M | Probar 10 o más fotos reales de platos de Abancay | | Resultados anotados; prompt o catálogo ajustados si hace falta | 2/12 |
| F1-5 | M | Capturas finales con una foto real, el mapa real y la clasificación de hemoglobina | | `docs/capturas/` actualizado | 4/12 |
| F1-6 | M | Grabar el video (2 a 4 min) según `guion-video.md`, **incluyendo el apoyo al diagnóstico** | | Grabado | 4/12 |
| F1-7 | M | Editar el video con subtítulos en inglés y subirlo como "No listado" | | URL de YouTube | 5/12 |
| F1-8 | M | Completar Devpost: URL de Render, GitHub y YouTube, y token del panel | | Sin marcadores `<URL …>` en `devpost.md` | 5/12 |
| F1-9 | M | Elegibilidad: registro de los 3 integrantes y premio de principiantes | | Casillas de `entrega.md` §1 marcadas | 5/12 |
| F1-10 | S | Mostrar la app a personal de un establecimiento de Abancay | | Una opinión citada en el video o en Devpost | 3/12 |

## Funcionalidades nuevas (solo lo que entra antes del congelamiento)

### E1 · Apoyo al diagnóstico — [ADR-008](adr/008-apoyo-al-diagnostico.md) · **M**
Es lo que pidió el docente y lo más visible para la calificación.

| # | Pri. | Historia | Criterio de aceptación | Fecha |
|---|---|---|---|---|
| E1-0 | M | Agregar la altura de cada sector a `data/abancay.json` | Valores con su fuente; aplica el tramo correcto de la Tabla 1 | 1/12 |
| E1-1 | M | Como enfermera, al registrar la hemoglobina veo la **hemoglobina ajustada** y la **clasificación sugerida según la NTS 213** | Servicio de dominio puro; umbrales en `data/norma_hb.json` con cita de la RM 429-2024 | 2/12 |
| E1-2 | M | Como enfermera, **confirmo o corrijo** la sugerencia, con un motivo si la cambio | Se guardan el valor observado, el ajustado, la sugerencia, la decisión, el nombre del profesional y la fecha | 2/12 |
| E1-3 | M | Pruebas con los bordes de cada rango y de cada tramo de altura | Todas en verde en CI, con SQLite y con PostgreSQL | 2/12 |
| E1-4 | C | Ver la evolución de la hemoglobina del niño | Mini gráfico en el panel | 3/12 |

### E4 · Asistente útil · **S**
| # | Pri. | Historia | Criterio de aceptación | Fecha |
|---|---|---|---|---|
| E4-1 | S | Como familia, recibo una **respuesta a mi pregunta**, no un párrafo pegado | El respaldo local devuelve solo las 1 a 3 frases relevantes | 3/12 |
| E4-2 | S | Ampliar la base de conocimiento con la NTS 213 (signos de alarma, alimentación, suplemento sin dosis) | Al menos 15 pasajes nuevos, cada uno con su fuente | 3/12 |
| E4-3 | C | Conjunto de 15 preguntas con su respuesta esperada para medir la calidad | Porcentaje de respuestas correctas anotado | 3/12 |

### E5 · Retención de datos — [ADR-009](adr/009-retencion-de-datos.md) · **S**
| # | Pri. | Historia | Criterio de aceptación | Fecha |
|---|---|---|---|---|
| E5-2 | S | Como familia, elimino mis datos con mi código | Se borran el niño, las comidas, el suplemento y las fotos, en una transacción | 3/12 |
| E5-1 | C | Borrado automático de fotos vencidas | Caso de uso de purga con reloj inyectado y pruebas | 3/12 |

### E6 · Documentación · **M**
| # | Pri. | Tarea | Hecho cuando… | Fecha |
|---|---|---|---|---|
| E6-1 | M | Actualizar `arquitectura.md` (RF, QA, C4) con E1, E4 y E5 | Diagramas regenerados | 3/12 |
| E6-2 | M | Pasar ADR-008 y ADR-009 a *Aceptada*, o dejar escrito por qué siguen en propuesta | Estado actualizado | 4/12 |
| E6-3 | M | Guion de defensa para el curso: por qué la IA no diagnostica y el sistema sí clasifica | Sección en `entrega.md` §4 | 5/12 |

### No se hace antes del 7/12 (W)
Se mencionan en Devpost y en la defensa como **próximos pasos**:
- Cuentas individuales y roles (OIDC). Mientras tanto se usa el token del panel y el nombre del profesional en E1-2.
- Ficha completa del niño y vistas separadas por rol.
- Historial de la conversación con el asistente y revisión de preguntas por la nutricionista.
- "Descargar mis datos"; plazos de retención completos.
- WhatsApp y SMS, integración con HIS-MINSA, modelo de visión propio.

---

## Cómo trabajamos hasta el 7/12
- **Ramas:** una rama por issue (`e1-clasificacion-hb`); nada directo a `main`.
- **No más `push --force` a `main`.** Todo entra por PR, revisado por al menos un compañero.
- **Terminado** significa: pruebas en verde en CI (SQLite y PostgreSQL), documentación actualizada y PR aprobado.
- **Cada noche:** cada uno actualiza su issue (hecho, bloqueado o en curso) para que el resto sepa qué falta.
