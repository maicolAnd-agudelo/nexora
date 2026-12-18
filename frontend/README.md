# Nexora · Frontend

Panel de administración de Nexora en **Next.js 16** (App Router, React 19, TypeScript). Desde aquí se administran los usuarios, las fuentes, el procesamiento, el correo y la IA, y se revisan las noticias del día.

| Pieza | Tecnología |
|---|---|
| Framework | Next.js 16 con Turbopack, `cacheComponents` y modo `standalone` |
| Interfaz | Tailwind CSS 4 y componentes de shadcn/ui (Radix) |
| Formularios | react-hook-form + zod |
| Cliente de la API | openapi-fetch con tipos generados por openapi-typescript |
| Fuentes | Inter y Newsreader empaquetadas con Fontsource (sin Google Fonts) |

---

## Arquitectura

### BFF: el navegador nunca habla con la API

```mermaid
flowchart LR
    B[Navegador] -->|cookie httpOnly| N[Next.js]
    N -->|Authorization: Bearer| A[API de Nexora]
```

- **El login** (`lib/auth/actions.ts`) es una Server Action: envía el formulario OAuth2 a `/auth/login` y guarda el JWT en la cookie `nexora_session`, **`httpOnly`** y `SameSite=Lax`, con la misma duración del token. El JavaScript del navegador no puede leerla.
- **Los Server Components y las Server Actions** llaman a la API con el cliente tipado de `lib/api/server.ts`, que agrega el token de la cookie.
- **Los componentes del navegador** que necesiten la API usan el puente `/api/backend/<ruta>` (`app/api/backend/[...path]/route.ts`), que reenvía la petición con el token. La URL interna de la API (`NEXORA_API_URL`) solo la conoce el servidor de Next.js.
- **`proxy.ts`** protege las rutas: sin cookie, lleva a `/login?next=…`. La validez del token la decide la API en cada llamada.
- **Sesión vencida o revocada:** si la API responde 401 (o 404 en `/auth/me`), se redirige a `/login?expirada=1` y `proxy.ts` borra la cookie.
- **Llamadas largas:** el procesamiento y el modo IA pueden tardar más de 5 minutos. Esas llamadas usan `longFetch`, sin el límite de espera de Node.

### Capa de servicios

Ninguna pantalla llama a la API directamente: cada módulo tiene sus funciones en `lib/api/`, con nombres que dicen qué hacen y los tipos del OpenAPI.

```ts
// lib/api/users.ts
export async function getUser(id: string): Promise<User> {
  return unwrap(await api.GET("/users/{user_id}", { params: { path: { user_id: id } } }));
}

// En una pantalla
const user = await getUser(id);
```

Si cambia un endpoint del backend, `pnpm api:types` regenera `lib/api/schema.d.ts` y TypeScript marca cada uso desactualizado.

| Carpeta | Contenido |
|---|---|
| `lib/api/` | Cliente (`server.ts`), servicios por módulo y tipos generados |
| `lib/actions/` | Server Actions de cada pantalla; devuelven `ActionResult` (datos o mensaje de error) |
| `lib/validation/` | Esquemas zod, los mismos en el navegador y en el servidor |
| `lib/auth/` | Cookie de sesión, login, logout y usuario actual |

### Cache Components

El proyecto usa `cacheComponents: true`, que prerenderiza todo lo que no dependa de cada petición. Las reglas que se siguen en todo el código:

- Todo lo que lee la cookie, la URL (`params`, `searchParams`, `usePathname`) o la API va dentro de un `<Suspense>` con su esqueleto.
- `lib/api/server.ts` llama a `io()` antes de cada petición, para que el prerenderizado se detenga ahí.
- Si un bloque de una pantalla falla, solo ese bloque muestra su aviso (`lib/api/load.ts`); el resto sigue funcionando.

### Dos estilos

| Zona | Estilo | Pantallas |
|---|---|---|
| `app/(auth)` y `app/(panel)` | Panel sobrio: Inter, gris claro, acento azul | Login, Inicio, Usuarios, Fuentes, Procesamiento, Correo, IA, Mi cuenta |
| `app/(edicion)` | Editorial: Newsreader, papel, tinta y rojo ladrillo | Edición del día, Laboratorio, Vista previa del correo |

Los dos usan los mismos componentes de shadcn/ui. El tema editorial es la clase `.edicion` de `app/globals.css`, que cambia las variables de color, letra y bordes.

---

## Pantallas

| Ruta | Qué hace |
|---|---|
| `/` | Cifras del día, último procesamiento con sus pasos, próximas tareas y estado de Ollama |
| `/usuarios` | Administradores y suscriptores; alta, edición, suscripción, rol, contraseña y pausa |
| `/fuentes` | Medios y feeds RSS; prueba de los feeds y de la extracción con un selector sin guardarlo |
| `/procesamiento` | Ensayo, procesamiento real (solo ediciones cerradas), recolección manual e historial |
| `/correo` | Correo de prueba y registro de envíos por edición |
| `/ia` | Estado de Ollama, configuración y prueba de una palabra |
| `/cuenta` | Datos, contraseña propia y cierre de sesiones |
| `/edicion` | Titulares del día por sección, con filtros |
| `/laboratorio` | Coincidencias de cada suscriptor y prueba de un tema |
| `/vista-previa` | El correo de un suscriptor en HTML (en un `iframe` aislado) o texto |

---

## Desarrollo local

Requisitos: Node.js 22 y pnpm (la versión exacta está en `packageManager` del `package.json`). La API de Nexora debe estar corriendo; ver el [README del backend](../backend/README.md).

```bash
cd frontend
pnpm install
cp .env.example .env.local
pnpm dev
```

El panel queda en <http://localhost:3000>.

| Comando | Qué hace |
|---|---|
| `pnpm dev` | Servidor de desarrollo |
| `pnpm build` | Build de producción (incluye la revisión de tipos) |
| `pnpm start` | Sirve el build |
| `pnpm lint` | ESLint |
| `pnpm api:types` | Regenera `lib/api/schema.d.ts` desde `${NEXORA_API_URL}/openapi.json` |

### Variables de entorno

| Variable | Por defecto | Uso |
|---|---|---|
| `NEXORA_API_URL` | `http://localhost:1930` | URL interna de la API. Solo la usa el servidor de Next.js |
| `NEXORA_COOKIE_SECURE` | sin definir | `true` o `false` fija el atributo `Secure` de la cookie. Sin definir, se deduce de `x-forwarded-proto`, así funciona por `http://` en una red local y se protege sola detrás de un proxy con HTTPS |

`.env.local` no se sube al repositorio; `.env.example` sí.

---

## Docker

El `Dockerfile` construye en tres etapas (dependencias, build y ejecución) y la imagen final solo lleva el servidor `standalone` y los archivos estáticos, con el usuario `node`, sin privilegios.

En el `docker-compose.yml` de la raíz, el servicio `frontend` usa la API por la red interna (`NEXORA_API_URL: http://api:1930`) y se publica en el puerto **5890**. Dentro del contenedor, Next.js escucha en el 3000.
