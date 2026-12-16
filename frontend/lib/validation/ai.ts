import { z } from "zod";

/** Reglas de los formularios de IA, iguales a las de AIConfigUpdate y AITestRequest. */

const int = (min: number, max: number, label: string) =>
  z
    .number({ error: `${label}: escribe un número entre ${min} y ${max}.` })
    .int(`${label}: debe ser un número entero.`)
    .min(min, `${label}: mínimo ${min}.`)
    .max(max, `${label}: máximo ${max}.`);

export const aiConfigSchema = z.object({
  base_url: z
    .string()
    .nullish()
    .transform((value) => value?.trim().replace(/\/+$/, "") || null)
    .refine((value) => value === null || /^https?:\/\/\S+$/.test(value), {
      message: "Escribe la URL completa de Ollama, por ejemplo http://192.168.1.10:11434.",
    }),
  model: z.string().trim().min(1, "Escribe o elige el modelo."),
  timeout_seconds: int(10, 1800, "Tiempo límite"),
  context_tokens: int(1024, 131072, "Contexto"),
  candidates_per_keyword: int(1, 50, "Candidatos por palabra"),
  articles_per_summary: int(1, 20, "Noticias por resumen"),
  max_chars_per_article: int(200, 20000, "Caracteres por noticia"),
  section_match_floor: int(0, 100, "Regla de sección"),
});

export type AIConfigInput = z.input<typeof aiConfigSchema>;
export type AIConfigValues = z.output<typeof aiConfigSchema>;

export const aiTestSchema = z.object({
  keyword: z.string().trim().min(1, "Escribe la palabra que quieres probar.").max(100),
  threshold: int(1, 100, "Umbral"),
  model: z
    .string()
    .nullish()
    .transform((value) => value?.trim() || null),
  summarize: z.boolean(),
});

export type AITestInput = z.input<typeof aiTestSchema>;
export type AITestValues = z.output<typeof aiTestSchema>;
