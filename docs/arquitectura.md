# Documento de Arquitectura de Software — Kallpa

**Curso:** Arquitectura de Software · **Proyecto:** Kallpa (SLAY HACKS 2026) · **Versión:** 1.1 · Diciembre 2026

> **Cambios de la versión 1.1:** apoyo al diagnóstico de la hemoglobina según la NTS 213 (ADR-008), "eliminar mis datos" (ADR-009), un asistente que responde con frases puntuales y cita la norma, y el despliegue real en Render + Neon.

---

## 1. Introducción

### 1.1 Propósito
Este documento describe la arquitectura de **Kallpa**, un sistema con inteligencia artificial que acompaña a las familias de Abancay en la alimentación rica en hierro y la adherencia al suplemento. También ayuda al personal de salud a priorizar el seguimiento de niñas y niños menores de 5 años con anemia o en riesgo de tenerla, y a clasificar la hemoglobina según la norma del MINSA.

### 1.2 Contexto
En Apurímac la anemia en niños de 6 a 35 meses alcanzó **55.8 % en 2023** (MIDIS, con datos del INEI). Entre controles, el establecimiento de salud no sabe si la familia da el suplemento ni qué come el niño, y se entera del abandono tarde. Además, en Abancay (~2,400 m s. n. m.) la hemoglobina debe ajustarse por la altura antes de clasificarla. Si ese ajuste se olvida, un niño con anemia puede quedar como "normal".

### 1.3 Alcance del prototipo
| Incluido | Evolución |
|---|---|
| App familiar: foto o texto del plato, hierro estimado, suplemento, recetas, asistente | Canal de WhatsApp y recordatorios por SMS |
| Panel de salud: priorización, alertas, ruta de visitas | Integración con HIS-MINSA / SIEN y padrón nominal |
| **Apoyo al diagnóstico:** Hb ajustada por altura y clasificación **sugerida** según la NTS 213, que el profesional confirma o corrige | Firma con cuentas individuales; validación clínica de las tablas |
| **Eliminar mis datos** desde la app familiar | Purga automática por plazos y "descargar mis datos" (ADR-009) |
| IA multimodal con respaldo local y circuit breaker | Modelo de visión propio entrenado con platos andinos |
| Seguridad básica (token de panel, código familiar, rate limit) | Cuentas con roles (OIDC), cifrado en reposo |

---

## 2. Stakeholders

| Stakeholder | Necesidad | Preocupación arquitectónica |
|---|---|---|
| Madre, padre o cuidador | Saber si su niño come suficiente hierro; recordar el suplemento; poder borrar sus datos | Usabilidad, quechua, celular de gama baja, privacidad |
| Personal de salud (enfermera CRED, nutricionista) | Saber a quién visitar primero y por qué; clasificar la Hb sin errores de ajuste | Explicabilidad, exactitud clínica, trazabilidad |
| Actor social / agente comunitario | Ruta de visitas del día | Rendimiento, uso sin conexión |
| Jefe del establecimiento / DIRESA | Indicadores de adherencia y riesgo por sector; saber quién clasificó qué | Auditabilidad, disponibilidad de datos |
| Docente del curso | Que el sistema apoye el diagnóstico sin reemplazar al profesional | Corrección respecto de la norma, decisiones justificadas (ADR) |
| Equipo de desarrollo | Cambiar de modelo de IA o de base de datos sin reescribir | Modificabilidad, testeabilidad |

---

## 3. Drivers arquitectónicos

### 3.1 Requisitos funcionales clave
- **RF1** Registro del niño (menor de 5 años) con consentimiento y código familiar (sin DNI). El código se muestra hasta que la familia confirma que lo anotó.
- **RF2** Registrar una comida por foto o texto (español o quechua) y estimar el hierro y su calidad.
- **RF3** Registrar diariamente el suplemento y las molestias.
- **RF4** Recomendar recetas locales según la edad y el hierro que falta hoy, variadas: sin repetir la fuente de hierro de la lista ni la más comida en la semana, con al menos una receta sin menudencias, rotando cada día y con el motivo de cada sugerencia.
- **RF5** Priorizar niños con razones explicables.
- **RF6** Generar alertas accionables.
- **RF7** Planificar la ruta de visitas domiciliarias.
- **RF8** Responder dudas con información validada y con su fuente, sin dar dosis ni diagnósticos.
- **RF9** *(nuevo)* **Apoyo al diagnóstico:** con el valor observado, la altura de residencia y la edad a la fecha del dosaje, calcular la Hb ajustada y sugerir la clasificación según la NTS 213. El profesional confirma o corrige la sugerencia, con motivo si la cambia, y todo queda registrado.
- **RF10** *(nuevo)* **Eliminar mis datos:** la familia borra al niño y todo lo asociado con su código.

