"use client";

import type { FieldErrors } from "react-hook-form";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ChoiceCards } from "@/components/users/choice-cards";
import { FieldError } from "@/components/users/field-error";
import { TagInput } from "@/components/users/tag-input";
import { MODE_DESCRIPTIONS, MODE_LABELS } from "@/lib/user-labels";
import {
  KEYWORDS_MAX,
  KEYWORD_MAX_LENGTH,
  type SubscriptionInput,
} from "@/lib/validation/users";

type SubscriptionFieldsProps = {
  value: SubscriptionInput;
  onChange: (value: SubscriptionInput) => void;
  errors?: FieldErrors<SubscriptionInput>;
};

const MODES = (["semantic", "ai"] as const).map((mode) => ({
  value: mode,
  label: MODE_LABELS[mode],
  description: MODE_DESCRIPTIONS[mode],
}));

/** Temas, nombres exactos, modo y umbral de una suscripción. */
export function SubscriptionFields({ value, onChange, errors }: SubscriptionFieldsProps) {
  const set = (patch: Partial<SubscriptionInput>) => onChange({ ...value, ...patch });
  const threshold = typeof value.threshold === "number" && !Number.isNaN(value.threshold)
    ? value.threshold
    : undefined;

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-2">
        <Label htmlFor="keywords">Temas</Label>
        <p id="keywords-help" className="text-sm text-muted-foreground">
          Se comparan por significado y también de forma literal. Ej.: inteligencia artificial, fútbol.
        </p>
        <TagInput
          id="keywords"
          value={value.keywords}
          onChange={(keywords) => set({ keywords })}
          max={KEYWORDS_MAX}
          maxLength={KEYWORD_MAX_LENGTH}
          placeholder="Agrega un tema"
          invalid={Boolean(errors?.keywords)}
          describedBy="keywords-help"
        />
        <FieldError message={errors?.keywords?.message ?? errors?.keywords?.root?.message} />
      </div>

      <div className="flex flex-col gap-2">
        <Label htmlFor="exact-keywords">Nombres exactos</Label>
        <p id="exact-help" className="text-sm text-muted-foreground">
          Equipos, personas o empresas. Solo coinciden si aparecen tal cual y no les aplica el umbral.
        </p>
        <TagInput
          id="exact-keywords"
          value={value.exact_keywords}
          onChange={(exact_keywords) => set({ exact_keywords })}
          max={KEYWORDS_MAX}
          maxLength={KEYWORD_MAX_LENGTH}
          placeholder="Agrega un nombre"
          invalid={Boolean(errors?.exact_keywords)}
          describedBy="exact-help"
        />
        <FieldError message={errors?.exact_keywords?.message ?? errors?.exact_keywords?.root?.message} />
      </div>

      <ChoiceCards
        name="mode"
        legend="Modo"
        options={MODES}
        value={value.mode}
        onChange={(mode) => set({ mode })}
        error={errors?.mode?.message}
      />

      <div className="flex flex-col gap-2">
        <Label htmlFor="threshold">Umbral</Label>
        <p id="threshold-help" className="text-sm text-muted-foreground">
          Una noticia llega si su puntaje para alguno de los temas es igual o mayor. El modo IA y el
          semántico puntúan distinto: revisa el umbral si cambias de modo.
        </p>
        <div className="flex items-center gap-4">
          <Input
            id="threshold"
            type="number"
            inputMode="numeric"
            min={1}
            max={100}
            step={1}
            placeholder="1–100"
            value={threshold ?? ""}
            onChange={(event) =>
              set({
                threshold:
                  event.target.value === ""
                    ? (undefined as unknown as number)
                    : Number(event.target.value),
              })
            }
            aria-invalid={errors?.threshold ? true : undefined}
            aria-describedby="threshold-help"
            className="h-10 w-24"
          />
          {threshold !== undefined && (
            <input
              type="range"
              min={1}
              max={100}
              value={threshold}
              onChange={(event) => set({ threshold: Number(event.target.value) })}
              aria-label="Ajustar el umbral"
              className="h-2 flex-1 cursor-pointer accent-primary"
            />
          )}
        </div>
        <FieldError message={errors?.threshold?.message} />
      </div>
    </div>
  );
}
