"use client";

import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { FieldError } from "@/components/users/field-error";

type FeedFieldsProps = {
  idPrefix: string;
  url: string;
  section: string;
  onChange: (value: { url: string; section: string }) => void;
  errors?: { url?: string; section?: string };
  disabled?: boolean;
};

/** URL del feed y su sección (opcional). */
export function FeedFields({ idPrefix, url, section, onChange, errors, disabled }: FeedFieldsProps) {
  return (
    <div className="grid min-w-0 flex-1 gap-3 sm:grid-cols-[minmax(0,1fr)_12rem]">
      <div className="flex min-w-0 flex-col gap-1.5">
        <Label htmlFor={`${idPrefix}-url`} className="sr-only">
          URL del feed
        </Label>
        <Input
          id={`${idPrefix}-url`}
          type="url"
          inputMode="url"
          placeholder="https://medio.com/rss/deportes.xml"
          value={url}
          disabled={disabled}
          onChange={(event) => onChange({ url: event.target.value, section })}
          aria-invalid={errors?.url ? true : undefined}
          className="h-10"
        />
        <FieldError message={errors?.url} />
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor={`${idPrefix}-section`} className="sr-only">
          Sección
        </Label>
        <Input
          id={`${idPrefix}-section`}
          placeholder="Sección (opcional)"
          value={section}
          disabled={disabled}
          onChange={(event) => onChange({ url, section: event.target.value })}
          aria-invalid={errors?.section ? true : undefined}
          className="h-10"
        />
        <FieldError message={errors?.section} />
      </div>
    </div>
  );
}