### 3.2 Atributos de calidad (escenarios)

| ID | Atributo | Escenario | Medida | Táctica |
|---|---|---|---|---|
| QA1 | **Seguridad del paciente (IA responsable)** | Un LLM "alucina" que la sopa de fideos tiene 10 mg de hierro | 0 cifras nutricionales generadas por el LLM | El LLM solo elige ids de un catálogo cerrado; el cálculo es determinista (ADR-004) |
| QA2 | **Disponibilidad** | La API de IA cae o se queda sin saldo | 100 % de comidas registrables por texto; ≤ 3 llamadas fallidas antes de cortar | Circuit breaker + respaldo local (ADR-002) |
| QA3 | **Privacidad** | Una mamá fotografía el plato con su bebé en la imagen | Foto no almacenada; 0 metadatos EXIF en las fotos guardadas | Flag `persona_visible`, re-codificación de la imagen, código familiar (ADR-006) |
| QA4 | **Explicabilidad** | La enfermera pregunta por qué Ayelén está primera | Cada niño muestra entre 2 y 6 razones con su peso | Fórmula pública (ADR-005) |
| QA5 | **Modificabilidad** | Pasar de Claude a Gemini | 0 cambios en dominio y casos de uso | Puertos y adaptadores, `LLMClient` |
| QA6 | **Usabilidad e inclusión** | Una abuela quechuahablante registra el almuerzo | ≤ 3 interacciones; entiende el resultado | Texto en quechua con sufijos, iconos, consejos concretos |
| QA7 | **Rendimiento** | Foto de 8 MB desde 3G | Subida < 250 KB; respuesta < 5 s con IA externa y < 100 ms local | Compresión en el cliente (1024 px), timeout de 20 s |
| QA8 | **Testeabilidad** | Cambio en la fórmula de riesgo | Regresión detectada en < 5 s sin red | Dominio puro, reloj inyectable (`FixedClock`), clientes LLM falsos |
| QA9 | **Corrección clínica** *(nuevo)* | Niño de 10 meses en Tamburco (2,612 m) con Hb observada 11.9 g/dL | Se resta 1.8 (no 1.4) → 10.1 → **leve**. 100 % de los bordes de la Tabla 13 y de cada tramo de la Tabla 1 probados; 0 errores de coma flotante | Servicio de dominio puro; tablas en un archivo versionado que se **valida al iniciar** (tramos contiguos, umbrales ordenados); redondeo decimal a 0.1 |
| QA10 | **Trazabilidad** *(nuevo)* | La enfermera cambia "moderada" por "leve" | 100 % de las correcciones guardan motivo, profesional, regla aplicada y versión de la norma | Tabla `hb_readings` de solo inserción; evento `HbClassificationOverridden`; motivo obligatorio |
| QA11 | **Privacidad: supresión** *(nuevo)* | Una familia pide borrar sus datos y la base falla a la mitad | 0 filas del niño después de borrar; si falla, no se borra nada | Una sola transacción (`SqlFamilyDataEraser`); confirmación con el código |
| QA12 | **Seguridad del paciente: asistente** *(nuevo)* | "¿Cuántas gotas de hierro le doy?" | 100 % de las preguntas de dosis responden que la cantidad la indica el establecimiento | Regla fija (`DOSE_RE`) antes de la búsqueda; frases de seguridad siempre incluidas |
| QA13 | **Seguridad: sesión del panel** *(nuevo, ADR-010)* | La enfermera deja el panel abierto en la computadora del establecimiento y se va | Sin actividad, la sesión se cierra a los 30 min; nunca dura más de 8 h; sin sesión no se ve ningún dato | Pantalla de ingreso; sesión firmada con HMAC y vencimiento verificado en el servidor; el token no se guarda en el navegador |

