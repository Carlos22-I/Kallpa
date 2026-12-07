# Guion del video (≈ 3:25 min, máximo 4:00)

Formato: grabación de pantalla, voz en español y **subtítulos en inglés**. Se sube a YouTube como **"No listado"**.

Material listo en [`video/`](video/):
- `tarjeta-apertura.png` (55.8 %) y `tarjeta-cierre.png` (logo, lema, equipo, enlaces), en 1920×1080. Se generan con `tools/video/tarjetas.html`.
- `transcripcion-en.txt`: la narración traducida al inglés. Es lo que se usa en YouTube para los subtítulos.
- `subtitulos-en.srt`: los mismos subtítulos con los tiempos de esta tabla. Sirven solo si la narración dura casi lo mismo.

## Plan para hoy (lunes 7/12, entrega a las 17:00)

| Hora | Qué | Quién |
|---|---|---|
| 11:00–11:30 | Leer el guion en voz alta con cronómetro, despertar el sitio y preparar la foto del plato | Los 3 |
| 11:30–12:30 | Grabar los clips de pantalla, uno por fila de la tabla, **sin voz** | Uno graba y otro dicta los pasos |
| 12:30–13:15 | Grabar la narración completa en un lugar silencioso | Quien tenga mejor voz y dicción |
| 13:15–14:30 | Edición: tarjetas + clips + voz, exportar en 1080p | Editor |
| 14:30–15:00 | Subir a YouTube como No listado y agregar los subtítulos | Editor |
| 15:00–15:30 | Pegar la URL en Devpost, revisar la vista previa y **enviar** | Carlos (issue #54) |
| 15:30–17:00 | Margen para imprevistos | — |

## Herramientas (vienen con Windows 11, son gratis)
- **Grabar pantalla:** *Recortes* (`Win + Shift + R`) o *Xbox Game Bar* (`Win + Alt + R`). En el celular, la grabación de pantalla del propio teléfono.
- **App familiar con tamaño de celular en la PC:** en Edge, `F12` → `Ctrl + Shift + M` → elegir un teléfono (por ejemplo, Pixel 7). Otra opción es grabar en un celular real, que se ve más auténtico.
- **Editar y grabar la voz:** *Clipchamp*. Se importan las tarjetas y los clips, y la voz se graba ahí mismo (*Grabar y crear* → *Audio*) o con *Grabadora de sonido*. Exportar en **1080p**.
- **Subtítulos:** YouTube Studio → *Subtítulos* → *Agregar idioma*: inglés → *Sincronización automática* → pegar `transcripcion-en.txt`. YouTube ajusta los tiempos a la voz real.

## Antes de grabar
- **Despertar el sitio:** abrir https://kallpa-ieq6.onrender.com y esperar a que cargue (la primera vez tarda 30–60 s).
- **No reiniciar la base de demo** (`app.seed --reset` es solo para local). Usar el código **K-DEMO1** y los niños que ya están.
- **El token del panel nunca debe salir en el video.** Iniciar sesión en el panel *antes* de empezar a grabar.
- **Foto real de un plato** (por ejemplo, arroz con sangrecita y ensalada) **sin personas ni manos**: Kallpa no guarda fotos en las que aparece una persona. Pasarla a la PC para elegirla desde *Elegir de la galería*.
- **Cerrar pestañas y notificaciones**, y poner el zoom del navegador en 100 %.
- **Practicar el dosaje en el panel una vez:** elegir un niño de **Tamburco** de 6 a 23 meses y escribir Hb **11.9**. Cada registro queda guardado; para la toma final, elegir otro niño de Tamburco.

## Guion

| Tiempo | En pantalla | Narración |
|---|---|---|
| 0:00–0:15 | `tarjeta-apertura.png` | "En Apurímac, más de la mitad de las niñas y niños de 6 a 35 meses tiene anemia. Afecta su cerebro, su aprendizaje y sus defensas, y casi siempre empieza en el plato." |
| 0:15–0:25 | Portada del sitio (`/`) | "Les presentamos Kallpa, que en quechua significa *fuerza*: inteligencia artificial para que la familia y el establecimiento de salud venzan juntos a la anemia." |
| 0:25–1:00 | App familiar → *Foto del plato* → *Elegir de la galería* → resultado: puntaje, alimentos, hierro y *Para mejorar* | "Una mamá toma la foto del almuerzo de su hija. La IA reconoce los alimentos y las porciones, y Kallpa calcula el hierro con una tabla de alimentos. Le da un puntaje y le dice cómo mejorar el plato: por ejemplo, sumar dos cucharadas de sangrecita o de bazo." |
| 1:00–1:20 | *Escribir la comida*: "huk tortilla runtu yawarwan" → resultado. Luego tocar **Runasimi** arriba y mostrar la app en quechua | "También entiende el quechua, y con un toque toda la app se lee en runasimi. Si el servicio de IA no responde, Kallpa sigue funcionando con su propio extractor de alimentos." |
| 1:20–1:40 | Volver a español (botón *Castellano*) → *Suplemento* → nota "vomitó un poco" + "Sí, le di" → *Recetas* | "Cada día marca si le dio el suplemento de hierro y avisa si hubo molestias. Kallpa le sugiere recetas de la zona según la edad de su niña y el hierro que todavía le falta hoy." |
| 1:40–2:15 | Panel → ficha de un niño de **Tamburco** → *Evolución* → *Registrar dosaje* → Hb 11.9 → *Ver clasificación sugerida* → abrir *Regla aplicada* → confirmar | "En el establecimiento, la enfermera registra la hemoglobina. Este niño vive en Tamburco, a más de 2,600 metros, y la norma del MINSA obliga a ajustar el valor por la altura: se restan 1.8. Un 11.9 que parecía normal es anemia leve. Kallpa **sugiere** la clasificación con las tablas de la norma y muestra la regla; la decisión es de la enfermera, que confirma o corrige con un motivo." |
| 2:15–2:40 | *Niños priorizados* → abrir las razones del #1 → *Sectores y alertas* → *Ruta de visitas* → *Planificar ruta* | "Luego ve a los niños priorizados de 0 a 100 y **por qué**: la anemia, los días sin suplemento, un control vencido. Recibe alertas y, con un clic, arma la ruta de visitas del día con cerca de un cuarto menos de recorrido." |
| 2:40–3:05 | Diagrama C4 (`docs/capturas/03-arquitectura-c4.png`) + `pytest` en verde (266 pruebas) | "Por dentro, una regla clave: **la IA percibe, el sistema calcula**. El modelo solo elige alimentos de un catálogo cerrado y el hierro sale de una tabla auditable, así nunca inventa cifras. La hemoglobina tampoco la clasifica una IA, sino las tablas de la norma, probadas en cada límite. Arquitectura hexagonal, circuit breaker y 266 pruebas automatizadas." |
| 3:05–3:25 | *Preguntar* (una pregunta de dosis → deriva al establecimiento) → *Mi niño/a* → *Eliminar mis datos* (sin confirmar) → `tarjeta-cierre.png` | "La IA no diagnostica ni da dosis: el sistema sugiere con la norma y decide el personal de salud. Sin DNI, sin guardar fotos con personas, y la familia puede borrar sus datos cuando quiera. Wawanchikpa kallpan: por la fuerza de nuestros niños." |

Ritmo: unas 2.5 palabras por segundo. Si al leerlo con cronómetro pasa de 3:50, recorten primero la fila de 2:40 (arquitectura): el jurado la puede leer en Devpost.

## Para sumar en "Presentación e impacto"
- Una cifra clara (55.8 %), un plato real y una historia de una familia (puede ser ficticia, aclarándolo).
- Si consiguen la opinión de una enfermera o nutricionista de Abancay (aunque sea por WhatsApp), muéstrenla: suma mucha credibilidad.
