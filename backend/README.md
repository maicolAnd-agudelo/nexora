# Nexora · Backend

> Plataforma autoalojable que recopila noticias de distintos medios, las compara con los intereses de cada usuario y le envía cada día un correo con lo que le importa.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![uv](https://img.shields.io/badge/uv-gestor%20de%20paquetes-DE5FE9)
![Licencia](https://img.shields.io/badge/licencia-AGPL--3.0-blue)

Nexora **Community Edition** es gratuita, multiusuario y autoalojable. Este directorio contiene la API (FastAPI). El frontend vive en `../frontend` y cada parte se despliega en su propio contenedor.

La idea central es que el proyecto **funcione sin depender de APIs externas de pago**: los titulares se leen de los feeds RSS de cada medio, la similitud semántica se calcula con un modelo de embeddings que corre en el propio servidor y el correo sale por cualquier servidor SMTP.

---

## Contenido

- [Estado del proyecto](#estado-del-proyecto)
- [Cómo funciona](#cómo-funciona)
- [Modo semántico](#modo-semántico)
- [Arquitectura](#arquitectura)
- [Instalación](#instalación)
- [Configuración](#configuración)
- [Uso paso a paso](#uso-paso-a-paso)
- [Referencia de la API](#referencia-de-la-api)
- [Pruebas y calidad](#pruebas-y-calidad)
- [Decisiones de diseño](#decisiones-de-diseño)
- [Limitaciones conocidas](#limitaciones-conocidas)
- [Hoja de ruta](#hoja-de-ruta)
- [Capturas](#capturas)
- [Licencia](#licencia)

---

## Estado del proyecto

| Etapa | Descripción                                                                        | Estado |
| ----- | ---------------------------------------------------------------------------------- | ------ |
| 1     | Base del proyecto: configuración, `/health`, estructura                            | ✅     |
| 2     | Persistencia en JSON con escritura atómica y bloqueos                              | ✅     |
| 3     | Fuentes (medios) y sus feeds RSS                                                   | ✅     |
| 4     | Recolección de titulares por edición y vista previa de feeds                       | ✅     |
| 5     | Usuarios, roles, suscripciones y administrador inicial                             | ✅     |
| 6     | Modo semántico: embeddings locales, calibración y palabras exactas                 | ✅     |
| 7     | Correo diario: SMTP, plantilla HTML, vista previa y envíos de prueba               | ✅     |
| 8     | Procesamiento y programación automática (recolección, matching, correo y limpieza) | ⏳     |
| 9     | Autenticación de administradores                                                   | ⏳     |
| 10    | Modo IA (Ollama, OpenAI o Claude) con la noticia completa y resúmenes              | ⏳     |
| 11    | Frontend, Docker y CI en GitHub Actions                                            | ⏳     |

Hoy cada paso se ejecuta desde la API (por ejemplo, desde `/docs`). La programación automática llega en la etapa 8.

---

## Cómo funciona

Nexora no guarda un histórico de noticias: trabaja por **ediciones**. Una edición reúne los titulares publicados entre las **19:00 del día anterior y las 18:59:59 del día**, en la zona horaria de la instalación (`America/Bogota` por defecto), y se identifica por su fecha de cierre.

```mermaid
flowchart LR
    A[Feeds RSS<br/>de cada medio] -->|varias veces al día| B[Recolección]
    B --> C[(Titulares de<br/>la edición)]
    C -->|19:00| D[Matching<br/>por usuario]
    D --> E[Correo diario]
    E --> F[Limpieza<br/>de la edición]
```

1. **Recolección.** Se leen los feeds de los medios habilitados. Cada titular se normaliza (URL sin parámetros de rastreo como `utm_*` o `fbclid`), se descarta si no tiene fecha o si cae fuera de la ventana de la edición, y se unen los duplicados.
2. **Matching.** Cada titular se compara con las palabras clave de cada suscriptor y se calcula un score de 0 a 100.
3. **Correo.** Cada suscriptor recibe un correo con sus noticias agrupadas por palabra clave. Las palabras sin resultados aparecen con "Sin noticias hoy", así el usuario sabe que el sistema sí revisó.
4. **Limpieza.** Los datos de la edición se borran **solo cuando el procesamiento termina correctamente**.

---

## Modo semántico

### Dos tipos de palabras clave

Cada suscripción tiene dos listas:

| Lista                      | Para qué                                                   | Cómo coincide                                                       |
| -------------------------- | ---------------------------------------------------------- | ------------------------------------------------------------------- |
| `keywords` (temas)         | Conceptos: "inteligencia artificial", "fútbol", "economía" | Por significado (embeddings) o de forma literal                     |
| `exact_keywords` (nombres) | Nombres propios: equipos, personas, empresas               | Solo si la frase aparece literalmente en el título o la descripción |

La separación nació de un caso real: con "Atlético Nacional" como tema, el modelo devolvía cualquier noticia de fútbol y hasta de política _nacional_, porque el nombre está formado por palabras comunes. Como nombre exacto, solo llegan las noticias que lo mencionan.

La comparación literal no distingue mayúsculas ni tildes y busca la palabra completa ("Petro" no coincide con "Petrobras").

### Modelo de embeddings

El modelo corre **dentro del backend** con [FastEmbed](https://github.com/qdrant/fastembed) (ONNX Runtime): no necesita PyTorch, GPU ni un servicio aparte. Se descarga la primera vez que se usa y queda en `EMBEDDINGS_CACHE_DIR`.

| Modelo                                                        | Piso | Techo | Notas                                                         |
| ------------------------------------------------------------- | ---- | ----- | ------------------------------------------------------------- |
| `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` | 0,15 | 0,50  | **Por defecto.** El que mejor ordenó los titulares en español |
| `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | 0,07 | 0,45  | Más liviano y rápido                                          |
| `jinaai/jina-embeddings-v2-base-es`                           | 0,00 | 0,30  | Especializado en español e inglés                             |

### Score calibrado

La similitud coseno cruda no es comparable entre modelos ni fácil de interpretar como porcentaje. Por eso cada modelo tiene un **piso** y un **techo** calibrados con titulares reales, y el score se calcula así:

```text
score = clamp((similitud − piso) / (techo − piso), 0, 1) × 100
```

- Si la palabra clave aparece **literalmente** en el titular, el score es 100.
- Cada usuario define su **umbral** (1–100): solo le llegan las noticias que lo alcanzan.
- Las **palabras exactas** no usan el modelo ni el umbral: aparecen o no aparecen.
- El score se calcula **una sola vez por palabra clave única** y después se filtra con el umbral de cada usuario. Si cien usuarios siguen "fútbol", el modelo trabaja una vez.

La calibración se hizo con unos 160 titulares reales de El Tiempo. Para revisar cómo se comporta una palabra antes de usarla está `POST /matching/test`: devuelve los titulares más parecidos, su similitud cruda, el score y la distribución (mínimo, mediana, percentil 90 y máximo) en toda la edición.

---

## Arquitectura

### Stack

| Componente                 | Herramienta                                     |
| -------------------------- | ----------------------------------------------- |
| Lenguaje                   | Python 3.13                                     |
| Gestor de paquetes y build | [uv](https://docs.astral.sh/uv/) con `uv_build` |
| API                        | FastAPI + Uvicorn                               |
| Validación y configuración | Pydantic v2 + pydantic-settings                 |
| Cliente HTTP               | httpx2 (asíncrono)                              |
| Lectura de feeds           | feedparser                                      |
| Embeddings                 | FastEmbed (ONNX) + NumPy                        |
| Contraseñas                | Argon2id (argon2-cffi)                          |
| Plantillas de correo       | Jinja2                                          |
| Correo                     | `smtplib` de la librería estándar               |
| Pruebas y estilo           | pytest + Ruff                                   |

### Organización por funcionalidades

Cada módulo de negocio tiene las mismas piezas: `models` (entidad almacenada), `schemas` (entrada y salida de la API), `repository` (persistencia), `service` (reglas de negocio), `dependencies` (inyección de FastAPI) y `router` (endpoints).

```text
backend/
├── pyproject.toml
├── .env.example
├── DATA/                          # Datos en JSON (no se versionan)
├── src/nexora/
│   ├── main.py                    # Aplicación FastAPI y registro de routers
│   ├── core/                      # Configuración, ediciones, errores, seguridad, enums
│   ├── infrastructure/
│   │   ├── persistence/           # Almacenamiento JSON
│   │   ├── feeds/                 # Lector RSS
│   │   ├── embeddings/            # Modelos, perfiles de calibración y similitud
│   │   ├── email/                 # Envío SMTP
│   │   └── http_client.py
│   ├── modules/
│   │   ├── sources/               # Medios y feeds
│   │   ├── scraping/              # Recolección y vista previa
│   │   ├── articles/              # Titulares de cada edición
│   │   ├── users/                 # Usuarios, roles y suscripciones
│   │   ├── matching/              # Scores y coincidencias
│   │   └── deliveries/            # Correo diario (plantillas en templates/)
│   └── workers/                   # Tareas programadas (etapa 8)
└── tests/
    ├── unit/
    └── integration/
```

### Persistencia en JSON

Para una instalación pequeña y autoalojable no hace falta una base de datos: cada colección es un archivo JSON en `DATA/`.

- **Formato con sobre:** `{ "schema_version", "updated_at", "records" }`.
- **Escritura atómica:** se escribe en un archivo temporal y se reemplaza con `os.replace`, así un corte nunca deja un archivo a medias.
- **Bloqueos entre procesos** con `filelock` (en `DATA/.locks/`).
- **Validación al arrancar:** si un archivo está corrupto, la aplicación no inicia y **nunca lo sobrescribe**.
- Todo pasa por la interfaz `BaseStorage`, así que cambiar a una base de datos más adelante solo requiere otra implementación.

Las fechas se guardan en UTC y se muestran en la zona horaria configurada.

---

## Instalación

Requisitos: [uv](https://docs.astral.sh/uv/getting-started/installation/). uv instala Python 3.13 si no lo tienes.

```bash
git clone https://github.com/tu-usuario/nexora.git
cd nexora/backend

uv sync                     # Crea el entorno e instala las dependencias
cp .env.example .env        # Ajusta los valores (ver Configuración)
uv run nexora               # Inicia la API
```

- API: <http://127.0.0.1:8000>
- Documentación interactiva (Swagger): <http://127.0.0.1:8000/docs>

En desarrollo (`APP_ENV=development`) el servidor se recarga solo al guardar cambios.

Al arrancar por primera vez, Nexora crea los archivos de `DATA/` y, si no existe ningún administrador, crea uno con los datos de `INITIAL_ADMIN_*`.

---

## Configuración

Todo se configura con variables de entorno o con el archivo `.env`. Una variable desconocida o un valor inválido detienen el arranque con un mensaje claro.

### Aplicación y ediciones

| Variable                | Por defecto          | Descripción                                    |
| ----------------------- | -------------------- | ---------------------------------------------- |
| `APP_ENV`               | `development`        | `development`, `production` o `test`           |
| `APP_HOST` / `APP_PORT` | `127.0.0.1` / `8000` | Dirección de la API                            |
| `APP_TIMEZONE`          | `America/Bogota`     | Zona horaria de las ediciones y de los correos |
| `DATA_DIR`              | `DATA`               | Carpeta de datos (relativa a `backend/`)       |
| `PROCESSING_HOUR`       | `19`                 | Hora de cierre de la edición                   |

### Recolección

| Variable                       | Por defecto     | Descripción                                       |
| ------------------------------ | --------------- | ------------------------------------------------- |
| `SCRAPING_TIMEOUT_SECONDS`     | `15`            | Tiempo máximo por feed                            |
| `SCRAPING_MAX_CONCURRENCY`     | `5`             | Feeds leídos en paralelo                          |
| `SCRAPING_USER_AGENT`          | `NexoraBot/0.1` | Identificación ante los medios                    |
| `SCRAPING_RUNS_RETENTION_DAYS` | `7`             | Días que se conserva el registro de recolecciones |

### Embeddings

| Variable               | Por defecto                              | Descripción                                            |
| ---------------------- | ---------------------------------------- | ------------------------------------------------------ |
| `EMBEDDINGS_MODEL`     | `…paraphrase-multilingual-mpnet-base-v2` | Uno de los [modelos soportados](#modelo-de-embeddings) |
| `EMBEDDINGS_CACHE_DIR` | `.cache/models`                          | Dónde se guarda el modelo descargado                   |

### Administrador inicial

| Variable                 | Descripción                                     |
| ------------------------ | ----------------------------------------------- |
| `INITIAL_ADMIN_NAME`     | Nombre del primer administrador                 |
| `INITIAL_ADMIN_EMAIL`    | Correo del primer administrador                 |
| `INITIAL_ADMIN_PASSWORD` | Contraseña (mínimo 12 caracteres). **Cámbiala** |

Solo se usan si no existe ningún administrador. Si las dejas vacías, Nexora arranca y muestra una advertencia.

### Correo (SMTP)

| Variable                          | Por defecto | Descripción                                               |
| --------------------------------- | ----------- | --------------------------------------------------------- |
| `SMTP_HOST`                       | —           | Servidor SMTP. Si está vacío, el correo queda desactivado |
| `SMTP_PORT`                       | `587`       | Puerto                                                    |
| `SMTP_SECURITY`                   | `starttls`  | `starttls` (587), `ssl` (465) o `none`                    |
| `SMTP_USERNAME` / `SMTP_PASSWORD` | —           | Credenciales. Van juntas, o ninguna                       |
| `SMTP_TIMEOUT_SECONDS`            | `15`        | Tiempo máximo de conexión                                 |
| `EMAIL_FROM_ADDRESS`              | —           | Remitente                                                 |
| `EMAIL_FROM_NAME`                 | `Nexora`    | Nombre visible del remitente                              |
| `EMAIL_MAX_ITEMS_PER_KEYWORD`     | `10`        | Noticias por palabra clave en el correo                   |

#### Con Gmail

1. Activa la verificación en dos pasos en tu cuenta de Google.
2. Crea una **contraseña de aplicación** en _Cuenta de Google → Seguridad → Contraseñas de aplicación_.
3. Configura:

   ```env
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_SECURITY=starttls
   SMTP_USERNAME=tu-cuenta@gmail.com
   SMTP_PASSWORD=abcd efgh ijkl mnop
   EMAIL_FROM_ADDRESS=tu-cuenta@gmail.com
   ```

   Puedes pegar la contraseña con los espacios que muestra Google: Nexora los quita. `EMAIL_FROM_ADDRESS` debe ser la misma cuenta; si no, Gmail la reemplaza.

Una cuenta personal de Gmail permite alrededor de 500 destinatarios al día, suficiente para una instalación pequeña.

> El archivo `.env` está en `.gitignore`. Nunca subas credenciales al repositorio.

---

## Uso paso a paso

Todos los pasos se pueden hacer desde `/docs`.

**1. Agrega un medio con sus feeds.**

```http
POST /sources
```

```json
{
  "name": "El Tiempo",
  "type": "rss",
  "feeds": [
    {
      "url": "https://www.eltiempo.com/rss/deportes.xml",
      "section": "Deportes"
    },
    {
      "url": "https://www.eltiempo.com/rss/economia.xml",
      "section": "Economía"
    }
  ]
}
```

Con `POST /sources/{id}/preview` ves qué titulares se aceptarían y cuáles se descartarían, sin guardar nada.

**2. Recolecta los titulares de la edición actual.**

```http
POST /scraping/collect
GET  /articles
```

**3. Crea un suscriptor.**

```http
POST /users
```

```json
{
  "name": "Ana",
  "email": "ana@example.com",
  "role": "subscriber",
  "subscription": {
    "keywords": ["inteligencia artificial", "fútbol"],
    "exact_keywords": ["Atlético Nacional"],
    "threshold": 70,
    "mode": "semantic"
  }
}
```

**4. Prueba una palabra clave antes de usarla** (opcional).

```http
POST /matching/test
```

```json
{ "keyword": "economía", "limit": 20 }
```

**5. Calcula las coincidencias.**

```http
POST /matching/run
GET  /matching/matches?user_id={id}
```

Cada coincidencia indica si fue un tema o un nombre exacto, si hubo mención literal y su score semántico.

**6. Revisa y envía el correo.**

```http
GET  /deliveries/preview?user_id={id}        # Ábrelo en el navegador
POST /deliveries/test                        # { "to": "tu-correo@gmail.com" }
POST /deliveries/send
GET  /deliveries
```

> **Ojo con la hora:** desde las 19:00 la "edición actual" pasa a ser la del día siguiente, que todavía está vacía. Si pruebas de noche, envía `edition=AAAA-MM-DD` de forma explícita.

---

## Referencia de la API

La referencia completa, con esquemas y ejemplos, está en `/docs`.

### Sistema

| Método | Ruta      | Descripción                                  |
| ------ | --------- | -------------------------------------------- |
| `GET`  | `/health` | Estado, versión, entorno y hora del servidor |

### Fuentes

| Método                     | Ruta                                | Descripción                                         |
| -------------------------- | ----------------------------------- | --------------------------------------------------- |
| `GET` / `POST`             | `/sources`                          | Listar y crear medios                               |
| `GET` / `PATCH` / `DELETE` | `/sources/{id}`                     | Consultar, editar y eliminar un medio               |
| —                          | `/sources/{id}/enable` · `/disable` | Habilitar o pausar un medio                         |
| —                          | `/sources/{id}/feeds…`              | Agregar, editar, eliminar, habilitar y pausar feeds |
| `POST`                     | `/sources/{id}/preview`             | Vista previa de los feeds sin guardar nada          |

### Recolección y titulares

| Método | Ruta                 | Descripción                                               |
| ------ | -------------------- | --------------------------------------------------------- |
| `POST` | `/scraping/collect`  | Recolecta la edición actual (409 si ya hay una en curso)  |
| `GET`  | `/scraping/runs`     | Historial de recolecciones                                |
| `GET`  | `/articles?edition=` | Titulares de una edición, del más reciente al más antiguo |

### Usuarios

| Método                     | Ruta                              | Descripción                                |
| -------------------------- | --------------------------------- | ------------------------------------------ |
| `GET` / `POST`             | `/users`                          | Listar y crear usuarios                    |
| `GET` / `PATCH` / `DELETE` | `/users/{id}`                     | Consultar, editar y eliminar               |
| —                          | `/users/{id}/enable` · `/disable` | Activar o pausar                           |
| `PUT` / `PATCH` / `DELETE` | `/users/{id}/subscription`        | Definir, ajustar o quitar la suscripción   |
| `POST`                     | `/users/{id}/promote` · `/demote` | Convertir en administrador o en suscriptor |
| `POST`                     | `/users/{id}/password`            | Cambiar la contraseña de un administrador  |

Siempre queda al menos un administrador activo: no se puede eliminar, pausar ni degradar al último.

### Coincidencias

| Método | Ruta                                  | Descripción                                                        |
| ------ | ------------------------------------- | ------------------------------------------------------------------ |
| `POST` | `/matching/test`                      | Compara una palabra clave con la edición, sin guardar              |
| `POST` | `/matching/run?edition=`              | Calcula scores y coincidencias (409 si ya hay un cálculo en curso) |
| `GET`  | `/matching/matches?edition=&user_id=` | Coincidencias con los datos del titular                            |

### Correo

| Método | Ruta                                          | Descripción                                                         |
| ------ | --------------------------------------------- | ------------------------------------------------------------------- |
| `GET`  | `/deliveries/preview?user_id=&edition=&text=` | El correo tal como se enviaría (HTML o texto)                       |
| `POST` | `/deliveries/test`                            | Correo de prueba; con `user_id` envía el correo real de ese usuario |
| `POST` | `/deliveries/send?edition=&force=`            | Envía el correo de la edición a todos los suscriptores              |
| `GET`  | `/deliveries?edition=`                        | Registro de envíos (`sent`, `failed` o `skipped`)                   |

Reglas del envío:

- No se envía dos veces el mismo correo de una edición, salvo con `force=true`.
- Si un envío falla, los demás continúan y el siguiente envío lo reintenta.
- Los administradores también reciben el correo si tienen una suscripción.
- Los titulares se escapan en el HTML y solo se enlazan URLs `http(s)`.

### Errores

| Código | Cuándo                                                                                             |
| ------ | -------------------------------------------------------------------------------------------------- |
| `404`  | El recurso no existe                                                                               |
| `409`  | Conflicto: duplicado, operación en curso o regla de negocio (por ejemplo, el último administrador) |
| `422`  | Datos inválidos                                                                                    |
| `500`  | Archivo de datos corrupto                                                                          |
| `502`  | El servidor de correo rechazó el envío                                                             |

---

## Pruebas y calidad

```bash
uv run ruff format .        # Formato
uv run ruff check .         # Estilo y errores comunes
uv run pytest               # Pruebas
```

- **Más de 190 pruebas** unitarias y de integración.
- **Sin red:** los lectores de feeds, el modelo de embeddings y el servidor de correo se reemplazan por versiones falsas, y cada prueba usa su propio almacenamiento temporal.
- La prueba con el modelo real se omite por defecto porque descarga el modelo:

  ```bash
  NEXORA_RUN_MODEL_TESTS=1 uv run pytest tests/integration/test_embeddings_real.py
  ```

Antes de cada commit se ejecutan los tres comandos.

---

## Decisiones de diseño

| Decisión                              | Motivo                                                                                                                                                                    |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Ediciones sin histórico**           | El producto es un resumen diario, no un archivo. Mantiene los datos pequeños y la privacidad simple                                                                       |
| **RSS antes que scraping HTML**       | Los feeds son estables, livianos y respetuosos con los medios. El scraping HTML (Playwright) queda para medios sin RSS y para descargar la noticia completa en el modo IA |
| **Embeddings locales con FastEmbed**  | Sin costo por consulta, sin enviar datos a terceros y sin PyTorch: la imagen de Docker queda liviana                                                                      |
| **Score calibrado por modelo**        | Un porcentaje que significa lo mismo sin importar el modelo, y umbrales que el usuario puede entender                                                                     |
| **Temas y nombres exactos separados** | Los nombres propios formados por palabras comunes generan falsos positivos en la búsqueda semántica                                                                       |
| **Un solo modelo `users` con `role`** | Un administrador también puede recibir el correo; dos tablas duplicarían datos                                                                                            |
| **Argon2id para contraseñas**         | Algoritmo recomendado actualmente para el almacenamiento de contraseñas                                                                                                   |
| **JSON en lugar de base de datos**    | Instalación de un solo comando para pocos usuarios. Todo pasa por `BaseStorage`, así que se puede migrar                                                                  |
| **Correo en HTML y texto**            | Se lee bien en cualquier cliente y reduce la probabilidad de caer en spam                                                                                                 |
| **SMTP estándar**                     | Funciona con Gmail, Outlook o un servidor propio, sin SDKs de proveedores                                                                                                 |

---

## Limitaciones conocidas

- Los feeds de algunos medios solo publican los últimos 10 titulares por sección; si se recolecta pocas veces al día, se pueden perder noticias.
- Los titulares muy cortos pueden obtener similitudes moderadas con casi cualquier tema.
- El correo aún no tiene enlace para darse de baja: el suscriptor le pide al administrador que pause su suscripción.
- La API aún no tiene autenticación (llega en la etapa 9): **no la expongas a internet** todavía.
- El modo IA todavía no está disponible: sus suscriptores se omiten en el envío.

---

## Hoja de ruta

- **Etapa 8:** recolecciones programadas durante el día y proceso de las 19:00 (recolección final, matching, correo y limpieza), con registro de cada ejecución.
- **Etapa 9:** inicio de sesión de administradores y protección de los endpoints.
- **Etapa 10:** modo IA con Ollama, OpenAI o Claude: descarga de la noticia completa, score con IA y resúmenes por palabra clave.
- **Etapa 11:** frontend, imágenes de Docker, CI en GitHub Actions.
- **Después:** fuentes HTML con Playwright para medios sin RSS.

---

## Capturas

<!-- Guarda las imágenes en backend/docs/images/ con estos nombres. -->

| Documentación interactiva                     | Correo diario                                            |
| --------------------------------------------- | -------------------------------------------------------- |
| ![Swagger de Nexora](docs/images/swagger.png) | ![Correo diario en Gmail](docs/images/correo-diario.png) |

| Prueba de palabra clave                                       | Vista previa del correo                                  |
| ------------------------------------------------------------- | -------------------------------------------------------- |
| ![Resultado de /matching/test](docs/images/matching-test.png) | ![Vista previa en el navegador](docs/images/preview.png) |

---

## Licencia

Distribuido bajo la licencia [GNU AGPL-3.0](../LICENSE). Puedes usar, estudiar, modificar y redistribuir Nexora, y si lo ofreces como servicio en red debes publicar el código de tus cambios bajo la misma licencia.

Este repositorio no acepta contribuciones externas; consulta [CONTRIBUTING.md](../CONTRIBUTING.md).
