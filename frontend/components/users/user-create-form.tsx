"use client";

import { useState } from "react";
import Link from "next/link";
import { Controller, useForm, useWatch } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ChoiceCards } from "@/components/users/choice-cards";
import { FieldError } from "@/components/users/field-error";
import { FormMessage } from "@/components/users/form-message";
import { SubscriptionFields } from "@/components/users/subscription-fields";
import { createUserAction } from "@/lib/actions/users";
import { ROLE_DESCRIPTIONS, ROLE_LABELS } from "@/lib/user-labels";
import {
  EMPTY_SUBSCRIPTION,
  PASSWORD_MAX,
  PASSWORD_MIN,
  userCreateSchema,
  type UserCreateInput,
} from "@/lib/validation/users";

const ROLES = (["subscriber", "admin"] as const).map((role) => ({
  value: role,
  label: ROLE_LABELS[role],
  description: ROLE_DESCRIPTIONS[role],
}));

/** Alta de un administrador o un suscriptor. */
export function UserCreateForm() {
  const [serverError, setServerError] = useState<string | null>(null);
  const form = useForm<UserCreateInput>({
    resolver: zodResolver(userCreateSchema),
    defaultValues: {
      name: "",
      email: "",
      role: undefined as unknown as "subscriber",
      password: "",
      receivesEmail: false,
      subscription: EMPTY_SUBSCRIPTION,
    },
  });
  const { register, control, handleSubmit, formState } = form;
  const { errors, isSubmitting } = formState;
  const role = useWatch({ control, name: "role" });
  const receivesEmail = useWatch({ control, name: "receivesEmail" });
  const needsSubscription = role === "subscriber" || (role === "admin" && receivesEmail);

  const onSubmit = handleSubmit(async (values) => {
    setServerError(null);
    // Si sale bien, la acción redirige al detalle del usuario nuevo.
    const result = await createUserAction(values);
    if (result && !result.ok) setServerError(result.error);
  });

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-6">
      <section className="flex flex-col gap-5 rounded-xl border border-border bg-card p-5 sm:p-6">
        <h2 className="text-base font-semibold">Datos</h2>
        <div className="grid gap-5 sm:grid-cols-2">
          <div className="flex flex-col gap-2">
            <Label htmlFor="name">Nombre</Label>
            <Input id="name" autoComplete="off" aria-invalid={errors.name ? true : undefined} {...register("name")} className="h-10" />
            <FieldError message={errors.name?.message} />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="email">Correo</Label>
            <Input id="email" type="email" autoComplete="off" aria-invalid={errors.email ? true : undefined} {...register("email")} className="h-10" />
            <FieldError message={errors.email?.message} />
          </div>
        </div>

        <Controller
          control={control}
          name="role"
          render={({ field }) => (
            <ChoiceCards
              name="role"
              legend="Rol"
              options={ROLES}
              value={field.value}
              onChange={field.onChange}
              error={errors.role?.message}
            />
          )}
        />

        {role === "admin" && (
          <>
            <div className="flex max-w-sm flex-col gap-2">
              <Label htmlFor="password">Contraseña</Label>
              <Input
                id="password"
                type="password"
                autoComplete="new-password"
                minLength={PASSWORD_MIN}
                maxLength={PASSWORD_MAX}
                aria-invalid={errors.password ? true : undefined}
                aria-describedby="password-help"
                {...register("password")}
                className="h-10"
              />
              <p id="password-help" className="text-xs text-muted-foreground">
                Mínimo {PASSWORD_MIN} caracteres. Compártela con la persona por un canal seguro.
              </p>
              <FieldError message={errors.password?.message} />
            </div>

            <label className="flex cursor-pointer items-start gap-3">
              <input type="checkbox" {...register("receivesEmail")} className="mt-0.5 size-4 accent-primary" />
              <span className="flex flex-col gap-0.5">
                <span className="text-sm font-medium">También recibe el correo diario</span>
                <span className="text-sm text-muted-foreground">Si no lo marcas, solo administra el panel.</span>
              </span>
            </label>
          </>
        )}
      </section>

      {needsSubscription && (
        <section className="flex flex-col gap-5 rounded-xl border border-border bg-card p-5 sm:p-6">
          <div>
            <h2 className="text-base font-semibold">Suscripción</h2>
            <p className="mt-1 text-sm text-muted-foreground">Qué noticias recibe en el correo de las 19:00.</p>
          </div>
          <Controller
            control={control}
            name="subscription"
            render={({ field }) => (
              <SubscriptionFields value={field.value} onChange={field.onChange} errors={errors.subscription} />
            )}
          />
        </section>
      )}

      <FormMessage error={serverError} />

      <div className="flex flex-wrap gap-2.5">
        <Button type="submit" className="h-10" disabled={isSubmitting}>
          {isSubmitting && <Loader2 className="animate-spin" />}
          {isSubmitting ? "Creando…" : "Crear usuario"}
        </Button>
        <Button asChild variant="outline" className="h-10">
          <Link href="/usuarios">Cancelar</Link>
        </Button>
      </div>
    </form>
  );
}
