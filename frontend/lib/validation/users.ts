import { z } from "zod";

/**
 * Reglas de los formularios de usuarios. Son las mismas que valida el backend
 * (Pydantic); aquí se repiten para avisar antes de enviar. Sirven en el navegador
 * y en las Server Actions.
 */

export const KEYWORD_MAX_LENGTH = 100;
export const KEYWORDS_MAX = 50;
export const PASSWORD_MIN = 12;
export const PASSWORD_MAX = 128;

const THRESHOLD_MESSAGE = "Escribe un umbral entre 1 y 100.";

const keyword = z
  .string()
  .trim()
  .min(1)
  .max(KEYWORD_MAX_LENGTH, `Cada palabra puede tener hasta ${KEYWORD_MAX_LENGTH} caracteres.`);

export const subscriptionSchema = z
  .object({
    keywords: z.array(keyword).max(KEYWORDS_MAX, `Máximo ${KEYWORDS_MAX} temas.`),
    exact_keywords: z.array(keyword).max(KEYWORDS_MAX, `Máximo ${KEYWORDS_MAX} nombres.`),
    // Sin valor por defecto: el administrador lo escribe siempre.
    threshold: z
      .number({ error: THRESHOLD_MESSAGE })
      .int(THRESHOLD_MESSAGE)
      .min(1, THRESHOLD_MESSAGE)
      .max(100, THRESHOLD_MESSAGE),
    mode: z.enum(["semantic", "ai"], { error: "Elige el modo." }),
  })
  .refine((value) => value.keywords.length + value.exact_keywords.length > 0, {
    message: "Agrega al menos un tema o un nombre exacto.",
    path: ["keywords"],
  });

export type SubscriptionInput = z.input<typeof subscriptionSchema>;
export type SubscriptionValues = z.output<typeof subscriptionSchema>;

/** Estado inicial de una suscripción nueva: el umbral empieza vacío. */
export const EMPTY_SUBSCRIPTION: SubscriptionInput = {
  keywords: [],
  exact_keywords: [],
  threshold: undefined as unknown as number,
  mode: undefined as unknown as "semantic",
};

export const passwordSchema = z
  .string()
  .min(PASSWORD_MIN, `La contraseña debe tener al menos ${PASSWORD_MIN} caracteres.`)
  .max(PASSWORD_MAX, `La contraseña puede tener hasta ${PASSWORD_MAX} caracteres.`);

export const userDetailsSchema = z.object({
  name: z.string().trim().min(1, "Escribe el nombre."),
  email: z.email("Escribe un correo válido.").trim().toLowerCase(),
});

export type UserDetailsValues = z.output<typeof userDetailsSchema>;

/**
 * Crear un usuario. Un administrador necesita contraseña y puede recibir o no el
 * correo; un suscriptor no tiene contraseña y siempre tiene suscripción.
 */
export const userCreateSchema = userDetailsSchema
  .extend({
    role: z.enum(["admin", "subscriber"], { error: "Elige el rol." }),
    password: z.string(),
    receivesEmail: z.boolean(),
    subscription: z.custom<SubscriptionInput>(),
  })
  .superRefine((value, ctx) => {
    if (value.role === "admin") {
      const password = passwordSchema.safeParse(value.password);
      if (!password.success) {
        ctx.addIssue({ code: "custom", path: ["password"], message: password.error.issues[0].message });
      }
    }

    if (value.role === "subscriber" || value.receivesEmail) {
      const subscription = subscriptionSchema.safeParse(value.subscription);
      if (!subscription.success) {
        for (const issue of subscription.error.issues) {
          ctx.addIssue({ code: "custom", path: ["subscription", ...issue.path], message: issue.message });
        }
      }
    }
  });

export type UserCreateInput = z.input<typeof userCreateSchema>;
