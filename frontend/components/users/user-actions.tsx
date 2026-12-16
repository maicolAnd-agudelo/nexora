"use client";

import { useState, useTransition, type ReactNode } from "react";
import Link from "next/link";
import { KeyRound, Loader2, MailX, Pause, Play, ShieldCheck, ShieldOff, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { FieldError } from "@/components/users/field-error";
import { FormMessage } from "@/components/users/form-message";
import {
  deleteUserAction,
  passwordUserAction,
  simpleUserAction,
  type SimpleUserAction,
} from "@/lib/actions/users";
import type { ActionResult } from "@/lib/actions/result";
import { PASSWORD_MAX, PASSWORD_MIN, passwordSchema } from "@/lib/validation/users";

type UserActionsProps = {
  user: { id: string; name: string; role: "admin" | "subscriber"; enabled: boolean; hasSubscription: boolean };
  isSelf: boolean;
};

type DialogKind = "demote" | "removeSubscription" | "delete" | "promote" | "password" | null;

/** Pausar, activar, cambiar de rol, contraseña, quitar suscripción y eliminar. */
export function UserActions({ user, isSelf }: UserActionsProps) {
  const [dialog, setDialog] = useState<DialogKind>(null);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();

  function execute(task: () => Promise<ActionResult | undefined>, done: string) {
    setError(null);
    setSuccess(null);
    startTransition(async () => {
      const result = await task();
      if (!result) return; // redirect (eliminar)
      if (result.ok) {
        setDialog(null);
        setSuccess(done);
      } else {
        setError(result.error);
      }
    });
  }

  const simple = (action: SimpleUserAction, done: string) =>
    execute(() => simpleUserAction(user.id, action), done);

  const close = (open: boolean) => {
    if (!open && !pending) {
      setDialog(null);
      setError(null);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      {isSelf && (
        <p className="text-sm text-muted-foreground">
          Es tu usuario: no puedes pausarlo, degradarlo ni eliminarlo desde aquí. Tu contraseña se cambia en{" "}
          <Link href="/cuenta" className="font-semibold text-primary hover:underline">
            Mi cuenta
          </Link>
          .
        </p>
      )}

      <div className="flex flex-wrap gap-2.5">
        {!isSelf &&
          (user.enabled ? (
            <Button variant="outline" className="h-10" disabled={pending} onClick={() => simple("disable", "Usuario pausado: no recibirá correos ni podrá entrar.")}>
              <Pause /> Pausar
            </Button>
          ) : (
            <Button variant="outline" className="h-10" disabled={pending} onClick={() => simple("enable", "Usuario activado.")}>
              <Play /> Activar
            </Button>
          ))}

        {user.role === "subscriber" && (
          <Button variant="outline" className="h-10" disabled={pending} onClick={() => setDialog("promote")}>
            <ShieldCheck /> Promover a administrador
          </Button>
        )}

        {user.role === "admin" && !isSelf && (
          <>
            <Button variant="outline" className="h-10" disabled={pending} onClick={() => setDialog("demote")}>
              <ShieldOff /> Degradar a suscriptor
            </Button>
            <Button variant="outline" className="h-10" disabled={pending} onClick={() => setDialog("password")}>
              <KeyRound /> Cambiar contraseña
            </Button>
          </>
        )}

        {user.role === "admin" && user.hasSubscription && (
          <Button variant="outline" className="h-10" disabled={pending} onClick={() => setDialog("removeSubscription")}>
            <MailX /> Quitar suscripción
          </Button>
        )}

        {!isSelf && (
          <Button variant="outline" className="h-10 text-destructive hover:text-destructive" disabled={pending} onClick={() => setDialog("delete")}>
            <Trash2 /> Eliminar
          </Button>
        )}
      </div>

      {dialog === null && <FormMessage error={error} success={success} />}

      <ConfirmDialog
        open={dialog === "demote"}
        onOpenChange={close}
        title={`¿Degradar a ${user.name}?`}
        description="Dejará de entrar al panel y sus sesiones se cerrarán. Para quedar como suscriptor necesita una suscripción."
        confirmLabel="Degradar"
        pending={pending}
        error={error}
        onConfirm={() => simple("demote", "Ahora es suscriptor.")}
      />
      <ConfirmDialog
        open={dialog === "removeSubscription"}
        onOpenChange={close}
        title="¿Quitar la suscripción?"
        description={`${user.name} seguirá siendo administrador, pero dejará de recibir el correo diario.`}
        confirmLabel="Quitar suscripción"
        pending={pending}
        error={error}
        onConfirm={() => simple("removeSubscription", "Suscripción quitada.")}
      />
      <ConfirmDialog
        open={dialog === "delete"}
        onOpenChange={close}
        title={`¿Eliminar a ${user.name}?`}
        description="Se borra el usuario y su suscripción. No se puede deshacer."
        confirmLabel="Eliminar"
        destructive
        pending={pending}
        error={error}
        onConfirm={() => execute(() => deleteUserAction(user.id), "")}
      />
      <PasswordDialog
        open={dialog === "promote" || dialog === "password"}
        onOpenChange={close}
        title={dialog === "promote" ? `Promover a ${user.name}` : `Nueva contraseña para ${user.name}`}
        description={
          dialog === "promote"
            ? "Podrá entrar al panel con su correo y esta contraseña."
            : "Sus sesiones abiertas se cerrarán y deberá entrar con la nueva."
        }
        confirmLabel={dialog === "promote" ? "Promover" : "Cambiar contraseña"}
        pending={pending}
        error={error}
        onConfirm={(password) =>
          execute(
            () => passwordUserAction(user.id, dialog === "promote" ? "promote" : "password", password),
            dialog === "promote" ? "Ahora es administrador." : "Contraseña cambiada.",
          )
        }
      />
    </div>
  );
}

type BaseDialogProps = {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description: ReactNode;
  confirmLabel: string;
  pending: boolean;
  error: string | null;
};

function ConfirmDialog({
  onConfirm,
  destructive,
  ...props
}: BaseDialogProps & { onConfirm: () => void; destructive?: boolean }) {
  return (
    <Dialog open={props.open} onOpenChange={props.onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{props.title}</DialogTitle>
          <DialogDescription>{props.description}</DialogDescription>
        </DialogHeader>
        <FormMessage error={props.error} />
        <DialogFooter>
          <DialogClose asChild>
            <Button variant="outline" className="h-10" disabled={props.pending}>
              Cancelar
            </Button>
          </DialogClose>
          <Button
            className="h-10"
            variant={destructive ? "destructive" : "default"}
            disabled={props.pending}
            onClick={onConfirm}
          >
            {props.pending && <Loader2 className="animate-spin" />}
            {props.confirmLabel}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function PasswordDialog({ onConfirm, ...props }: BaseDialogProps & { onConfirm: (password: string) => void }) {
  const [password, setPassword] = useState("");
  const [fieldError, setFieldError] = useState<string | undefined>();

  function submit() {
    const parsed = passwordSchema.safeParse(password);
    if (!parsed.success) {
      setFieldError(parsed.error.issues[0].message);
      return;
    }
    setFieldError(undefined);
    onConfirm(parsed.data);
  }

  return (
    <Dialog
      open={props.open}
      onOpenChange={(open) => {
        if (!open) {
          setPassword("");
          setFieldError(undefined);
        }
        props.onOpenChange(open);
      }}
    >
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{props.title}</DialogTitle>
          <DialogDescription>{props.description}</DialogDescription>
        </DialogHeader>
        <form
          noValidate
          onSubmit={(event) => {
            event.preventDefault();
            submit();
          }}
          className="flex flex-col gap-4"
        >
          <div className="flex flex-col gap-2">
            <Label htmlFor="new-password">Contraseña</Label>
            <Input
              id="new-password"
              type="password"
              autoComplete="new-password"
              minLength={PASSWORD_MIN}
              maxLength={PASSWORD_MAX}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              aria-invalid={fieldError ? true : undefined}
              className="h-10"
              autoFocus
            />
            <p className="text-xs text-muted-foreground">Mínimo {PASSWORD_MIN} caracteres.</p>
            <FieldError message={fieldError} />
          </div>
          <FormMessage error={props.error} />
          <DialogFooter>
            <DialogClose asChild>
              <Button type="button" variant="outline" className="h-10" disabled={props.pending}>
                Cancelar
              </Button>
            </DialogClose>
            <Button type="submit" className="h-10" disabled={props.pending}>
              {props.pending && <Loader2 className="animate-spin" />}
              {props.confirmLabel}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
