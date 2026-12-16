"use client";

import { cn } from "@/lib/utils";

type Option<T extends string> = { value: T; label: string; description: string; disabled?: boolean };

type ChoiceCardsProps<T extends string> = {
  name: string;
  legend: string;
  options: Option<T>[];
  value: T | undefined;
  onChange: (value: T) => void;
  error?: string;
};

/** Opciones excluyentes (radio) en tarjetas con una línea de explicación. */
export function ChoiceCards<T extends string>({
  name,
  legend,
  options,
  value,
  onChange,
  error,
}: ChoiceCardsProps<T>) {
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="pb-2 text-sm font-medium">{legend}</legend>
      <div className="grid gap-3 sm:grid-cols-2">
        {options.map((option) => (
          <label
            key={option.value}
            className={cn(
              "flex cursor-pointer gap-3 rounded-lg border border-input bg-card p-3.5 transition-colors hover:bg-muted/60",
              value === option.value && "border-primary bg-accent/60 ring-1 ring-primary",
              option.disabled && "cursor-not-allowed opacity-60 hover:bg-card",
            )}
          >
            <input
              type="radio"
              name={name}
              value={option.value}
              checked={value === option.value}
              disabled={option.disabled}
              onChange={() => onChange(option.value)}
              className="mt-0.5 size-4 accent-primary"
            />
            <span className="flex flex-col gap-0.5">
              <span className="text-sm font-semibold">{option.label}</span>
              <span className="text-sm text-muted-foreground">{option.description}</span>
            </span>
          </label>
        ))}
      </div>
      {error && <p className="text-sm text-destructive">{error}</p>}
    </fieldset>
  );
}
