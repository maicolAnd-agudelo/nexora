"use client";

import { useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { ChevronDown, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { FieldError } from "@/components/users/field-error";
import { FormMessage } from "@/components/users/form-message";
import { saveAIConfigAction } from "@/lib/actions/ai";
import { aiConfigSchema, type AIConfigInput, type AIConfigValues } from "@/lib/validation/ai";

type NumberField = {
  name: Exclude<keyof AIConfigValues, "base_url" | "model">;
  label: string;
  help: string;
  min: number;
  max: number;
  unit?: string;
};

const ADVANCED: NumberField[] = [
  { name: "timeout_seconds", label: "Tiempo límite por llamada", help: "Cuánto se espera cada respuesta de Ollama. Conectar tiene su propio límite de 10 s.", min: 10, max: 1800, unit: "s" },
  { name: "context_tokens", label: "Contexto", help: "Tokens que el modelo lee de una vez. Más contexto usa más memoria de la GPU.", min: 1024, max: 131072, unit: "tokens" },
  { name: "candidates_per_keyword", label: "Candidatos por palabra", help: "Titulares que la preselección semántica pasa a la IA, además de las coincidencias literales.", min: 1, max: 50 },
  { name: "articles_per_summary", label: "Noticias por resumen", help: "Cuántas de las mejores noticias de cada tema se leen para escribir el resumen.", min: 1, max: 20 },
  { name: "max_chars_per_article", label: "Caracteres por noticia", help: "Recorte del texto de cada noticia antes de enviarlo al modelo.", min: 200, max: 20000 },
  { name: "section_match_floor", label: "Regla de sección", help: "Puntaje mínimo cuando el tema coincide con la sección del medio (ej. fútbol en Deportes). 0 la desactiva.", min: 0, max: 100 },
];

type Props = { defaults: AIConfigInput; availableModels: string[] };

/** URL, modelo y ajustes del modo IA (PUT /ai/config). */
export function AIConfigForm({ defaults, availableModels }: Props) {
  const [message, setMessage] = useState<{ error?: string; success?: string }>({});
  const { register, control, handleSubmit, reset, setValue, formState } = useForm<
    AIConfigInput,
    unknown,
    AIConfigValues
  >({ resolver: zodResolver(aiConfigSchema), defaultValues: defaults });
  const { errors, isSubmitting, isDirty } = formState;
  const model = useWatch({ control, name: "model" });

  const onSubmit = handleSubmit(async (values) => {
    setMessage({});
    const result = await saveAIConfigAction(values);
    if (result.ok) {
      reset({ ...values, base_url: values.base_url ?? "" });
      setMessage({ success: "Configuración guardada. Se usa desde el próximo cálculo." });
    } else {
      setMessage({ error: result.error });
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-5">
      <div className="grid gap-5 sm:grid-cols-2">
        <div className="flex flex-col gap-2">
          <Label htmlFor="base_url">URL de Ollama</Label>
          <Input id="base_url" type="url" inputMode="url" placeholder="http://192.168.1.10:11434" aria-invalid={errors.base_url ? true : undefined} {...register("base_url")} className="h-10 font-mono text-sm" />
          <FieldError message={errors.base_url?.message} />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="model">Modelo</Label>
          <Input id="model" list="installed-models" aria-invalid={errors.model ? true : undefined} {...register("model")} className="h-10 font-mono text-sm" />
          <datalist id="installed-models">
            {availableModels.map((name) => (
              <option key={name} value={name} />
            ))}
          </datalist>
          {availableModels.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {availableModels.map((name) => (
                <button
                  key={name}
                  type="button"
                  onClick={() => setValue("model", name, { shouldDirty: true, shouldValidate: true })}
                  className={
                    name === model
                      ? "rounded-md border border-primary bg-accent px-2 py-1 font-mono text-xs text-accent-foreground"
                      : "rounded-md border border-input bg-card px-2 py-1 font-mono text-xs hover:bg-muted"
                  }
                >
                  {name}
                </button>
              ))}
            </div>
          )}
          <FieldError message={errors.model?.message} />
        </div>
      </div>

      <details className="group rounded-lg border border-border">
        <summary className="flex min-h-11 cursor-pointer list-none items-center gap-2 px-4 text-sm font-medium [&::-webkit-details-marker]:hidden">
          <ChevronDown aria-hidden="true" className="size-4 text-muted-foreground transition-transform group-open:rotate-180" />
          Ajustes avanzados
        </summary>
        <div className="grid gap-5 border-t border-border p-4 sm:grid-cols-2">
          {ADVANCED.map((field) => (
            <div key={field.name} className="flex flex-col gap-1.5">
              <Label htmlFor={field.name}>{field.label}</Label>
              <div className="flex items-center gap-2">
                <Input
                  id={field.name}
                  type="number"
                  inputMode="numeric"
                  min={field.min}
                  max={field.max}
                  aria-invalid={errors[field.name] ? true : undefined}
                  aria-describedby={`${field.name}-help`}
                  {...register(field.name, { valueAsNumber: true })}
                  className="h-10 w-32"
                />
                {field.unit && <span className="text-sm text-muted-foreground">{field.unit}</span>}
              </div>
              <p id={`${field.name}-help`} className="text-xs text-muted-foreground">
                {field.help} Entre {field.min} y {field.max}.
              </p>
              <FieldError message={errors[field.name]?.message} />
            </div>
          ))}
        </div>
      </details>

      <FormMessage error={message.error} success={message.success} />
      <div>
        <Button type="submit" className="h-10" disabled={isSubmitting || !isDirty}>
          {isSubmitting && <Loader2 className="animate-spin" />}
          Guardar configuración
        </Button>
      </div>
    </form>
  );
}
