"use client";

import { useState, useTransition } from "react";
import { Loader2, Send } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { FormMessage } from "@/components/users/form-message";
import { sendTestEmailAction } from "@/lib/actions/mail";
import { cn } from "@/lib/utils";

type Recipient = { id: string; name: string; email: string };

type Props = {
  /** Tu correo: destino por defecto. */
  defaultTo: string;
  /** Usuarios con suscripción, para enviar su correo real. */
  users: Recipient[];
};

/** Correo corto para verificar el SMTP, o el correo real de un usuario a otra dirección. */
export function TestEmailForm({ defaultTo, users }: Props) {
  const [kind, setKind] = useState<"smtp" | "user">("smtp");
  const [to, setTo] = useState(defaultTo);
  const [userId, setUserId] = useState(users[0]?.id ?? "");
  const [message, setMessage] = useState<{ error?: string; success?: string }>({});
  const [pending, startTransition] = useTransition();

  function send() {
    setMessage({});
    startTransition(async () => {
      const result = await sendTestEmailAction(to, kind === "user" ? userId : null);
      setMessage(
        result.ok
          ? { success: `Enviado a ${result.data.to} con el asunto «${result.data.subject}».` }
          : { error: result.error },
      );
    });
  }

  const options = [
    { value: "smtp" as const, label: "Verificar el SMTP", hint: "Un mensaje corto de prueba." },
    {
      value: "user" as const,
      label: "Correo de un usuario",
      hint: "Su correo de hoy, enviado a la dirección que elijas.",
      disabled: users.length === 0,
    },
  ];

  return (
    <form
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        send();
      }}
      className="flex flex-col gap-5"
    >
      <fieldset className="flex flex-col gap-2">
        <legend className="pb-2 text-sm font-medium">Qué enviar</legend>
        <div className="grid gap-2 sm:grid-cols-2">
          {options.map((option) => (
            <label
              key={option.value}
              className={cn(
                "flex cursor-pointer gap-2.5 rounded-lg border border-input bg-card p-3",
                kind === option.value && "border-primary bg-accent/60 ring-1 ring-primary",
                option.disabled && "cursor-not-allowed opacity-60",
              )}
            >
              <input
                type="radio"
                name="email-kind"
                checked={kind === option.value}
                disabled={option.disabled}
                onChange={() => setKind(option.value)}
                className="mt-0.5 size-4 accent-primary"
              />
              <span className="flex flex-col">
                <span className="text-sm font-semibold">{option.label}</span>
                <span className="text-sm text-muted-foreground">{option.hint}</span>
              </span>
            </label>
          ))}
        </div>
      </fieldset>

      <div className="grid gap-5 sm:grid-cols-2">
        {kind === "user" && (
          <div className="flex flex-col gap-2">
            <Label htmlFor="test-user">Usuario</Label>
            <select
              id="test-user"
              value={userId}
              onChange={(event) => setUserId(event.target.value)}
              className="h-10 rounded-md border border-input bg-card px-3 text-sm"
            >
              {users.map((user) => (
                <option key={user.id} value={user.id}>
                  {user.name} ({user.email})
                </option>
              ))}
            </select>
          </div>
        )}
        <div className="flex flex-col gap-2">
          <Label htmlFor="test-to">Enviar a</Label>
          <Input id="test-to" type="email" value={to} onChange={(event) => setTo(event.target.value)} className="h-10" />
        </div>
      </div>

      <p className="text-sm text-muted-foreground">
        Las pruebas no quedan en el registro de envíos y no cuentan como el correo del día.
      </p>

      <FormMessage error={message.error} success={message.success} />

      <div>
        <Button type="submit" className="h-10" disabled={pending}>
          {pending ? <Loader2 className="animate-spin" /> : <Send />}
          {pending ? "Enviando…" : "Enviar prueba"}
        </Button>
      </div>
    </form>
  );
}
