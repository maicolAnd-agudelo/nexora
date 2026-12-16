"use client";

import { useState } from "react";
import Link from "next/link";
import { Controller, useFieldArray, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Loader2, Plus, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ChoiceCards } from "@/components/users/choice-cards";
import { FieldError } from "@/components/users/field-error";
import { FormMessage } from "@/components/users/form-message";
import { FeedFields } from "@/components/sources/feed-fields";
import { createSourceAction } from "@/lib/actions/sources";
import {
  sourceCreateSchema,
  type SourceCreateInput,
  type SourceCreateValues,
} from "@/lib/validation/sources";

const TYPES = [
  { value: "rss" as const, label: "RSS", description: "Feeds RSS o Atom del medio, uno por sección." },
  {
    value: "html" as const,
    label: "HTML",
    description: "Páginas de listado leídas con un navegador. Próximamente.",
    disabled: true,
  },
];

/** Alta de un medio RSS con sus feeds. */
export function SourceCreateForm() {
  const [serverError, setServerError] = useState<string | null>(null);
  const { register, control, handleSubmit, formState } = useForm<SourceCreateInput, unknown, SourceCreateValues>({
    resolver: zodResolver(sourceCreateSchema),
    defaultValues: { name: "", article_selector: "", feeds: [{ url: "", section: "" }] },
  });
  const { fields, append, remove } = useFieldArray({ control, name: "feeds" });
  const { errors, isSubmitting } = formState;

  const onSubmit = handleSubmit(async (values) => {
    setServerError(null);
    const result = await createSourceAction(values);
    if (result && !result.ok) setServerError(result.error);
  });

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-6">
      <section className="flex flex-col gap-5 rounded-xl border border-border bg-card p-5 sm:p-6">
        <h2 className="text-base font-semibold">Medio</h2>
        <div className="flex max-w-md flex-col gap-2">
          <Label htmlFor="name">Nombre</Label>
          <Input id="name" placeholder="Ej.: El Diario" aria-invalid={errors.name ? true : undefined} {...register("name")} className="h-10" />
          <FieldError message={errors.name?.message} />
        </div>
        <ChoiceCards name="type" legend="Tipo" options={TYPES} value="rss" onChange={() => undefined} />
        <div className="flex flex-col gap-2">
          <Label htmlFor="article_selector">Selector del artículo (opcional)</Label>
          <Input
            id="article_selector"
            placeholder=".article-body p"
            aria-describedby="selector-help"
            {...register("article_selector")}
            className="h-10 font-mono text-sm"
          />
          <p id="selector-help" className="text-sm text-muted-foreground">
            Solo lo usa el modo IA. Puedes dejarlo vacío y ajustarlo después con la prueba de extracción.
          </p>
          <FieldError message={errors.article_selector?.message} />
        </div>
      </section>

      <section className="flex flex-col gap-4 rounded-xl border border-border bg-card p-5 sm:p-6">
        <div>
          <h2 className="text-base font-semibold">Feeds</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Uno por sección. La sección se envía en el prompt del modo IA y ayuda a la regla de sección.
          </p>
        </div>
        <ul className="flex flex-col gap-3">
          {fields.map((field, index) => (
            <li key={field.id} className="flex items-start gap-2">
              <Controller
                control={control}
                name={`feeds.${index}`}
                render={({ field: feed }) => (
                  <FeedFields
                    idPrefix={`feed-${index}`}
                    url={feed.value.url}
                    section={feed.value.section ?? ""}
                    onChange={feed.onChange}
                    errors={{
                      url: errors.feeds?.[index]?.url?.message,
                      section: errors.feeds?.[index]?.section?.message,
                    }}
                  />
                )}
              />
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className="size-10 shrink-0"
                onClick={() => remove(index)}
                disabled={fields.length === 1}
                aria-label={`Quitar el feed ${index + 1}`}
              >
                <X />
              </Button>
            </li>
          ))}
        </ul>
        <FieldError message={errors.feeds?.message ?? errors.feeds?.root?.message} />
        <div>
          <Button type="button" variant="outline" className="h-10" onClick={() => append({ url: "", section: "" })}>
            <Plus /> Agregar otro feed
          </Button>
        </div>
      </section>

      <FormMessage error={serverError} />

      <div className="flex flex-wrap gap-2.5">
        <Button type="submit" className="h-10" disabled={isSubmitting}>
          {isSubmitting && <Loader2 className="animate-spin" />}
          {isSubmitting ? "Creando…" : "Crear fuente"}
        </Button>
        <Button asChild variant="outline" className="h-10">
          <Link href="/fuentes">Cancelar</Link>
        </Button>
      </div>
    </form>
  );
}
