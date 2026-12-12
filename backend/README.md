# Nexora · Backend

> API y worker de Nexora: recopila noticias de distintos medios, las compara con los intereses de cada usuario y le envía cada día un correo con lo que le importa.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![uv](https://img.shields.io/badge/uv-gestor%20de%20paquetes-DE5FE9)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Licencia](https://img.shields.io/badge/licencia-AGPL--3.0-blue)

Nexora **Community Edition** es gratuita, multiusuario y autoalojable. Este directorio contiene el backend, que corre como dos procesos con el mismo código:

- **API** (FastAPI): administración de medios, usuarios y suscripciones, y operaciones manuales.
- **Worker** (APScheduler): recolecciones durante el día, procesamiento a la hora de cierre, reintentos de correo y recuperación.

La idea central es que el proyecto **funcione sin depender de APIs externas de pago**: los titulares se leen de los feeds RSS de cada medio, la similitud semántica se calcula con un modelo de embeddings que corre en el propio servidor y el correo sale por cualquier servidor SMTP.

---

## Contenido

- [Estado del proyecto](#estado-del-proyecto)
- [Cómo funciona](#cómo-funciona)
- [Modo semántico](#modo-semántico)
- [Procesamiento automático](#procesamiento-automático)
- [Autenticación](#autenticación)
- [Arquitectura](#arquitectura)
- [Ejecución con Docker](#ejecución-con-docker)
- [Ejecución local](#ejecución-local)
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

| Etapa | Descripción                                                                 | Estado |
| ----- | --------------------------------------------------------------------------- | ------ |
| 1     | Base del proyecto: configuración, `/health`, estructura                     | ✅     |
| 2     | Persistencia en JSON con escritura atómica y bloqueos                       | ✅     |
| 3     | Fuentes (medios) y sus feeds RSS                                            | ✅     |
| 4     | Recolección de titulares por edición y vista previa de feeds                | ✅     |
| 5     | Usuarios, roles, suscripciones y administrador inicial                      | ✅     |
| 6     | Modo semántico: embeddings locales, calibración y palabras exactas          | ✅     |
| 7     | Correo diario: SMTP, plantilla HTML, vista previa y envíos de prueba        | ✅     |
| 8     | Worker: recolecciones programadas, procesamiento, reintentos y recuperación | ✅     |
| —     | Docker y Docker Compose                                                     | ✅     |
| 9     | Autenticación de administradores con JWT                                    | ✅     |
| 10    | Modo IA (Ollama, OpenAI o Claude) con la noticia completa y resúmenes       | ⏳     |
| 11    | Frontend y CI en GitHub Actions                                             | ⏳     |

---

## Cómo funciona

Nexora no guarda un histórico de noticias: trabaja por **ediciones**. Una edición reúne los titulares publicados entre las **19:00 del día anterior y las 18:59:59 del día**, en la zona horaria de la instalación (`America/Bogota` por defecto), y se identifica por su fecha de cierre.

```mermaid
flowchart LR
    A[Feeds RSS<br/>de cada medio] -->|1, 7 y 13 h| B[Recolección]
    B --> C[(Titulares de<br/>la edición)]
    C -->|19:00| D[Recolección final]
    D --> E[Matching<br/>por usuario]
    E --> F[Correo diario]
    F --> G[Limpieza<br/>de la edición]
```

1. **Recolección.** Se leen los feeds de los medios habilitados. Cada titular se normaliza (URL sin parámetros de rastreo como `utm_*` o `fbclid`), se descarta si no tiene fecha o si cae fuera de la ventana de la edición, y se unen los duplicados.
2. **Matching.** Cada titular se compara con las palabras clave de cada suscriptor y se calcula un score de 0 a 100.
3. **Correo.** Cada suscriptor recibe un correo con sus noticias agrupadas por palabra clave. Las palabras sin resultados aparecen con "Sin noticias hoy", así el usuario sabe que el sistema sí revisó.
4. **Limpieza.** Los titulares, scores y coincidencias de la edición se borran **solo cuando el procesamiento termina**. El registro de envíos y de procesamientos se conserva durante unos días.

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

## Procesamiento automático

El **worker** es un proceso aparte de la API que ejecuta las tareas a su hora:

| Tarea         | Cuándo                                      | Qué hace                                                                 |
| ------------- | ------------------------------------------- | ------------------------------------------------------------------------ |
| Recolección   | `COLLECTION_CRON` (por defecto 1, 7 y 13 h) | Recolecta la edición en curso                                            |
| Procesamiento | `PROCESSING_HOUR` (por defecto 19 h)        | Recolección final → matching → correo → limpieza de la edición que cerró |
| Reintentos    | Cada 5 minutos revisa si hay uno vencido    | Reenvía solo los correos que fallaron                                    |

### Estados de un procesamiento

```text
running ──► completed                      Correos enviados y edición limpiada
   │
   ├──► retrying ──► completed             Algunos correos fallaron; un reintento los envió
   │        │
   │        └──► completed_with_errors     Se agotaron los reintentos: se limpia de todas formas
   │
   └──► failed                             Falló un paso: no se envía ni se limpia
```

- **Si un paso falla**, los siguientes no se ejecutan y los datos de la edición se conservan.
- **Si algunos correos fallan**, la edición no se limpia: se reintenta cada `DELIVERY_RETRY_INTERVAL_MINUTES`, hasta `DELIVERY_MAX_RETRIES` veces.
- **Si todos los feeds fallan en la recolección final** (por ejemplo, sin internet), se procesa con lo recolectado durante el día.
- **Recuperación:** al arrancar, el worker revisa la última edición cerrada. Si quedó pendiente (el servidor estaba apagado a las 19:00) o fallida, la procesa en ese momento. Nunca procesa ediciones más antiguas.
- **Retención:** los registros de procesamientos y de envíos se borran después de `PROCESSING_RUNS_RETENTION_DAYS` y `DELIVERIES_RETENTION_DAYS` días.

### Una tarea a la vez

La API, el worker y un cron externo pueden querer ejecutar la misma tarea al mismo tiempo. Cada tarea (recolección, matching, envío y procesamiento) toma un **bloqueo en archivo** dentro de `DATA/.locks/tasks/`. Si ya hay una en curso, la otra no se ejecuta y la API responde `409`. Si un proceso muere, el sistema operativo libera su bloqueo.

### Dos formas de ejecutar el worker

**Programador integrado** (recomendado; es lo que usa Docker Compose):

```bash
uv run nexora-worker run
```

**Comandos sueltos**, para usar el `crontab` del servidor o un CronJob de Kubernetes:

```bash
uv run nexora-worker collect    # Recolecta la edición en curso
uv run nexora-worker process    # Procesa la edición que cerró (o la recupera)
uv run nexora-worker retry      # Reintenta los correos fallidos pendientes
```

```cron
0 1,7,13 * * *  cd /opt/nexora/backend && uv run nexora-worker collect
0 19 * * *      cd /opt/nexora/backend && uv run nexora-worker process
*/30 * * * *    cd /opt/nexora/backend && uv run nexora-worker retry
```

Cada comando termina con código `0` si salió bien y `1` si falló.

---

## Autenticación

Solo los **administradores** inician sesión; los suscriptores nunca entran, solo reciben correos. Todos los endpoints exigen un administrador con sesión, salvo `GET /health` (lo usa el healthcheck de Docker) y `POST /auth/login`.

### Cómo iniciar sesión

- **En `/docs`:** botón **Authorize** → escribe tu correo en `username` y tu contraseña → **Authorize**. Desde ahí todas las peticiones de Swagger llevan el token.
- **Desde código o `curl`:**

  ```bash
  curl -X POST http://localhost:1930/auth/login \
    -d "username=admin@example.com" -d "password=tu-contraseña"
  # → {"access_token": "eyJ...", "token_type": "bearer", "expires_in": 3600}

  curl http://localhost:1930/users -H "Authorization: Bearer eyJ..."
  ```

El login usa el formulario estándar de OAuth2 (`application/x-www-form-urlencoded`), por eso el correo va en el campo `username`.

### Tokens

- **JWT firmado con `HS256`**, válido por `JWT_EXPIRE_MINUTES` (60 por defecto). Lleva el id del administrador (`sub`), la versión de sus credenciales (`ver`), la emisión y la expiración. Pasado ese tiempo se vuelve a iniciar sesión.
- **Clave de firma:** la de `JWT_SECRET_KEY` si está definida. Si no, Nexora genera una aleatoria la primera vez y la guarda en `DATA/.secrets/jwt.key`, con permisos solo para su usuario; así las sesiones sobreviven a los reinicios.

### Revocación

Un JWT normalmente sigue siendo válido hasta que expira. Nexora lo evita así:

- En cada petición se carga al administrador del token: si fue **pausado, eliminado o convertido en suscriptor**, el token deja de servir al instante.
- Cada usuario tiene una versión de credenciales (`token_version`). **Cambiar la contraseña** o **cerrar sesión** la incrementa, y todos los tokens anteriores de ese administrador quedan inválidos.

`POST /auth/logout` cierra, por lo tanto, todas las sesiones de ese administrador. `POST /auth/me/password` cambia tu contraseña (pide la actual) y devuelve un token nuevo para que sigas trabajando.

### Protección del login

- Un correo inexistente, una contraseña incorrecta o un suscriptor reciben **el mismo mensaje**: "Correo o contraseña incorrectos". Si el correo no existe, la contraseña igual se verifica contra un hash de relleno, así que el tiempo de respuesta tampoco revela qué correos están registrados.
- Tras `LOGIN_MAX_ATTEMPTS` intentos fallidos (5 por defecto), ese correo queda bloqueado `LOGIN_LOCKOUT_MINUTES` minutos (15 por defecto) y la API responde `429` con la cabecera `Retry-After`. El contador vive en memoria: se reinicia si la API se reinicia.

---

## Arquitectura

### Stack

| Componente                 | Herramienta                                      |
| -------------------------- | ------------------------------------------------ |
| Lenguaje                   | Python 3.13                                      |
| Gestor de paquetes y build | [uv](https://docs.astral.sh/uv/) con `uv_build`  |
| API                        | FastAPI + Uvicorn                                |
| Tareas programadas         | APScheduler 3                                    |
| Validación y configuración | Pydantic v2 + pydantic-settings                  |
| Cliente HTTP               | httpx2 (asíncrono)                               |
| Lectura de feeds           | feedparser                                       |
| Embeddings                 | FastEmbed (ONNX) + NumPy                         |
| Contraseñas                | Argon2id (argon2-cffi)                           |
| Autenticación              | JWT (PyJWT) con el flujo de contraseña de OAuth2 |
| Plantillas de correo       | Jinja2                                           |
| Correo                     | `smtplib` de la librería estándar                |
| Bloqueos entre procesos    | filelock                                         |
| Contenedores               | Docker + Docker Compose                          |
| Pruebas y estilo           | pytest + Ruff                                    |

### Organización por funcionalidades

Cada módulo de negocio tiene las mismas piezas: `models` (entidad almacenada), `schemas` (entrada y salida de la API), `repository` (persistencia), `service` (reglas de negocio), `dependencies` (inyección de FastAPI) y `router` (endpoints).

```text
backend/
├── Dockerfile
├── pyproject.toml
├── .env.example
├── DATA/                          # Datos en JSON (no se versionan)
├── src/nexora/
│   ├── main.py                    # API: aplicación FastAPI y registro de routers
│   ├── core/                      # Configuración, ediciones, errores, bloqueos, seguridad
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
│   │   ├── deliveries/            # Correo diario (plantillas en templates/)
│   │   ├── processing/            # Procesamiento de ediciones, reintentos y horarios
│   │   └── auth/                  # Login, tokens JWT, sesión actual y bloqueo de intentos
│   └── workers/                   # Worker: programador, tareas y CLI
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

## Ejecución con Docker

Es la forma recomendada. El `docker-compose.yml` está en la **raíz del repositorio** y levanta dos contenedores de la misma imagen:

| Servicio | Comando             | Puerto |
| -------- | ------------------- | ------ |
| `api`    | `nexora`            | `1930` |
| `worker` | `nexora-worker run` | —      |

```bash
cd nexora
cp backend/.env.example backend/.env    # y edítalo
docker compose up -d --build
```

- API: <http://localhost:1930/docs>
- Estado: `docker compose ps` (la API debe aparecer `healthy`)
- Registros del worker: `docker compose logs -f worker`
- Detener: `docker compose down`

Detalles:

- **Imagen en dos etapas:** uv instala las dependencias exactas de `uv.lock` y la imagen final solo lleva el entorno instalado y el código. Corre con un usuario sin privilegios.
- **Volúmenes:** `nexora-data` guarda los JSON y `nexora-models` guarda el modelo de embeddings. Sobreviven a `docker compose down`; solo se borran con `docker compose down -v`.
- **Configuración:** los contenedores leen `backend/.env`. Compose fija dentro del contenedor `APP_ENV=production`, `APP_HOST=0.0.0.0`, `APP_PORT=1930` y las rutas de datos y del modelo.
- **Arranque ordenado:** el worker espera a que la API esté sana, porque la API crea los archivos de datos y el administrador inicial.
- **Primer matching:** descarga el modelo (~1 GB) al volumen y tarda unos minutos; después queda guardado.

Para pasar datos de una instalación local a Docker:

```bash
docker compose cp backend/DATA/. api:/app/DATA/
# docker cp deja los archivos a nombre de root: se devuelven al usuario del contenedor
# y se quitan los bloqueos copiados (se crean de nuevo solos).
docker compose run --rm --no-deps --user root api \
  sh -c "rm -rf /app/DATA/.locks && chown -R nexora:nexora /app/DATA"
docker compose restart
```

> El puerto 1930 queda abierto a tu red y la API exige iniciar sesión. Para exponerla a internet, ponla detrás de un proxy inverso con HTTPS (Caddy, Nginx o Traefik): sin HTTPS, la contraseña y el token viajan sin cifrar.

---

## Ejecución local

Para desarrollar. Requisitos: [uv](https://docs.astral.sh/uv/getting-started/installation/), que instala Python 3.13 si no lo tienes.

```bash
cd nexora/backend
uv sync                       # Crea el entorno e instala las dependencias
cp .env.example .env          # Ajusta los valores (ver Configuración)

uv run nexora                 # Terminal 1: la API
uv run nexora-worker run      # Terminal 2: el worker (opcional)
```

- API: <http://127.0.0.1:8000> (puerto de `APP_PORT`)
- Documentación interactiva: <http://127.0.0.1:8000/docs>

En desarrollo (`APP_ENV=development`) la API se recarga sola al guardar cambios.

Al arrancar por primera vez, Nexora crea los archivos de `DATA/` y, si no existe ningún administrador, crea uno con los datos de `INITIAL_ADMIN_*`.

---

## Configuración

Todo se configura con variables de entorno o con el archivo `backend/.env`. Una variable desconocida o un valor inválido detienen el arranque con un mensaje claro.

### Aplicación y ediciones

| Variable                | Por defecto          | Descripción                                               |
| ----------------------- | -------------------- | --------------------------------------------------------- |
| `APP_ENV`               | `development`        | `development`, `production` o `test`                      |
| `APP_HOST` / `APP_PORT` | `127.0.0.1` / `8000` | Dirección de la API (en Docker: `0.0.0.0` / `1930`)       |
| `APP_TIMEZONE`          | `America/Bogota`     | Zona horaria de las ediciones, los horarios y los correos |
| `DATA_DIR`              | `DATA`               | Carpeta de datos (relativa a `backend/`)                  |
| `PROCESSING_HOUR`       | `19`                 | Hora de cierre de la edición y del procesamiento          |

### Procesamiento automático

| Variable                          | Por defecto      | Descripción                                                       |
| --------------------------------- | ---------------- | ----------------------------------------------------------------- |
| `COLLECTION_CRON`                 | `0 1,7,13 * * *` | Recolecciones durante el día, en formato cron y en `APP_TIMEZONE` |
| `DELIVERY_RETRY_INTERVAL_MINUTES` | `30`             | Minutos entre reintentos de correos fallidos                      |
| `DELIVERY_MAX_RETRIES`            | `3`              | Reintentos antes de terminar como `completed_with_errors`         |
| `PROCESSING_RUNS_RETENTION_DAYS`  | `30`             | Días que se conserva el registro de procesamientos                |
| `DELIVERIES_RETENTION_DAYS`       | `30`             | Días que se conserva el registro de envíos                        |

En `COLLECTION_CRON`, para el día de la semana usa nombres (`mon-fri`): los números no siguen la convención de cron.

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

### Autenticación

| Variable                | Por defecto | Descripción                                                                                                  |
| ----------------------- | ----------- | ------------------------------------------------------------------------------------------------------------ |
| `JWT_SECRET_KEY`        | —           | Clave para firmar los tokens (mínimo 32 caracteres). Vacía: se genera y se guarda en `DATA/.secrets/jwt.key` |
| `JWT_EXPIRE_MINUTES`    | `60`        | Duración de una sesión                                                                                       |
| `LOGIN_MAX_ATTEMPTS`    | `5`         | Intentos fallidos antes de bloquear el correo                                                                |
| `LOGIN_LOCKOUT_MINUTES` | `15`        | Minutos de bloqueo                                                                                           |

Para definir tu propia clave: `openssl rand -hex 32`. Si la cambias, todas las sesiones abiertas se cierran.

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

> El archivo `.env` está en `.gitignore` y en `.dockerignore`. Nunca subas credenciales al repositorio ni a una imagen.

---

## Uso paso a paso

Todos los pasos se pueden hacer desde `/docs`. Con el worker corriendo, los pasos 2, 5 y 6 ocurren solos; aquí se muestran para hacerlos a mano.

**0. Inicia sesión** con el administrador inicial: botón **Authorize** en `/docs` (ver [Autenticación](#autenticación)).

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

**5. Calcula las coincidencias y revisa el correo.**

```http
POST /matching/run
GET  /matching/matches?user_id={id}
GET  /deliveries/preview?user_id={id}        # Desde /docs: la respuesta muestra el HTML
POST /deliveries/test                        # { "to": "tu-correo@gmail.com" }
```

**6. Procesa la edición completa.**

```http
POST /processing/run?edition=AAAA-MM-DD&dry_run=true
GET  /processing/runs
```

Con `dry_run=true` es un **ensayo**: recolecta y calcula las coincidencias, arma cada correo y cuenta cuántos se enviarían, pero no envía ni registra nada y conserva los datos. Así puedes probar a cualquier hora sin afectar el correo real de las 19:00. Para ver el correo en tu bandeja usa `POST /deliveries/test`.

Sin `dry_run`, el procesamiento es real: envía los correos y limpia la edición. Los correos ya enviados de una edición no se repiten.

> **Ojo con la hora:** desde las 19:00 la "edición actual" pasa a ser la del día siguiente, que todavía está vacía. Si pruebas de noche, envía `edition=AAAA-MM-DD` de forma explícita.

---

## Referencia de la API

La referencia completa, con esquemas y ejemplos, está en `/docs`. Todos los endpoints exigen la cabecera `Authorization: Bearer <token>`, salvo `/health` y `/auth/login`.

### Autenticación

| Método | Ruta                | Descripción                                                     |
| ------ | ------------------- | --------------------------------------------------------------- |
| `POST` | `/auth/login`       | Correo (`username`) y contraseña → token JWT. Público           |
| `POST` | `/auth/logout`      | Cierra todas las sesiones del administrador                     |
| `GET`  | `/auth/me`          | El administrador de la sesión                                   |
| `POST` | `/auth/me/password` | Cambia tu contraseña (pide la actual) y devuelve un token nuevo |

### Sistema

| Método | Ruta      | Descripción                                           |
| ------ | --------- | ----------------------------------------------------- |
| `GET`  | `/health` | Estado, versión, entorno y hora del servidor. Público |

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

### Procesamiento

| Método | Ruta                                | Descripción                                                                                                                   |
| ------ | ----------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `POST` | `/processing/run?edition=&dry_run=` | Procesa una edición a mano (por defecto, la última cerrada). Con `dry_run=true` es un ensayo: no envía correos ni borra datos |
| `GET`  | `/processing/runs?edition=&limit=`  | Historial de procesamientos con el detalle de cada paso                                                                       |
| `GET`  | `/processing/schedule`              | Próximas recolecciones, próximo procesamiento y reintentos pendientes                                                         |

### Errores

| Código | Cuándo                                                                                         |
| ------ | ---------------------------------------------------------------------------------------------- |
| `401`  | Falta el token, no es válido, expiró o fue revocado; o correo y contraseña incorrectos         |
| `404`  | El recurso no existe                                                                           |
| `409`  | Conflicto: duplicado, tarea en curso o regla de negocio (por ejemplo, el último administrador) |
| `422`  | Datos inválidos                                                                                |
| `429`  | Demasiados intentos de inicio de sesión fallidos (ver `Retry-After`)                           |
| `500`  | Archivo de datos corrupto                                                                      |
| `502`  | El servidor de correo rechazó el envío                                                         |

---

## Pruebas y calidad

```bash
uv run ruff format .        # Formato
uv run ruff check .         # Estilo y errores comunes
uv run pytest               # Pruebas
```

- **Más de 230 pruebas** unitarias y de integración.
- **Sin red:** los lectores de feeds, el modelo de embeddings y el servidor de correo se reemplazan por versiones falsas, y cada prueba usa su propio almacenamiento temporal.
- **Sin esperar al reloj:** los horarios del worker, los reintentos y la recuperación se prueban calculando las próximas ejecuciones y llamando al servicio directamente.
- La prueba con el modelo real se omite por defecto porque descarga el modelo:

  ```bash
  NEXORA_RUN_MODEL_TESTS=1 uv run pytest tests/integration/test_embeddings_real.py
  ```

Antes de cada commit se ejecutan los tres comandos.

---

## Decisiones de diseño

| Decisión                               | Motivo                                                                                                                                                          |
| -------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Ediciones sin histórico**            | El producto es un resumen diario, no un archivo. Mantiene los datos pequeños y la privacidad simple                                                             |
| **RSS antes que scraping HTML**        | Los feeds son estables, livianos y respetuosos con los medios. El scraping HTML (Playwright) queda para medios sin RSS y para la noticia completa en el modo IA |
| **Embeddings locales con FastEmbed**   | Sin costo por consulta, sin enviar datos a terceros y sin PyTorch: la imagen de Docker queda liviana                                                            |
| **Score calibrado por modelo**         | Un porcentaje que significa lo mismo sin importar el modelo, y umbrales que el usuario puede entender                                                           |
| **Temas y nombres exactos separados**  | Los nombres propios formados por palabras comunes generan falsos positivos en la búsqueda semántica                                                             |
| **Worker separado de la API**          | La API solo atiende peticiones y el worker solo ejecuta tareas. Un reinicio de la API no interrumpe el procesamiento                                            |
| **Bloqueos en archivo por tarea**      | API, worker y cron comparten los datos: ninguna tarea se ejecuta dos veces a la vez, venga de donde venga                                                       |
| **APScheduler 3 y comandos para cron** | El programador integrado es lo más simple; los comandos sueltos permiten usar el cron del sistema o de Kubernetes                                               |
| **Reintentos antes de limpiar**        | Si la edición se limpiara con correos fallidos, ya no se podrían reenviar                                                                                       |
| **Un solo modelo `users` con `role`**  | Un administrador también puede recibir el correo; dos tablas duplicarían datos                                                                                  |
| **JWT con versión de credenciales**    | Tokens sin estado en el servidor, pero revocables: cada petición comprueba que el administrador siga activo y que la versión del token coincida                 |
| **Clave de firma autogenerada**        | Quien instala no tiene que inventar una clave; quien quiera controlarla la define en el `.env`                                                                  |
| **Argon2id para contraseñas**          | Algoritmo recomendado actualmente para el almacenamiento de contraseñas                                                                                         |
| **JSON en lugar de base de datos**     | Instalación de un solo comando para pocos usuarios. Todo pasa por `BaseStorage`, así que se puede migrar                                                        |
| **Correo en HTML y texto**             | Se lee bien en cualquier cliente y reduce la probabilidad de caer en spam                                                                                       |
| **SMTP estándar**                      | Funciona con Gmail, Outlook o un servidor propio, sin SDKs de proveedores                                                                                       |
| **Modelo descargado en el primer uso** | La imagen de Docker queda liviana y cambiar de modelo no exige reconstruirla                                                                                    |

---

## Limitaciones conocidas

- La API no sirve HTTPS por sí misma: para exponerla a internet usa un proxy inverso con HTTPS.
- No hay refresh token: pasada la hora de sesión se vuelve a iniciar sesión.
- `/deliveries/preview` exige el token, así que no se puede abrir como un enlace normal del navegador; se ve desde `/docs`.
- Los feeds de algunos medios solo publican los últimos 10 titulares por sección; con pocas recolecciones al día se pueden perder noticias.
- Los titulares muy cortos pueden obtener similitudes moderadas con casi cualquier tema.
- El correo aún no tiene enlace para darse de baja: el suscriptor le pide al administrador que pause su suscripción.
- El modo IA todavía no está disponible: sus suscriptores se omiten en el envío.
- La recuperación procesa solo la última edición cerrada. Si el servidor estuvo apagado más de un día, las ediciones anteriores se pierden.

---

## Hoja de ruta

- **Etapa 10:** modo IA con Ollama, OpenAI o Claude: descarga de la noticia completa, score con IA y resúmenes por palabra clave.
- **Etapa 11:** frontend (panel de administración) y CI en GitHub Actions.
- **Después:** fuentes HTML con Playwright para medios sin RSS.

---

## Capturas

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
