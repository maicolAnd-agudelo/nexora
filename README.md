# Nexora

> Tus noticias del día, filtradas por lo que te importa, resumidas con IA local y entregadas en tu correo. Autoalojable, multiusuario y sin APIs de pago.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Licencia](https://img.shields.io/badge/licencia-AGPL--3.0-blue)

**Nexora Community Edition** recopila durante el día los titulares de los medios que configures, los compara con las palabras clave de cada usuario y, a las 7 de la noche, le envía a cada uno un correo con las noticias que le interesan.

- **Sin APIs de pago:** los titulares se leen de los feeds RSS de cada medio y la comparación por significado usa un modelo de embeddings que corre en tu propio servidor.
- **Modo IA local:** con [Ollama](https://ollama.com), un modelo de lenguaje en tu red califica los titulares y escribe un resumen de las noticias de cada tema. Si la IA falla, el correo sale igual con el modo semántico y los administradores reciben una alerta.
- **Multiusuario:** cada suscriptor tiene sus temas, sus nombres exactos (equipos, personas, empresas) y su nivel de exigencia.
- **Autoalojable:** un `docker compose up` y queda funcionando, con tus datos en tu servidor.
- **Automático:** recolecta varias veces al día, procesa a la hora de cierre, reintenta los correos que fallan y se recupera si el servidor estuvo apagado.

```mermaid
flowchart LR
    A[Medios<br/>RSS] -->|1, 7 y 13 h| B[Recolección]
    B --> C[(Edición<br/>del día)]
    C -->|19:00| D[Comparación con<br/>cada suscriptor]
    D --> F[Resúmenes con IA<br/>modo IA]
    D --> E[Correo diario]
    F --> E
```

---

## Estructura del repositorio

| Carpeta | Contenido | Estado |
|---|---|---|
| [`backend/`](backend/README.md) | API (FastAPI) y worker de tareas programadas | Funcional |
| `frontend/` | Panel de administración (Next.js) | En desarrollo |
| `docker-compose.yml` | Levanta todo el sistema | API y worker |

La documentación técnica completa, con la arquitectura, la configuración, la API y las decisiones de diseño, está en el [README del backend](backend/README.md).

---

## Inicio rápido con Docker

Requisitos: [Docker](https://docs.docker.com/get-docker/) con Docker Compose.

```bash
git clone https://github.com/tu-usuario/nexora.git
cd nexora

cp backend/.env.example backend/.env
# Edita backend/.env: administrador inicial y correo SMTP (por ejemplo, Gmail)

docker compose up -d --build
```

- API y documentación interactiva: <http://localhost:1930/docs>
- Ver qué hace el worker: `docker compose logs -f worker`
- Detener: `docker compose down` (los datos se conservan en volúmenes)

Inicia sesión en `/docs` con el botón **Authorize**, usando el correo y la contraseña del administrador inicial que pusiste en el `.env`.

Para el modo IA, configura tu servidor de Ollama con `PUT /ai/config` (ver el [README del backend](backend/README.md#modo-ia)).

> **Importante:** para exponer Nexora a internet, ponlo detrás de un proxy inverso con HTTPS (Caddy, Nginx o Traefik).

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
- [ ] Panel de administración web
- [ ] Otros proveedores de IA (OpenAI, Claude)
- [ ] Fuentes sin RSS (Playwright)

---

## Licencia

Nexora se distribuye bajo la licencia [GNU Affero General Public License v3.0](LICENSE).

Puedes usarlo, estudiarlo, modificarlo y redistribuirlo. Si lo ofreces como servicio en red, debes publicar el código de tus cambios bajo la misma licencia.

Este repositorio no acepta contribuciones externas. Consulta [CONTRIBUTING.md](CONTRIBUTING.md).
