# Hoja de ruta — Kallpa

- **Estado:** Borrador para revisión del equipo · **Fecha:** 2026-11-30
- Basado en [`vision.md`](vision.md). Cada ítem se convierte en un *issue* de GitHub con su etiqueta de fase.
- **Prioridad (MoSCoW):** **M** = debe · **S** = debería · **C** = podría · **W** = no en esta fase.

---

## Fase 0 — Replanteamiento (30/11 – 1/12)
| # | Tarea | Hecho cuando… |
|---|---|---|
| F0-1 | El equipo revisa `vision.md` y este documento | Comentarios resueltos en el PR |
| F0-2 | Cerrar las decisiones abiertas D1–D5 de `vision.md` §7 | Cada una tiene respuesta escrita |
| F0-3 | Consultar al docente qué espera por "diagnóstico" (D5) | Respuesta anotada en ADR-008 |
| F0-4 | Crear los issues en GitHub con las etiquetas `fase-1`, `fase-2` | El tablero refleja esta hoja de ruta |

## Fase 1 — Entrega del hackatón (hasta el domingo 6/12)
El objetivo es **entregar lo que ya existe**, bien presentado. No se agregan funciones nuevas.

| # | Pri. | Tarea | Hecho cuando… |
|---|---|---|---|
| F1-1 | M | Unir la rama `replanteamiento` a `main` (recupera la validación de edad, el fix del bisiesto y el indicador del chat) | PR aprobado por Carlos; CI en verde |
| F1-2 | M | Desplegar en Render con Neon | `/api/health` responde `"base_de_datos": "postgresql"` |
| F1-3 | M | Configurar una API key (Claude o Gemini) en Render | El asistente y la foto responden con un proveedor externo, no `local` |
| F1-4 | M | Probar 10 o más fotos reales de platos de Abancay | Resultados anotados; prompt o catálogo ajustados si hace falta |
| F1-5 | M | Grabar el video (2 a 4 min, subtítulos en inglés) según `guion-video.md` | Publicado en YouTube como "No listado" |
| F1-6 | M | Capturas finales con una foto real y el mapa real | `docs/capturas/` actualizado |
| F1-7 | M | Completar Devpost: URL de Render, GitHub, YouTube y token del panel | Sin marcadores `<URL …>` en `devpost.md` |
| F1-8 | M | Elegibilidad: registro de los 3 integrantes y premio de principiantes | Casillas de `entrega.md` §1 marcadas |
| F1-9 | S | Mostrar la app a personal de un establecimiento de Abancay | Una opinión citada en el video o en Devpost |
| F1-10 | S | Mantener la demo despierta del 7 al 14/12 | Monitor de disponibilidad activo |

## Fase 2 — Replanteamiento para el curso (desde el 8/12)

### E1 · Apoyo al diagnóstico — [ADR-008](adr/008-apoyo-al-diagnostico.md)
| # | Pri. | Historia | Criterio de aceptación |
|---|---|---|---|
| E1-1 | M | Como enfermera, al registrar la hemoglobina quiero ver la **clasificación sugerida según la norma** | Servicio de dominio puro con ajuste por altura; umbrales en un archivo versionado que cita la norma |
| E1-2 | M | Como enfermera, quiero **confirmar o corregir** la sugerencia, con un motivo | Se guarda el valor, la sugerencia, la decisión final, el autor y la fecha |
| E1-3 | M | Como equipo, queremos pruebas con los casos de la norma | 100 % de los casos de la tabla oficial pasan |
| E1-4 | S | Como enfermera, quiero ver la evolución de la hemoglobina del niño | Gráfico en la ficha del niño (E3) |

### E2 · Cuentas y roles del panel
| # | Pri. | Historia | Criterio de aceptación |
|---|---|---|---|
| E2-1 | M | Como personal de salud, quiero **mi propia cuenta** | Login individual; el token compartido deja de existir en producción |
| E2-2 | M | Como sistema, cada rol ve y hace solo lo suyo | Matriz rol × permiso documentada y probada |
| E2-3 | S | Como jefe, quiero saber quién cambió cada dato clínico | Bitácora de auditoría |
| E2-4 | C | Inicio de sesión con un proveedor externo (OIDC) | — |

### E3 · Ficha del niño
| # | Pri. | Historia | Criterio de aceptación |
|---|---|---|---|
| E3-1 | M | Como enfermera, quiero una ficha con hemoglobina, suplemento y comidas | Una pantalla por niño, accesible desde la lista |
| E3-2 | S | Como nutricionista, quiero corregir los alimentos que detectó la IA | La corrección recalcula el hierro y queda registrada |

### E4 · Asistente útil
| # | Pri. | Historia | Criterio de aceptación |
|---|---|---|---|
| E4-1 | M | Como familia, quiero una **respuesta a mi pregunta**, no un párrafo pegado | El respaldo local arma una respuesta corta con las frases relevantes |
| E4-2 | M | Ampliar y validar la base de conocimiento | Al menos 80 pasajes revisados por un profesional de salud |
| E4-3 | S | Como familia, quiero que recuerde lo que pregunté antes | Historial de la conversación por sesión |
| E4-4 | S | Como nutricionista, quiero ver las preguntas que no supo responder | Lista anónima en el panel (sin código familiar) |
| E4-5 | S | Evaluar la calidad de las respuestas | Conjunto de 30 preguntas con su respuesta esperada; se mide el % correcto |

### E5 · Retención y derechos sobre los datos — [ADR-009](adr/009-retencion-de-datos.md)
| # | Pri. | Historia | Criterio de aceptación |
|---|---|---|---|
| E5-1 | M | Como sistema, borro lo vencido según la política | Caso de uso de purga con pruebas y reloj inyectable |
| E5-2 | M | Como familia, quiero eliminar mis datos con mi código | Se borran el niño, las comidas, el suplemento y las fotos |
| E5-3 | S | Como familia, quiero descargar mis datos | Exportación JSON |

### E6 · Documentación viva
| # | Pri. | Tarea | Hecho cuando… |
|---|---|---|---|
| E6-1 | M | Actualizar `arquitectura.md` (RF, QA, C4) con E1–E5 | Diagramas regenerados |
| E6-2 | M | Pasar ADR-008 y ADR-009 de *Propuesta* a *Aceptada* | Decisiones D1–D5 cerradas |

### Fuera de esta fase (W)
WhatsApp y SMS, integración con HIS-MINSA y el padrón nominal, modelo de visión propio, app nativa.

---

## Cómo trabajamos
- **Ramas:** una rama por issue (`e1-clasificacion-hb`); nada directo a `main`.
- **No más `push --force` a `main`.** Para cambios grandes, PR y revisión de al menos un compañero.
- **Terminado** significa: pruebas nuevas en verde en CI (SQLite y PostgreSQL), documentación actualizada y PR aprobado.
- **Cada viernes:** revisar el tablero y actualizar el estado de este documento.
