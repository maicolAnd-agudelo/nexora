import { z } from "zod";

/**
 * Reglas de los formularios de fuentes, iguales a las del backend. Sirven en el
 * navegador y en las Server Actions.
 */

/** Texto opcional: vacío o solo espacios se guarda como null. */
const optionalText = (max: number, message: string) =>
  z
    .string()
    .nullish()
    .transform((value) => value?.trim() || null)
    .refine((value) => value === null || value.length <= max, message);

export const feedSchema = z.object({
  url: z
    .url({ protocol: /^https?$/, error: "Escribe la URL completa del feed (https://…)." })
    .trim()
    .max(2083, "La URL es demasiado larga."),
  section: optionalText(100, "La sección puede tener hasta 100 caracteres."),
});

export type FeedInput = z.input<typeof feedSchema>;
export type FeedValues = z.output<typeof feedSchema>;

export const sourceDetailsSchema = z.object({
  name: z.string().trim().min(1, "Escribe el nombre del medio."),
  article_selector: optionalText(500, "El selector puede tener hasta 500 caracteres."),
});

export type SourceDetailsInput = z.input<typeof sourceDetailsSchema>;
export type SourceDetailsValues = z.output<typeof sourceDetailsSchema>;

export const sourceCreateSchema = sourceDetailsSchema.extend({
  feeds: z.array(feedSchema).min(1, "Agrega al menos un feed."),
});

export type SourceCreateInput = z.input<typeof sourceCreateSchema>;
export type SourceCreateValues = z.output<typeof sourceCreateSchema>;

/** URL de una noticia para probar la extracción. */
export const articleUrlSchema = z
  .url({ protocol: /^https?$/, error: "Pega la URL completa de una noticia (https://…)." })
  .trim();
