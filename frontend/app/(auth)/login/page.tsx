import type { Metadata } from "next";
import { Suspense } from "react";
import { LoginForm } from "@/components/auth/login-form";

export const metadata: Metadata = { title: "Iniciar sesión" };

export default function LoginPage() {
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-1.5">
        <h1 className="text-xl font-bold tracking-tight">Iniciar sesión</h1>
        <p className="text-sm text-muted-foreground">Entra con tu cuenta de administrador.</p>
      </div>
      {/* useSearchParams lee la URL de cada petición: con Cache Components va en Suspense. */}
      <Suspense fallback={<div className="h-64" aria-hidden="true" />}>
        <LoginForm />
      </Suspense>
    </div>
  );
}
