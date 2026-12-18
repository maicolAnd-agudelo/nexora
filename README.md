# Nexora

> Tus noticias del día, filtradas por lo que te importa, resumidas con IA local y entregadas en tu correo. Autoalojable, multiusuario y sin APIs de pago.

[![CI](https://github.com/maicolAnd-agudelo/nexora/actions/workflows/ci.yml/badge.svg)](https://github.com/maicolAnd-agudelo/nexora/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Licencia](https://img.shields.io/badge/licencia-AGPL--3.0-blue)

**Nexora Community Edition** recopila durante el día los titulares de los medios que configures, los compara con las palabras clave de cada usuario y, a las 7 de la noche, le envía a cada uno un correo con las noticias que le interesan.

- **Sin APIs de pago:** los titulares se leen de los feeds RSS de cada medio y la comparación por significado usa un modelo de embeddings que corre en tu propio servidor.
- **Modo IA local:** con [Ollama](https://ollama.com), un modelo de lenguaje en tu red califica los titulares y escribe un resumen de las noticias de cada tema. Si la IA falla, el correo sale igual con el modo semántico y los administradores reciben una alerta.
- **Multiusuario:** cada suscriptor tiene sus temas, sus nombres exactos (equipos, personas, empresas) y su nivel de exigencia.
- **Panel web:** usuarios, fuentes, procesamiento, correo e IA se administran desde el navegador, con herramientas para probar cada ajuste antes de guardarlo.
- **Autoalojable:** un `docker compose up` y queda funcionando, con tus datos en tu servidor.
- **Automático:** recolecta varias veces al día, procesa a la hora de cierre, reintenta los correos que fallan y se recupera si el servidor estuvo apagado.

---

## Capturas

| Inicio | Editor de suscripción |
|---|---|
| ![Inicio: cifras del día, último procesamiento con sus pasos, próximas tareas y estado de Ollama](docs/capturas/inicio.png) | ![Detalle de un usuario: temas, nombres exactos, modo y umbral](docs/capturas/usuario.png) |

| Edición del día | Laboratorio |
|---|---|
| ![Titulares del día agrupados por sección, en estilo de periódico](docs/capturas/edicion.png) | ![Coincidencias de un suscriptor por palabra clave](docs/capturas/laboratorio.png) |

Las capturas usan datos de ejemplo.

---

## Arquitectura

```mermaid
flowchart LR
    U[Navegador] -->|:5890| F[Frontend<br/>Next.js BFF]
    F -->|red interna<br/>JWT en cookie httpOnly| A[API<br/>FastAPI]
    W[Worker<br/>APScheduler] --> D
    A --> D[(DATA/<br/>JSON)]
    W -->|RSS| M[Medios]
    W -->|opcional| O[Ollama]
    W -->|SMTP| C[Correo diario]
```

- **Frontend:** panel en Next.js que actúa como intermediario (BFF). El navegador solo habla con él; el token de la API vive en una cookie `httpOnly` y la API nunca queda expuesta a la red.
- **API:** FastAPI con autenticación JWT. Expone usuarios, fuentes, procesamiento, correo e IA.
- **Worker:** recolecta a las 1, 7 y 13 h, procesa a las 19:00, reintenta los envíos y se recupera de apagones.
- **Datos:** archivos JSON en `backend/DATA`, con escritura atómica y bloqueos. Fáciles de respaldar.

---

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| [`backend/`](backend/README.md) | API (FastAPI) y worker de tareas programadas |
| [`frontend/`](frontend/README.md) | Panel de administración (Next.js) |
| `docker-compose.yml` | Levanta la API, el worker y el panel |
| `.github/workflows/ci.yml` | Lint, pruebas y build en cada push |

La documentación técnica está en el [README del backend](backend/README.md) y en el [README del frontend](frontend/README.md).

---

## Inicio rápido con Docker

Requisitos: [Docker](https://docs.docker.com/get-docker/) con Docker Compose.

```bash
git clone https://github.com/maicolAnd-agudelo/nexora.git
cd nexora

cp backend/.env.example backend/.env
# Edita backend/.env: administrador inicial y correo SMTP (por ejemplo, Gmail)

# Los datos se guardan en backend/DATA. El contenedor escribe con el uid 1000:
mkdir -p backend/DATA
sudo chown -R 1000:"$(id -g)" backend/DATA
sudo chmod -R g+rwX backend/DATA

docker compose up -d --build
```

- **Panel:** <http://localhost:5890> (o `http://<ip-del-servidor>:5890` desde otro equipo de tu red). Entra con el administrador inicial del `.env` y cambia su contraseña en **Mi cuenta**.
- **API y Swagger:** <http://localhost:1930/docs>, solo desde el propio servidor. Desde otro equipo, con un túnel: `ssh -L 1930:127.0.0.1:1930 usuario@servidor`.
- **Ver qué hace el worker:** `docker compose logs -f worker`.
- **Detener:** `docker compose down`. Los datos se conservan en `backend/DATA`.

### Primeros pasos en el panel

1. **Fuentes:** agrega un medio con sus feeds RSS y usa **Probar los feeds** para ver qué titulares entrarían.
2. **Usuarios:** crea los suscriptores con sus temas, nombres exactos, modo y umbral.
3. **IA** (opcional): escribe la URL de tu Ollama, elige el modelo y prueba una palabra.
4. **Correo:** envía un correo de prueba para verificar el SMTP.
5. **Laboratorio y Vista previa:** mira qué recibiría cada suscriptor antes de las 19:00.

### Actualizar y respaldar

```bash
git pull && docker compose up -d --build
```

Para respaldar Nexora basta con copiar `backend/DATA` y `backend/.env`.

> **Importante:** para exponer Nexora a internet, ponlo detrás de un proxy inverso con HTTPS (Caddy, Nginx o Traefik) y define `NEXORA_COOKIE_SECURE: "true"` en el servicio `frontend`.

Cada administrador es responsable de cumplir los términos de uso de los medios que configure: ver [Uso responsable](backend/README.md#uso-responsable).

---

## Hoja de ruta

- [x] Recolección de titulares por RSS
- [x] Usuarios, roles y suscripciones
- [x] Comparación semántica con embeddings locales y palabras exactas
- [x] Correo diario con plantilla HTML
- [x] Procesamiento automático con worker, reintentos y recuperación
- [x] Docker y Docker Compose
- [x] Autenticación de administradores con JWT
- [x] Modo IA con Ollama: score con IA, noticia completa y resúmenes
- [x] Alertas por correo a los administradores
- [x] Panel de administración web
- [x] Integración continua con GitHub Actions
- [ ] Otros proveedores de IA (OpenAI, Claude)
- [ ] Fuentes sin RSS (Playwright)
- [ ] Enlace para darse de baja en el correo

---

## Licencia

Nexora se distribuye bajo la licencia [GNU Affero General Public License v3.0](LICENSE).

Puedes usarlo, estudiarlo, modificarlo y redistribuirlo. Si lo ofreces como servicio en red, debes publicar el código de tus cambios bajo la misma licencia.

Este repositorio no acepta contribuciones externas. Consulta [CONTRIBUTING.md](CONTRIBUTING.md).