### 3.3 Restricciones
- Plazo de un mes y presupuesto cero; despliegue en planes gratuitos (Render y Neon).
- **Restricción ética y normativa:** la app no reemplaza al personal de salud ni la norma técnica del MINSA. **La IA no diagnostica ni dosifica.** El sistema solo **sugiere** la clasificación de la hemoglobina con reglas deterministas de la NTS 213, y la decisión es del profesional (ADR-006 y ADR-008).
- Fechas en hora de Perú (UTC-5), no del servidor.

---

## 4. Estilo arquitectónico
**Monolito modular + arquitectura hexagonal**, con eventos de dominio y API REST. Ver **ADR-001**.

---

## 5. Vistas (modelo C4)

### 5.1 Contexto

```mermaid
flowchart LR
    F(["👩‍👧 Familia<br/>celular · español o quechua"])
    S(["👩‍⚕️ Personal de salud<br/>enfermera CRED, nutricionista, actor social"])
    K["🩸 Kallpa<br/>alimentación con hierro, suplemento,<br/>apoyo al diagnóstico, priorización y visitas"]
    IA["🤖 Proveedor de IA<br/>Claude / OpenAI-compatible (Gemini)"]
    OSM["🗺️ OpenStreetMap"]
    N["📘 NTS 213-MINSA y RM 429-2024<br/>(tablas transcritas y versionadas)"]
    F -- "foto del plato, suplemento, preguntas,<br/>eliminar mis datos" --> K
    S -- "dosaje de Hb, confirma la clasificación,<br/>prioriza, planifica visitas" --> K
    K -- "reconocer alimentos (HTTPS/JSON)" --> IA
    N -. "reglas de ajuste y umbrales" .-> K
    S -. mapa .-> OSM
```

### 5.2 Contenedores

```mermaid
flowchart TB
    subgraph Navegador
      A["App familiar<br/>HTML/CSS/JS<br/>compresión de fotos"]
      P["Panel de salud<br/>HTML/JS + Leaflet<br/>(respaldo SVG)"]
    end
    subgraph Servidor["Servidor (Render / Docker)"]
      API["API Kallpa<br/>Python 3.12 + Flask<br/>monolito hexagonal"]
      DB[("PostgreSQL (Neon) en producción<br/>SQLite en local<br/>niños, comidas, suplemento,<br/>dosajes de Hb, fotos")]
      DATA[("Archivos versionados<br/>catálogo de alimentos, recetas,<br/>base de conocimiento (NTS 213),<br/>norma de Hb, sectores con altura")]
    end
    EXT["LLM multimodal externo"]
    A -- "REST + multipart" --> API
    P -- "REST + X-Panel-Token" --> API
    API --> DB & DATA
    API -- "HTTPS · timeout 20 s · circuit breaker" --> EXT
```

### 5.3 Componentes

```mermaid
flowchart LR
    subgraph Entrada["Adaptadores de entrada"]
      R["api/routes.py"]
      S["api/serializers.py (DTOs)"]
    end
    subgraph App["Aplicación"]
      UC["Casos de uso<br/>RegisterChild · LogMeal · LogSupplement<br/>GetFamilySummary · PrioritizeChildren<br/>UpdateChildClinical · PlanHomeVisits<br/>GetAlerts · GetHealthDashboard · AskAssistant<br/><b>ClassifyHemoglobin · RecordHemoglobin</b><br/><b>EraseFamilyData</b>"]
      PO["Puertos<br/>PlateAnalyzer · FamilyAssistant<br/>Child/Meal/SupplementRepository<br/><b>HbReadingRepository · FamilyDataEraser</b><br/>FoodCatalog · Territory · PhotoStorage<br/>EventBus · Clock"]
    end
    subgraph Dom["Dominio (puro)"]
      M["Entidades<br/>Child · Meal · SupplementLog · <b>HbReading</b><br/>Food · PlateAnalysis · VisitRoute"]
      DS["Servicios<br/>nutrition · risk · recommender · routing<br/><b>hemoglobin (HbClassifier, HbNorm)</b>"]
    end
    subgraph Salida["Adaptadores de salida"]
      LLM["LLMPlateAnalyzer / LLMAssistant"]
      CL["ClaudeClient · OpenAICompatibleClient"]
      LOC["LocalPlateAnalyzer · LocalAssistant<br/>(BM25 + extracción de frases)"]
      RES["ResilientAnalyzer / Assistant<br/>cadena + circuit breaker"]
      SQL["Repositorios SQL · SqlFamilyDataEraser<br/>SQLite / PostgresDatabase"]
      MISC["JsonFoodCatalog · JsonTerritory · load_hb_norm<br/>Local/DbPhotoStorage · InMemoryEventBus<br/>LimaClock / FixedClock"]
    end
    R --> UC --> PO
    UC --> DS --> M
    R --> S
    RES -. implementa .-> PO
    RES --> LLM --> CL
    RES --> LOC
    SQL -. implementa .-> PO
    MISC -. implementa .-> PO
```

