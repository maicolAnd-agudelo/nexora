import { NextResponse, type NextRequest } from "next/server";
import { SESSION_COOKIE } from "@/lib/auth/constants";

/**
 * La API rechazó el token (venció o fue revocado). Un Server Component no puede
 * borrar cookies, así que llega aquí: se borra la cookie y se va al login.
 */
export function GET(request: NextRequest) {
  const response = NextResponse.redirect(new URL("/login?expirada=1", request.url));
  response.cookies.delete(SESSION_COOKIE);
  return response;
}
