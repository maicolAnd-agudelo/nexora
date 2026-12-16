"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { FieldError } from "@/components/users/field-error";
import { FormMessage } from "@/components/users/form-message";
import { updateUserAction } from "@/lib/actions/users";
import { userDetailsSchema } from "@/lib/validation/users";

type Values = { name: string; email: string };

/** Nombre y correo de un usuario existente. */
export function UserDetailsForm({ userId, defaults }: { userId: string; defaults: Values }) {
  const [message, setMessage] = useState<{ error?: string; success?: string }>({});
  const { register, handleSubmit, reset, formState } = useForm<Values>({
    resolver: zodResolver(userDetailsSchema),
    defaultValues: defaults,
  });
  const { errors, isSubmitting, isDirty } = formState;

  const onSubmit = handleSubmit(async (values) => {
    setMessage({});
    const result = await updateUserAction(userId, values);
    if (result.ok) {
      reset(values);
      setMessage({ success: "Datos guardados." });
    } else {
      setMessage({ error: result.error });
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-5">
      <div className="grid gap-5 sm:grid-cols-2">
        <div className="flex flex-col gap-2">
          <Label htmlFor="name">Nombre</Label>
          <Input id="name" aria-invalid={errors.name ? true : undefined} {...register("name")} className="h-10" />
          <FieldError message={errors.name?.message} />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="email">Correo</Label>
          <Input id="email" type="email" aria-invalid={errors.email ? true : undefined} {...register("email")} className="h-10" />
          <FieldError message={errors.email?.message} />
        </div>
      </div>
      <FormMessage error={message.error} success={message.success} />
      <div>
        <Button type="submit" className="h-10" disabled={isSubmitting || !isDirty}>
          {isSubmitting && <Loader2 className="animate-spin" />}
          Guardar datos
        </Button>
      </div>
    </form>
  );
}
