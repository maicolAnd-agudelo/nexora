"use client";

import { useState, useTransition } from "react";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { FormMessage } from "@/components/users/form-message";
import { changeOwnPasswordAction } from "@/lib/actions/account";
import { PASSWORD_MAX, PASSWORD_MIN } from "@/lib/validation/users";

/** Cambia la contraseña propia sin cerrar esta sesión. */
export function PasswordForm() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [message, setMessage] = useState<{ error?: string; success?: string }>({});
  const [pending, startTransition] = useTransition();

  function submit() {
    setMessage({});
    if (next !== confirm) return setMessage({ error: "La confirmación no coincide con la contraseña nueva." });
    startTransition(async () => {
      const result = await changeOwnPasswordAction(current, next);
      if (result.ok) {
        setCurrent("");
        setNext("");
        setConfirm("");
        setMessage({ success: "Contraseña cambiada. Tus otras sesiones se cerraron; esta sigue abierta." });
      } else {
        setMessage({ error: result.error });
      }
    });
  }

  return (
    <form
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
      className="flex max-w-md flex-col gap-4"
    >
      <div className="flex flex-col gap-2">
        <Label htmlFor="current-password">Contraseña actual</Label>
        <Input id="current-password" type="password" autoComplete="current-password" value={current} onChange={(event) => setCurrent(event.target.value)} className="h-10" />
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="new-password">Contraseña nueva</Label>
        <Input id="new-password" type="password" autoComplete="new-password" minLength={PASSWORD_MIN} maxLength={PASSWORD_MAX} value={next} onChange={(event) => setNext(event.target.value)} aria-describedby="new-password-help" className="h-10" />
        <p id="new-password-help" className="text-xs text-muted-foreground">Mínimo {PASSWORD_MIN} caracteres.</p>
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="confirm-password">Repite la contraseña nueva</Label>
        <Input id="confirm-password" type="password" autoComplete="new-password" value={confirm} onChange={(event) => setConfirm(event.target.value)} className="h-10" />
      </div>
      <FormMessage error={message.error} success={message.success} />
      <div>
        <Button type="submit" className="h-10" disabled={pending || !current || !next}>
          {pending && <Loader2 className="animate-spin" />}
          Cambiar contraseña
        </Button>
      </div>
    </form>
  );
}