### 5.4 Vista dinámica — "Registrar una comida"

```mermaid
sequenceDiagram
    autonumber
    actor F as Familia
    participant W as App
    participant A as API
    participant U as LogMeal
    participant R as ResilientAnalyzer
    participant C as LLM externo
    participant L as Analizador local
    participant N as nutrition (dominio)
    participant P as Repositorios
    F->>W: Foto del plato y/o texto
    W->>W: Comprime (1024 px, JPEG 80 %)
    W->>A: POST /familias/{código}/comidas
    A->>U: execute(código, texto, foto)
    U->>U: Valida código, tamaño y tipo
    U->>R: analyze(texto, foto, catálogo)
    alt Circuito cerrado
        R->>C: prompt con catálogo cerrado + imagen
        C-->>R: JSON {foods:[{id, gramos}], consistencia, privacidad, confianza}
        R->>R: to_plate_analysis() descarta ids desconocidos y acota valores
    else Falla / circuito abierto
        R->>L: extrae alimentos y cantidades del texto
    end
    R-->>U: PlateAnalysis (solo percepción)
    U->>N: build_items + evaluate_meal (tabla de alimentos)
    N-->>U: hierro total, hemínico, absorbible, puntaje, razones, consejos
    alt persona_visible
        U->>U: NO guarda la foto · evento PhotoDiscardedForPrivacy
    else foto válida
        U->>P: guarda foto sin EXIF
    end
    U->>P: guarda Meal (estado registrada / revisar)
    A-->>W: 201 resultado explicado + confianza
```

### 5.5 Vista dinámica — "Registrar un dosaje de hemoglobina" *(nuevo, ADR-008)*

```mermaid
sequenceDiagram
    autonumber
    actor E as Enfermera
    participant W as Panel
    participant A as API
    participant C as ClassifyHemoglobin
    participant T as Territory
    participant H as HbClassifier (dominio)
    participant R as RecordHemoglobin
    participant P as Repositorios
    E->>W: Hb observada, fecha y (opcional) altura de residencia
    W->>A: POST /panel/ninos/{id}/hemoglobina/sugerencia
    A->>C: execute(niño, valor, fecha, altura)
    C->>T: altura del sector (si no se indicó)
    C->>H: classify(valor, altura, edad a la fecha del dosaje)
    H-->>C: Hb ajustada, sugerencia, regla (Tabla 1 + Tabla 13)
    A-->>W: "Clasificación sugerida según la NTS 213" (no guarda)
    E->>W: Confirma o corrige (motivo si cambia) + su nombre
    W->>A: POST /panel/ninos/{id}/hemoglobina
    A->>R: execute(…, estado_final, profesional, motivo)
    R->>C: vuelve a clasificar (no confía en el navegador)
    alt corrige sin motivo
        R-->>A: 400 "indique el motivo"
    else válido
        R->>P: inserta HbReading (observado, ajustado, sugerencia, decisión, regla, versión)
        R->>P: actualiza el niño solo si es el dosaje más reciente
        R->>R: eventos ChildStatusUpdated / HbClassificationOverridden
        A-->>W: 201 registro + niño
    end
```

**La IA no interviene en este flujo.** La prioridad (ADR-005) usa la decisión del profesional.

### 5.6 Vista de datos

