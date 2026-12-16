"use client";

import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { FieldError } from "@/components/users/field-error";
import { FormMessage } from "@/components/users/form-message";
import { SelectorHelp } from "@/components/sources/selector-help";
import { updateSourceAction } from "@/lib/actions/sources";
import {
  sourceDetailsSchema,
  type SourceDetailsInput,
  type SourceDetailsValues,
} from "@/lib/validation/sources";

type Props = { sourceId: string; defaults: { name: string; article_selector: string } };

/** Nombre y article_selector de un medio. */
export function SourceDetailsForm({ sourceId, defaults }: Props) {
  const [message, setMessage] = useState<{ error?: string; success?: string }>({});
  const { register, handleSubmit, reset, formState } = useForm<SourceDetailsInput, unknown, SourceDetailsValues>({
    resolver: zodResolver(sourceDetailsSchema),
    defaultValues: defaults,
  });
  const { errors, isSubmitting, isDirty } = formState;

  // Si el selector cambia desde la prueba de extracción, el formulario lo refleja
  // (sin pisar lo que estés escribiendo).
  useEffect(() => {
    if (!isDirty) reset({ name: defaults.name, article_selector: defaults.article_selector });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- solo cuando cambian los datos guardados
  }, [defaults.name, defaults.article_selector]);

  const onSubmit = handleSubmit(async (values) => {
    setMessage({});
    const result = await updateSourceAction(sourceId, values);
    if (result.ok) {
      reset({ name: values.name, article_selector: values.article_selector ?? "" });
      setMessage({ success: "Datos guardados." });
    } else {
      setMessage({ error: result.error });
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-5">
      <div className="flex max-w-md flex-col gap-2">
        <Label htmlFor="name">Nombre</Label>
        <Input id="name" aria-invalid={errors.name ? true : undefined} {...register("name")} className="h-10" />
        <FieldError message={errors.name?.message} />
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="article_selector">Selector del artículo</Label>
        <SelectorHelp id="selector-help" />
        <Input
          id="article_selector"
          placeholder="Sin selector"
          aria-describedby="selector-help"
          {...register("article_selector")}
          className="h-10 font-mono text-sm"
        />
        <FieldError message={errors.article_selector?.message} />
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
