"use client";

import { useState } from "react";
import { Controller, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { FormMessage } from "@/components/users/form-message";
import { SubscriptionFields } from "@/components/users/subscription-fields";
import { setSubscriptionAction } from "@/lib/actions/users";
import {
  EMPTY_SUBSCRIPTION,
  subscriptionSchema,
  type SubscriptionInput,
} from "@/lib/validation/users";

const schema = z.object({ subscription: subscriptionSchema });
type Values = { subscription: SubscriptionInput };

type SubscriptionFormProps = {
  userId: string;
  /** null: el administrador aún no recibe el correo y se le crea la suscripción. */
  current: SubscriptionInput | null;
};

/** Edita (o crea) la suscripción completa de un usuario. */
export function SubscriptionForm({ userId, current }: SubscriptionFormProps) {
  const [message, setMessage] = useState<{ error?: string; success?: string }>({});
  const { control, handleSubmit, reset, formState } = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { subscription: current ?? EMPTY_SUBSCRIPTION },
  });
  const { errors, isSubmitting, isDirty } = formState;

  const onSubmit = handleSubmit(async (values) => {
    setMessage({});
    const result = await setSubscriptionAction(userId, values.subscription);
    if (result.ok) {
      reset(values);
      setMessage({ success: current ? "Suscripción guardada." : "Suscripción creada: desde hoy recibe el correo." });
    } else {
      setMessage({ error: result.error });
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-6">
      <Controller
        control={control}
        name="subscription"
        render={({ field }) => (
          <SubscriptionFields value={field.value} onChange={field.onChange} errors={errors.subscription} />
        )}
      />
      <FormMessage error={message.error} success={message.success} />
      <div>
        <Button type="submit" className="h-10" disabled={isSubmitting || !isDirty}>
          {isSubmitting && <Loader2 className="animate-spin" />}
          {current ? "Guardar suscripción" : "Crear suscripción"}
        </Button>
      </div>
    </form>
  );
}
