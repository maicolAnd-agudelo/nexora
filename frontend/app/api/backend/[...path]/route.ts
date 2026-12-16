import { NextResponse, type NextRequest } from "next/server";
import { API_URL } from "@/lib/config";
import { SESSION_COOKIE } from "@/lib/auth/constants";

/**
 * Puente para los componentes del navegador: /api/backend/<ruta> se reenvía a la
 * API con el JWT de la cookie. El navegador nunca ve el token ni la URL interna
 * de la API.
 *
 *   fetch("/api/backend/ai/status")  →  GET {NEXORA_API_URL}/ai/status
 */

// Cabeceras que no se copian entre la petición y la respuesta.
const HOP_BY_HOP = new Set([
  "connection",
  "content-length",
  "content-encoding",
  "host",
  "keep-alive",
  "transfer-encoding",
  "cookie",
  "set-cookie",
  "authorization",
]);

async function forward(request: NextRequest, ctx: RouteContext<"/api/backend/[...path]">) {
  const token = request.cookies.get(SESSION_COOKIE)?.value;
  if (!token) {
    return NextResponse.json({ detail: "No hay una sesión activa." }, { status: 401 });
  }

  const { path } = await ctx.params;
  const target = new URL(`${API_URL}/${path.map(encodeURIComponent).join("/")}`);
  target.search = request.nextUrl.search;

  const headers = new Headers();
  request.headers.forEach((value, key) => {
    if (!HOP_BY_HOP.has(key.toLowerCase())) headers.set(key, value);
  });
  headers.set("Authorization", `Bearer ${token}`);

  const hasBody = !["GET", "HEAD"].includes(request.method);
  let upstream: Response;
  try {
    upstream = await fetch(target, {
      method: request.method,
      headers,
      body: hasBody ? await request.arrayBuffer() : undefined,
      cache: "no-store",
      redirect: "manual",
    });
  } catch {
    return NextResponse.json(
      { detail: "No se pudo conectar con la API de Nexora." },
      { status: 502 },
    );
  }

  const responseHeaders = new Headers();
  upstream.headers.forEach((value, key) => {
    if (!HOP_BY_HOP.has(key.toLowerCase())) responseHeaders.set(key, value);
  });

  const response = new NextResponse(upstream.body, {
    status: upstream.status,
    headers: responseHeaders,
  });
  // Token vencido o revocado: se borra la cookie y el componente decide (ir al login).
  if (upstream.status === 401) response.cookies.delete(SESSION_COOKIE);
  return response;
}

export {
  forward as GET,
  forward as POST,
  forward as PUT,
  forward as PATCH,
  forward as DELETE,
};