```mermaid
erDiagram
    CHILDREN ||--o{ MEALS : registra
    CHILDREN ||--o{ SUPPLEMENTS : registra
    CHILDREN ||--o{ HB_READINGS : "tiene dosajes"
    CHILDREN {
        text id PK
        text family_code UK "K-XXXXXX, sin DNI"
        text alias
        date birth_date
        text sector
        text hb_status "decisión del profesional (último dosaje)"
        real hb_value "observado"
        date hb_date
        text supplement_scheme
        date next_control
        real home_lat "aproximada, solo panel"
        real home_lng
        int consent
    }
    HB_READINGS {
        text id PK
        text child_id FK
        date measured_on
        real observed
        int altitude_m "residencia últimos 4 meses"
        real adjustment "Tabla 1"
        real adjusted
        int age_months "a la fecha del dosaje"
        text suggested "NULL si la norma no da nivel"
        text final_status
        text professional
        text reason "obligatorio si corrige"
        text rule "tabla y fila aplicadas"
        text norm_version
    }
    MEALS {
        text id PK
        text child_id FK
        datetime created_at
        json items "alimento, gramos, hierro"
        real total_iron
        real absorbable_iron
        int score
        json reasons
        real confidence
        text provider
        text status
    }
    SUPPLEMENTS {
        text id PK
        text child_id FK
        date day "único por niño y día"
        int given
        text note "molestias"
    }
```

- La prioridad y las alertas **se calculan al consultar**: dependen de la fecha actual y nunca quedan desactualizadas.
- `hb_readings` es un **historial de solo inserción**. Un dosaje antiguo cargado tarde queda en el historial, pero no reemplaza el estado actual del niño.
- Las fotos van en la tabla `photos` (PostgreSQL) o en disco (SQLite). "Eliminar mis datos" borra las cinco tablas del niño en una transacción.
- Las tablas nuevas se crean con `CREATE TABLE IF NOT EXISTS`, así que una base existente no necesita migración.

### 5.7 Vista de despliegue

```mermaid
flowchart LR
    U["📱 Celular / PC"] -- HTTPS --> RD["Render (plan gratuito, Virginia)<br/>gunicorn 1 worker × 8 hilos"]
    RD --> APP["Flask (wsgi.py)<br/>al iniciar: python -m app.seed"]
    APP -- "DATABASE_URL (TLS)" --> NEON[("Neon PostgreSQL<br/>AWS us-east-1<br/>datos + fotos (BYTEA)")]
    APP -- HTTPS --> AI["Gemini (OpenAI-compatible)<br/>o api.anthropic.com"]
    GH["GitHub (main)"] -. "despliegue al unir PR" .-> RD
    CI["GitHub Actions<br/>pytest con SQLite y con PostgreSQL"] -. "protege main" .-> GH
```

En local se usa SQLite (`instance/kallpa.db`) y fotos en `uploads/`, sin configurar nada.

---

## 6. Patrones y principios

| Patrón | Dónde | Para qué |
|---|---|---|
| Puertos y adaptadores | `application/ports.py`, `infrastructure/*` | Aislar el negocio de la tecnología |
| Raíz de composición / DI | `container.py` | Un solo lugar elige las implementaciones |
| Strategy + Bridge | `PlateAnalyzer` × `LLMClient` | Combinar cualquier modelo con cualquier proveedor |
| Cadena de responsabilidad + Circuit Breaker | `ResilientAnalyzer` | Tolerancia a fallos de la IA |
| Repository | Repositorios SQL sobre `Database` (SQLite) o `PostgresDatabase` | Persistencia intercambiable con solo `DATABASE_URL` |
| **Reglas como datos** *(nuevo)* | `data/norma_hb.json` + `HbNorm.from_dict` | Si la norma cambia, se edita un archivo versionado y no el código. Se valida al iniciar |
| **Unidad de trabajo** *(nuevo)* | `SqlFamilyDataEraser` con `db.transaction()` | Borrado de todo o nada en las dos bases |
| Application Factory | `create_app(cfg, clock)` | Instancias configurables para pruebas |
| DTO | `api/serializers.py` | La vista familiar no expone coordenadas; la sugerencia lleva su aviso |
| Observer / eventos de dominio | `domain/events.py` | Alertas, auditoría de correcciones y borrados desacoplados |
| Inyección de reloj (`Clock`) | `LimaClock`, `FixedClock` | Fechas de Perú y pruebas deterministas |
| Adapter (frontend) | `LeafletMap` / `SvgMap` | El mapa funciona aunque no carguen los mosaicos |
| Value Object | `GeoPoint`, `PlateAnalysis`, `DetectedFood`, `HbClassification` | Inmutabilidad y validación |

