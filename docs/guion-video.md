# Guion del video (3:30 a 3:50 min)

Formato: grabación de pantalla + voz en español + **subtítulos en inglés**. Súbanlo a YouTube como "No listado".

Subtítulos listos: [`video/subtitulos-en.srt`](video/subtitulos-en.srt) (40 bloques, tiempos según esta tabla). En YouTube Studio → *Subtítulos* → *Subir archivo* → *Con sincronización*. Si la narración no coincide con los tiempos, usen *Sincronización automática* con el mismo texto.

Antes de grabar: despliegue con API key (para mostrar la foto), `python -m app.seed --reset`, y la **foto real de un plato** preparado por el equipo (sangrecita con arroz, por ejemplo) **sin personas**. Si filman a una familia, pidan su autorización por escrito; mejor usen solo manos y platos.

| Tiempo | En pantalla | Narración |
|---|---|---|
| 0:00–0:20 | Mercado de Abancay, platos típicos, texto "55.8 %" | "En Apurímac, más de la mitad de los niños de 6 a 35 meses tiene anemia. No es solo un número: afecta su cerebro, su aprendizaje y sus defensas. Y casi siempre empieza en el plato." |
| 0:20–0:35 | Logo de Kallpa | "Les presentamos Kallpa, que en quechua significa *fuerza*. Inteligencia artificial para que las familias y el establecimiento de salud venzan juntos a la anemia." |
| 0:35–1:15 | App familiar: foto del plato → resultado con puntaje, alimentos, hierro y consejos | "Una mamá toma la foto del almuerzo de su hija. La IA reconoce los alimentos y las porciones, y Kallpa calcula el hierro con una tabla de alimentos. Le dice qué tan bueno es el plato y cómo mejorarlo: por ejemplo, que el té quita el hierro o que dos cucharadas de sangrecita hacen la diferencia." |
| 1:15–1:30 | Escribir en quechua "huk tortilla runtu yawarwan" | "También funciona en quechua, y aunque no haya internet para la IA, Kallpa sigue funcionando con su modelo local." |
| 1:30–1:50 | Botón "Sí le di", nota "vomitó un poco", semana y recetas | "Cada día marca si le dio el suplemento. Si hay molestias, lo cuenta, y Kallpa le sugiere recetas con alimentos de la zona según la edad de su niña." |
| 1:50–2:25 | Panel: abrir la ficha de un niño de Tamburco → pestaña "Evolución" (gráficos de Hb, hierro y suplemento) → pestaña "Registrar dosaje" → Hb 11.9 → "Ver clasificación sugerida" → abrir "Regla aplicada" → confirmar con su nombre | "En el establecimiento, la enfermera registra la hemoglobina. Abancay está a más de dos mil metros, y la norma del MINSA obliga a ajustar el valor por la altura: aquí se restan 1.8. Un 11.9 que parecía normal es anemia leve. Kallpa **sugiere** la clasificación con las tablas de la norma y muestra la regla; la decisión es de la enfermera, que confirma o corrige con un motivo." |
| 2:25–2:55 | Lista priorizada, razones del #1, gráfico de evolución de la Hb, alertas, "Planificar ruta" | "Luego ve a los niños priorizados de 0 a 100 y **por qué**: anemia moderada, cinco días sin suplemento, control vencido. Recibe alertas y, con un clic, arma la ruta de visitas del día, caminando un cuarto menos." |
| 2:55–3:20 | Diagrama C4 + secuencia del dosaje; `pytest` en verde | "Por dentro, una regla clave: **la IA percibe, el sistema calcula**. El modelo solo reconoce alimentos de un catálogo cerrado; los números salen de una tabla auditable, así nunca inventa cifras. Y la hemoglobina no la clasifica una IA: la clasifican las tablas de la norma, probadas en cada límite. Usamos arquitectura hexagonal, circuit breaker y 243 pruebas automatizadas." |
| 3:20–3:45 | "Uso responsable de la IA" (pestaña Preguntar) + "Eliminar mis datos" (pestaña Mi niño/a) + equipo | "La IA no diagnostica ni da dosis: sugiere el sistema con la norma y decide el personal de salud. Protege la privacidad: sin DNI, no guarda fotos con personas y la familia puede borrar sus datos cuando quiera. Wawanchikpa kallpan: por la fuerza de nuestros niños." |

## Para sumar en "Presentación e impacto"
- Cifra clara (55.8 %), un plato real y una historia de una familia (puede ser ficticia, aclarándolo).
- Si consiguen la opinión de una enfermera o nutricionista de Abancay (aunque sea por WhatsApp), muéstrenla: suma mucha credibilidad.
