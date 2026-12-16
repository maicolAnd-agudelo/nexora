import { NextResponse, type NextRequest } from "next/server";
import { PUBLIC_PATHS, SESSION_COOKIE } from "@/lib/auth/constants";

/**
 * Protección de rutas (en Next.js 16, proxy.ts reemplaza a middleware.ts).
 *
 * Solo revisa que exista la cookie: la validez del JWT la decide la API en cada
 * llamada. Si la rechaza, el cliente de la API redirige a /login?expirada=1 y aquí
 * se borra la cookie.
 */
export function proxy(request: NextRequest) {
  const { pathname, search, searchParams } = request.nextUrl;
  if (
    PUBLIC_PATHS.some(
      (path) => pathname === path || pathname.startsWith(`${path}/`),
    )
  ) {
    const response = NextResponse.next();
    // La API rechazó el token: se borra la cookie al llegar al login.
    if (
      searchParams.get("expirada") === "1" &&
      request.cookies.has(SESSION_COOKIE)
    ) {
      response.cookies.delete(SESSION_COOKIE);
    }
    return response;
  }

  if (request.cookies.has(SESSION_COOKIE)) return NextResponse.next();

  if (pathname.startsWith("/api/")) {
    return NextResponse.json(
      { detail: "No hay una sesión activa." },
      { status: 401 },
    );
  }

  const login = new URL("/login", request.url);
  if (pathname !== "/") login.searchParams.set("next", `${pathname}${search}`);
  return NextResponse.redirect(login);
}

export const config = {
  // Todo menos los archivos internos de Next.js y los estáticos con extensión.
  matcher: ["/((?!_next/static|_next/image|favicon.ico|.*\\.[\\w]+$).*)"],
};