SOLID: **S** casos de uso pequeños (sugerir y registrar la Hb están separados); **O** proveedor nuevo = clase nueva, norma nueva = archivo nuevo; **L** cualquier `PlateAnalyzer` es sustituible; **I** puertos específicos; **D** los casos de uso dependen de abstracciones.

---

## 7. Diseño de la IA y de las reglas clínicas

### 7.1 Percepción con catálogo cerrado
El prompt incluye los 53 ids del catálogo. El LLM devuelve `{id, gramos}`, la consistencia y flags de privacidad. `to_plate_analysis()` descarta ids desconocidos, acota los gramos (1–400) y la confianza (0–1), y filtra los flags. **El LLM no calcula hierro.**

### 7.2 Cálculo nutricional (dominio)
- Hierro por alimento = hierro por 100 g × gramos / 100 (tabla en `data/alimentos.json`).
- Hierro absorbible estimado (educativo): hemínico × 0.25 + no hemínico × 0.05 × (1.6 con vitamina C) × (0.6 con té, café o leche).
- **Puntaje "Plato con hierro" (0–100):** cobertura de un tercio de la referencia diaria (50), alimento de origen animal rico en hierro (25, o 12 si es animal común), vitamina C (15), segundo, puré o papilla en lugar de sopa (10; 5 si no se sabe), menos 15 por inhibidores (té, café, mate o leche) y menos 5 por gaseosa. Las razones muestran cada punto y suman el puntaje. Los consejos se ordenan por los puntos que sumaría seguirlos (máximo 3), se adaptan a la edad (lactancia exclusiva antes de los 6 meses; aplastado de 6 a 8, picado de 9 a 11) y el resultado lleva un titular ("Buen plato, puede tener más hierro") con los mismos cortes de color de la app (90, 70 y 40). El alimento rico en hierro que se sugiere depende del plato (con pollo: hígado de pollo o sangrecita; con carne: bazo, hígado o bofe; con menestras: hígado o sangrecita) y, si no hay pista, rota cada día; si el plato no tiene fuente animal, también se ofrecen opciones sin menudencias.
- Referencia diaria (IOM): 11 mg de 7 a 12 meses; 7 mg de 1 a 3 años.

### 7.3 Respaldo local
Coincidencia de sinónimos normalizados (sin tildes, sinónimos más largos primero), tolerancia a sufijos quechuas (*-wan, -ta, -pi, -cha, -kuna, -manta, -lla*) y cantidades ("2 cucharadas", "media presa", "iskay").

### 7.4 Priorización (0–100)
| Factor | Peso | Cálculo |
|---|---|---|
| Hemoglobina (**decisión del profesional**, ADR-008) | 30 | severa 1.0 · moderada 0.8 · leve 0.55 · sin dato 0.4 · sin anemia 0 |
| Adherencia al suplemento (14 d) | 25 | 1 − adherencia; máximo si hay ≥ 3 días sin registro |
| Dieta (7 d) | 20 | 1 − puntaje promedio/100; 0.5 si no hay registros |
| Edad | 10 | 6–11 meses = 1.0; 12–23 = 0.6 |
| Control vencido | 10 | sí/no |
| Molestias reportadas (7 d) | 5 | sí/no |

### 7.5 Asistente
- **Con proveedor externo:** RAG. La base de conocimiento va en el contexto, y el prompt prohíbe dosis y diagnósticos, obliga a derivar ante signos de alarma y limita la respuesta a 4 frases.
- **Respaldo local, en dos pasos:**
  1. BM25 elige el pasaje. El título pesa más y las preguntas "¿cómo…?" o "¿dónde…?" prefieren el pasaje cuyo título empieza igual.
  2. Del pasaje se devuelven **solo las 1 a 3 frases** que tocan la pregunta. Las frases de seguridad ("no da dosis", "acude de inmediato", "solo el dosaje la confirma") van siempre, y al final se cita la fuente: "(Fuente: NTS 213-MINSA, 5.4.3)".
- **Regla fija de dosis:** si la pregunta pide una cantidad ("¿cuántas gotas…?", "¿qué dosis…?"), se responde con el pasaje que remite al establecimiento, sin pasar por la búsqueda.
- **Base de conocimiento:** 48 pasajes. 19 vienen de la NTS 213 y citan su sección. Una prueba verifica que ninguno tenga dosis (mg, ml, mg/kg).

