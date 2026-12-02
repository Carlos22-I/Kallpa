# ADR-010: Consolidado de la versión 1.1 — replanteamiento, apoyo al diagnóstico y seguridad del panel

- **Estado:** Aceptada · **Fecha:** 2026-12-02 · **Periodo que cubre:** 30/11/2026 al 02/12/2026 (PR #1 y #25 a #36)
- **Consolida:** [ADR-008](008-apoyo-al-diagnostico.md) y [ADR-009](009-retencion-de-datos.md). **Modifica:** [ADR-006](006-privacidad-y-no-diagnostico.md) (para la IA) y [ADR-007](007-frontend-sin-build.md) (mapa).
- **Decide además:** la sesión del panel con vencimiento (§4) y la política de *referer* del mapa (§5).

Este ADR reúne en un solo lugar **qué cambió en la versión 1.1, por qué y con qué evidencia**. Los ADR 008 y 009 siguen vigentes y tienen el detalle; aquí está la vista de conjunto para la revisión del curso.

---

## 1. Contexto
Al 30/11 el prototipo (v1.0) funcionaba, pero:

1. **El código había superado la definición del producto.** El panel de salud existía, pero no estaban definidos sus usuarios ni qué decisiones apoyaba.
2. **El docente pidió que el sistema se relacione con el diagnóstico.** [ADR-006](006-privacidad-y-no-diagnostico.md) prohibía que la app diagnosticara, y el panel guardaba el valor de la hemoglobina y el estado por separado, sin relación entre ambos. Se podía registrar 12.0 g/dL como "anemia severa" sin que nadie lo notara.
3. **La norma no se aplicaba.** La NTS 213-MINSA obliga a ajustar la hemoglobina por la altura; Abancay está a unos 2,400 m.
4. **No había política de datos.** Con PostgreSQL (Neon) los datos ya persistían, pero no había un plazo de conservación ni una forma de borrar a una familia.
5. **El panel se protegía con un token fijo que no vencía.** La sesión duraba mientras la pestaña estuviera abierta, el token quedaba guardado en el navegador y, sin token, la página mostraba toda su estructura vacía.
6. **El mapa mostraba "403 Access blocked".** OpenStreetMap rechazaba los mosaicos.
7. **Plazo único:** todo se califica hasta el **7/12 a las 17:00**, así que el plan tenía que ser corto y verificable.

## 2. Decisiones de la versión 1.1 (vista de conjunto)

| # | Decisión | Dónde está el detalle | Estado | Evidencia |
|---|---|---|---|---|
| 1 | **Replanteamiento:** visión, usuarios y alcance escritos; plan con prioridad MoSCoW hasta el 7/12, una rama por *issue* y todo por PR revisado | [`vision.md`](../vision.md), [`roadmap.md`](../roadmap.md) | Aceptada | PR #1; *issues* #2 a #24 |
| 2 | **Apoyo al diagnóstico:** el sistema **sugiere** la clasificación de la hemoglobina con reglas deterministas de la NTS 213 (ajuste por altura de la Tabla 1 y umbrales de la Tabla 13, RM 429-2024). **El profesional confirma o corrige.** La IA no interviene | [ADR-008](008-apoyo-al-diagnostico.md) | Propuesta, **implementada** (§7) | PR #25 y #31 |
| 3 | **La IA sigue sin diagnosticar ni dosificar.** ADR-006 se mantiene para la IA; la clasificación la hace un servicio de dominio con tablas de la norma | [ADR-006](006-privacidad-y-no-diagnostico.md), [ADR-008](008-apoyo-al-diagnostico.md) | Aceptada | `HbClassifier` sin dependencias de IA |
| 4 | **Asistente que responde la pregunta** con 1 a 3 frases y cita la NTS 213; regla fija para las preguntas de dosis | `docs/arquitectura.md` §7.5 | Aceptada | PR #27, #28 y #33 |
| 5 | **Retención y supresión de datos:** "eliminar mis datos" en una transacción y borrado automático de fotos vencidas | [ADR-009](009-retencion-de-datos.md) | Propuesta, implementada en parte (§7) | PR #26 y #32 |
| 6 | **Sesión del panel** con pantalla de ingreso, sesión firmada de 8 h y cierre a los 30 min sin actividad | §4 de este ADR | **Aceptada** | PR #36 |
| 7 | **Mapa:** solo los mosaicos envían el origen (*referer*); el resto del sitio, no | §5 de este ADR | **Aceptada** | PR #35 y #36 |
| 8 | **Fuera de plazo (W):** cuentas y roles (OIDC), descargar mis datos, plazos completos de retención, WhatsApp/SMS, HIS-MINSA | [`roadmap.md`](../roadmap.md) | Aceptada | *Issue* #24 |

---

## 3. Qué cambió, por capa
La arquitectura (monolito modular hexagonal, [ADR-001](001-monolito-modular-hexagonal.md)) **no cambió**: todo lo nuevo entró como servicios de dominio, casos de uso, puertos y adaptadores.

| Capa | Cambios de la v1.1 |
|---|---|
| **Dominio** | `HbClassifier`: Hb ajustada = observada − ajuste por altura; clasificación por grupo de edad, con la regla aplicada. Valida el archivo de la norma al iniciar (tramos contiguos, umbrales ordenados). Edad calculada a la **fecha del dosaje**. Validación de edad menor de 5 años con el caso del 29 de febrero |
| **Aplicación** | Casos de uso `ClassifyHemoglobin` (vista previa), `RecordHemoglobin` (confirma o corrige, con motivo obligatorio si cambia), `EraseFamilyData` (una transacción) y `PurgeExpiredPhotos` (reloj inyectado). Eventos `HbClassificationOverridden` y `ExpiredPhotosPurged` |
| **Datos** | Tabla `hb_readings`, de **solo inserción**: observada, altura, ajuste, ajustada, sugerencia, decisión, profesional, motivo, regla y versión de la norma. `data/norma_hb.json` con la cita de la RM, la tabla y la página. Altura de cada sector en `data/abancay.json` (Copernicus GLO-90). Base de conocimiento con 19 pasajes nuevos de la NTS 213, cada uno con su fuente |
| **API** | `POST/GET /api/panel/ninos/{id}/hemoglobina[/sugerencia]`, `DELETE /api/familias/{codigo}` y `POST /api/panel/sesion` (§4) |
| **Frontend** | Dosaje con la sugerencia y la regla visibles; gráfico de evolución de la Hb ajustada con el umbral como escalón; diálogo que no deja perder el código familiar; "eliminar mis datos"; **pantalla de ingreso al panel** y cierre por inactividad |
| **Infraestructura** | Despliegue real en Render + Neon (PostgreSQL). CI con la suite completa **dos veces**, con SQLite y con PostgreSQL |
| **Documentación** | `arquitectura.md` v1.1 (RF9, RF10, QA9 a QA13 y C4 actualizado), diagramas regenerados, guion de defensa, Devpost y guion del video |

### Ejemplo de punta a punta (el que se muestra en el video)
Niño de 10 meses en **Tamburco (2,612 m)**, Hb observada **11.9 g/dL**:
1. Tabla 1: el tramo 2,500 a 2,999 m resta **1.8** (no 1.4, que es el de Abancay centro) → **Hb ajustada 10.1**.
2. Tabla 13, grupo de 6 a 23 meses: 9.5 a 10.4 → **sugerencia: anemia leve**, con la regla aplicada a la vista.
3. La enfermera **confirma** o **corrige** con un motivo. Queda guardado quién, qué sugirió la norma y por qué se cambió.
4. La prioridad de visita (ADR-005) usa la **decisión del profesional**, no la sugerencia.

---

## 4. Decisión nueva: sesión del panel con vencimiento

### Problema
- El token se pedía con `prompt()` y se guardaba **en el navegador** (`sessionStorage`). No vencía: la sesión duraba mientras la pestaña siguiera abierta, aunque fueran días.
- `/panel` entregaba el HTML a cualquiera. Sin token **no se veían datos**, porque la API ya estaba protegida, pero sí toda la estructura vacía con un aviso de "No autorizado". Parecía una falla o una puerta abierta.
- El panel muestra **datos de salud de menores** (Ley N.° 29733) y en un establecimiento la computadora suele ser compartida.

### Opciones
| Opción | Ventaja | Problema |
|---|---|---|
| Dejarlo como estaba | Nada que construir | Sesión eterna; el token queda en el navegador |
| Vencimiento solo en el navegador | Simple | Basta con editar `sessionStorage` para saltárselo |
| Sesión en memoria del servidor | Control total, cierre inmediato | Se pierde con cada reinicio del plan gratuito de Render y no funciona con varios procesos |
| **Sesión firmada (HMAC) con vencimiento verificado en el servidor + inactividad en el navegador** | Sin estado en el servidor; el vencimiento no se puede falsificar; el token no se guarda | No se puede revocar una sesión suelta antes de que venza (se mitiga cambiando el token) |
| Cuentas con OIDC y roles | Lo correcto para un piloto | No entra antes del 7/12 (decisión D3 de `vision.md`) |

### Decisión
1. **Pantalla de ingreso.** El panel queda **oculto** hasta que el servidor acepta el token. Si es incorrecto, se dice "Token incorrecto" y no se muestra nada más.
2. `POST /api/panel/sesion` con `X-Panel-Token` devuelve una **sesión firmada** `<vence>.<HMAC-SHA256>`. La clave de firma se deriva del `PANEL_TOKEN`, así que **cambiar el token invalida todas las sesiones abiertas**.
3. **Duración máxima de 8 horas** (un turno, `PANEL_SESION_HORAS`), **verificada por el servidor** en cada petición. Al vencer responde 401 `sesion_vencida` y el panel vuelve a pedir el token.
4. **Cierre tras 30 minutos sin actividad** (`PANEL_INACTIVIDAD_MIN`), controlado por el navegador. Cuentan clics, teclas, rueda y toques, y se revisa también al volver a la pestaña o al despertar la computadora.
5. **Una sesión no puede renovarse a sí misma:** para otra sesión hay que volver a escribir el token, así que las 8 horas son un límite real.
6. **El token ya no se guarda en el navegador**, solo la sesión firmada. Al cerrar la sesión se recarga la página, para que no quede ningún dato de los niños en pantalla ni en memoria.
7. **Bloqueo por IP:** las sesiones **falsificadas** cuentan para el bloqueo de 20 intentos por hora; las **vencidas** no, porque son legítimas.
8. Los scripts y las pruebas pueden seguir usando `X-Panel-Token` directamente.

### Consecuencias
- ➕ Una computadora olvidada en el establecimiento deja de mostrar datos a los 30 minutos y, en cualquier caso, a las 8 horas.
- ➕ Sin estado en el servidor: funciona con los reinicios de Render y con varios procesos.
- ➕ El token no queda en el navegador.
- ➖ La inactividad se controla en el navegador. Quien manipule el navegador puede evitar el cierre por inactividad, **pero no el límite de 8 horas**.
- ➖ No se puede cerrar la sesión de una persona concreta desde el servidor. Lo que hay es cambiar `PANEL_TOKEN`, que cierra todas.
- ➖ Sigue siendo **un token compartido**: no sabemos quién entró. Por eso el dosaje pide el nombre del profesional. La solución de fondo son las cuentas con OIDC y roles, después del 7/12.

## 5. Decisión nueva: *referer* solo para los mosaicos del mapa
- **Problema:** el sitio envía `Referrer-Policy: no-referrer` para no filtrar rutas a terceros. La política de uso de los mosaicos de OpenStreetMap **exige** el *referer*, así que el mapa se llenaba de mosaicos "403 Access blocked".
- **Decisión:** solo la capa de mosaicos usa `referrerPolicy: "strict-origin-when-cross-origin"` (opción de Leaflet 1.9). OpenStreetMap recibe **solo el origen** (`https://kallpa-i5fn.onrender.com`), nunca la ruta. El resto del sitio sigue con `no-referrer`. Se quita el subdominio `{s}`, que OpenStreetMap ya no recomienda.
- **Consecuencia:** se cumple la política de uso de OpenStreetMap sin perder privacidad. Si se pasa a producción con mucho tráfico, habrá que usar un proveedor de mosaicos con contrato o mosaicos propios; el respaldo SVG sin conexión de [ADR-007](007-frontend-sin-build.md) se mantiene.

---

## 6. Atributos de calidad que cambiaron
Detalle y medidas en [`arquitectura.md`](../arquitectura.md) §3.2.

| ID | Atributo | Qué se garantiza ahora |
|---|---|---|
| QA9 | Corrección clínica | Se prueban los bordes de cada rango de la Tabla 13 y de cada tramo de la Tabla 1 (por ejemplo, 9.4 y 9.5 a los 6 a 23 meses) |
| QA10 | Trazabilidad | Toda corrección guarda el motivo, el profesional, la regla y la versión de la norma |
| QA11 | Privacidad: supresión | Borrado de la familia en una transacción: todo o nada |
| QA12 | Seguridad del paciente: asistente | Ninguna respuesta da dosis. Evaluación con 15 preguntas: Gemini 15/15, respaldo local 13/15 |
| QA13 | Seguridad: sesión del panel | Sin sesión no se ve ningún dato; cierre a los 30 min sin actividad; nunca más de 8 h |

**Pruebas:** **201 pruebas automáticas** (9 nuevas para la sesión del panel) (`pytest -q`, unos 4 s, sin red). El CI las corre con SQLite y con PostgreSQL en cada PR.

## 7. Qué sigue abierto
| Tema | Por qué sigue abierto | Quién lo cierra |
|---|---|---|
| ADR-008 pasa a *Aceptada* | Una decisión clínica no se acepta solo porque el código funciona: falta que un profesional de salud o el docente revise la transcripción de las Tablas 1 y 13 (la RM 429 es un escaneo) y confirme que esto es lo que esperaba por "diagnóstico" (decisión D5) | Docente o profesional de salud |
| Altura por sector | Bellavista (2,492 m) está a 8 m del cambio de tramo. Hay que verificarla con la Red de Salud Abancay | Equipo, con la Red de Salud |
| ADR-009, plazos de conservación | Dependen de la decisión D4 del equipo y, en un piloto, del convenio con la DIRESA | Equipo y DIRESA |
| Cuentas y roles (OIDC) | Fuera de plazo (D3). Reemplazarían el token compartido de §4 | Después del 7/12 |

## 8. Cómo verificarlo
1. **Panel sin sesión:** abrir `/panel` → solo aparece la pantalla de ingreso; con un token incorrecto no se muestra nada.
2. **Sesión:** ingresar → arriba se lee "Sesión hasta las HH:MM". Para la demostración, `PANEL_INACTIVIDAD_MIN=1` cierra la sesión al minuto sin actividad y muestra el motivo.
3. **Apoyo al diagnóstico:** en un niño de Tamburco, registrar 11.9 g/dL → ajustada 10.1 → sugerencia "anemia leve" → confirmar o corregir con un motivo.
4. **Mapa:** los mosaicos cargan y no aparece "403 Access blocked".
5. **Pruebas:** `pytest -q` → 201 en verde. Las de la sesión están en `tests/test_sesion_panel.py`.