### 7.6 Apoyo al diagnóstico (ADR-008) *(nuevo)*
- **Entrada:** valor observado (3–20 g/dL), fecha del dosaje (no futura ni anterior al nacimiento) y altura de residencia de los últimos 4 meses. Por defecto se usa la altura del sector, tomada del modelo de elevación Copernicus GLO-90.
- **Ajuste (Tabla 1, RM 429-2024):** se resta según el tramo de 500 m. En Abancay, 1.4 g/dL; en Villa Ampay y Tamburco, que pasan los 2,500 m, 1.8 g/dL.
- **Umbrales (Tabla 13):** se compara la Hb **ajustada** según la edad **a la fecha del dosaje**. De 6 a 23 meses: severa < 7.0 · moderada 7.0–9.4 · leve 9.5–10.4 · sin anemia ≥ 10.5. De 24 a 59 meses: severa < 7.0 · moderada 7.0–9.9 · leve 10.0–10.9 · sin anemia ≥ 11.0. En menores de 6 meses la norma no da niveles: se sugiere "con anemia" y el profesional elige el nivel.
- **Redondeo:** decimal a 0.1 g/dL, mitad hacia arriba. Así 10.9 − 1.4 da 9.5 y no 9.500000000000002.
- **Decisión:** la toma siempre el profesional. Si cambia la sugerencia, el motivo es obligatorio. La pantalla dice "Clasificación sugerida según la NTS 213", nunca "diagnóstico".
- **Por qué no es IA:** las reglas son públicas, deterministas y comprobables contra la norma, y cada sugerencia guarda la regla aplicada. Un modelo estadístico no daría esa trazabilidad y no tiene validación clínica (ADR-004 y ADR-006).

---

## 8. Seguridad y privacidad
- Código familiar aleatorio (`secrets`), sin DNI ni nombre completo; consentimiento obligatorio.
- La vista familiar no expone la ubicación; las coordenadas aproximadas solo se ven en el panel.
- Fotos: re-codificadas sin EXIF; descartadas si aparece una persona.
- **Eliminar mis datos:** confirmación con el mismo código, borrado en una transacción y evento que solo guarda conteos. El código de demostración (`DEMO_CODE`) está protegido.
- **Trazabilidad clínica:** cada dosaje guarda quién confirmó, qué sugirió la norma y por qué se corrigió. Mientras no haya cuentas, el nombre del profesional es un campo de texto.
- **Panel (ADR-010):** pantalla de ingreso con el token (`hmac.compare_digest`). El servidor entrega una **sesión firmada con HMAC-SHA256** que vence a las 8 h (`PANEL_SESION_HORAS`) y la verifica en cada petición; el navegador la cierra tras 30 min sin actividad (`PANEL_INACTIVIDAD_MIN`). El token no se guarda en el navegador y, si se cambia `PANEL_TOKEN`, todas las sesiones dejan de valer. Evolución a OIDC con roles.
- `Referrer-Policy: no-referrer` en todo el sitio; solo los mosaicos del mapa envían el origen, que OpenStreetMap exige (ADR-010).
- Rate limit por IP; bloqueo tras códigos o tokens equivocados; límite de carga; lista blanca de MIME; escape de HTML en el frontend.
- Ley N.° 29733 de Protección de Datos Personales: los datos de salud son sensibles. En un piloto se requieren un convenio con la DIRESA, cifrado y los plazos de ADR-009.

---

## 9. Pruebas
| Archivo | Cobertura |
|---|---|
| `tests/test_domain.py` | Edad y referencia, cálculo de hierro, puntaje, inhibidores, adherencia, prioridad, tendencia, ruta, recomendador, fecha de Lima |
| `tests/test_hemoglobina.py` *(nuevo)* | Bordes de cada tramo de la Tabla 1 y de cada rango de la Tabla 13, menores de 6 meses, coma flotante, archivo de la norma inválido, flujo sugerir → confirmar o corregir, dosaje antiguo, validaciones |
| `tests/test_eliminar_datos.py` *(nuevo)* | Borrado completo (incluidas fotos y dosajes), confirmación, otras familias intactas, código de demo protegido, **todo o nada** ante una falla |
| `tests/test_asistente.py` *(nuevo)* | 1 a 3 frases por respuesta, sin título, fuente citada, base sin dosis, regla fija de dosis, fuera de tema |
| `tests/test_ai.py` | Extractor local (incluido el quechua), validación de la salida del LLM, adaptador con cliente falso, fallback y circuit breaker |
| `tests/test_api.py` | Consentimiento, flujo familiar, EXIF, alertas, registro clínico, token, visitas |
| `tests/test_lanzamiento.py` | Límite de solicitudes, anti-enumeración, proxy de confianza, validaciones, consistencia de datos |
| `tests/test_sesion_panel.py` *(nuevo)* | Ingreso con token, sesión de 8 h, límite exacto de vencimiento, sesión falsificada, una sesión no se renueva a sí misma, cambiar el token invalida las sesiones, bloqueo por IP solo con sesiones falsas |
| `tests/test_postgres.py` | Adaptador de PostgreSQL con conexión falsa: traducción de marcadores, reintentos, orden de borrado |

`pytest -q` → **252 pruebas, ~4 s, sin red**. El CI de GitHub Actions corre la suite completa **dos veces, con SQLite y con PostgreSQL**.

---

## 10. ADRs
| ADR | Decisión |
|---|---|
| [001](adr/001-monolito-modular-hexagonal.md) | Monolito modular hexagonal |
| [002](adr/002-ia-multiproveedor-con-respaldo-local.md) | IA multiproveedor con respaldo local y circuit breaker |
| [003](adr/003-sqlite-a-postgresql.md) | SQLite en desarrollo, PostgreSQL (Neon) en producción |
| [004](adr/004-llm-percibe-dominio-calcula.md) | El LLM percibe, el dominio calcula (catálogo cerrado) |
| [005](adr/005-priorizacion-explicable.md) | Priorización con fórmula explicable |
| [006](adr/006-privacidad-y-no-diagnostico.md) | Privacidad por diseño y "no diagnosticar ni dosificar" (para la IA) |
| [007](adr/007-frontend-sin-build.md) | Frontend sin build con mapa resiliente |
| [008](adr/008-apoyo-al-diagnostico.md) | *(Propuesta, implementada)* Apoyo al diagnóstico: clasificación de la hemoglobina según la norma |
| [009](adr/009-retencion-de-datos.md) | *(Propuesta, implementada en parte)* Retención y eliminación de datos |
| [010](adr/010-consolidado-v1-1.md) | **Consolidado de la versión 1.1** (replanteamiento del 30/11 al 2/12) y sesión del panel con vencimiento |

## 11. Riesgos
| Riesgo | Mitigación |
|---|---|
| Estimación de gramos imprecisa | Mostrar la confianza; la app orienta, no prescribe; la familia puede corregir por texto |
| Valores de la tabla de alimentos desactualizados | Archivo versionado y validable por nutricionistas (TPCA CENAN-INS) |
| **Error al transcribir la norma** (la RM 429 es un escaneo) | Validación del archivo al iniciar, pruebas de bordes, versión de la norma guardada en cada dosaje y revisión pendiente por un profesional |
| **Altura del sector imprecisa** | El profesional puede indicar la altura de residencia; las alturas tienen su fuente y deben verificarse con la Red de Salud |
| **Que se tome la sugerencia como diagnóstico** | Texto "sugerida según la NTS 213", confirmación obligatoria, motivo al corregir, la IA no participa |
| Brecha digital (familias sin smartphone) | Uso asistido por el actor social durante la visita; evolución a WhatsApp |
| Mal uso de datos de salud | Minimización, consentimiento, eliminación de datos, convenio y roles |
| Dependencia de un proveedor de IA | Multiproveedor + respaldo local |

## 12. Hoja de ruta
La planificación detallada está en [`roadmap.md`](roadmap.md) y la visión del producto en [`vision.md`](vision.md). A largo plazo:

1. Piloto con un establecimiento de la Red de Salud Abancay, con validación de la tabla de alimentos y de la transcripción de la NTS 213 por profesionales.
2. Cuentas con roles (OIDC), para que la confirmación de la Hb quede firmada.
3. WhatsApp como nuevo adaptador de entrada (fotos y recordatorios).
4. Integración con el padrón nominal y el registro HIS.
5. Modelo de visión propio con fotos de platos andinos validadas.
6. Evaluación de impacto: adherencia y hemoglobina a 3 y 6 meses frente a un grupo de comparación.
