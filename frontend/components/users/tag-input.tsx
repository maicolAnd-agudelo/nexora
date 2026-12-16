"use client";

import { useId, useState, type ClipboardEvent, type KeyboardEvent } from "react";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";

type TagInputProps = {
  id: string;
  value: string[];
  onChange: (value: string[]) => void;
  max: number;
  maxLength: number;
  placeholder?: string;
  invalid?: boolean;
  describedBy?: string;
};

const normalize = (text: string) => text.trim().toLocaleLowerCase("es");

/**
 * Campo de etiquetas: se escribe una palabra y se agrega con Enter o coma. No
 * admite repetidas (sin importar mayúsculas). Al pegar "a, b, c" se agregan las
 * tres. Retroceso con el campo vacío quita la última.
 */
export function TagInput({
  id,
  value,
  onChange,
  max,
  maxLength,
  placeholder,
  invalid,
  describedBy,
}: TagInputProps) {
  const [draft, setDraft] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const noticeId = useId();
  const full = value.length >= max;

  function add(raw: string) {
    const words = raw.split(",").map((word) => word.trim()).filter(Boolean);
    if (words.length === 0) return;

    const next = [...value];
    const seen = new Set(next.map(normalize));
    let skipped: string | null = null;
    for (const word of words) {
      if (next.length >= max) {
        skipped = `Máximo ${max}.`;
        break;
      }
      if (word.length > maxLength) {
        skipped = `"${word.slice(0, 20)}…" supera los ${maxLength} caracteres.`;
        continue;
      }
      if (seen.has(normalize(word))) {
        skipped = `"${word}" ya está en la lista.`;
        continue;
      }
      seen.add(normalize(word));
      next.push(word);
    }
    setNotice(skipped);
    setDraft("");
    if (next.length !== value.length) onChange(next);
  }

  function remove(index: number) {
    onChange(value.filter((_, position) => position !== index));
    setNotice(null);
  }

  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Enter" || event.key === ",") {
      event.preventDefault();
      add(draft);
    } else if (event.key === "Backspace" && draft === "" && value.length > 0) {
      remove(value.length - 1);
    }
  }

  function onPaste(event: ClipboardEvent<HTMLInputElement>) {
    const text = event.clipboardData.getData("text");
    if (text.includes(",")) {
      event.preventDefault();
      add(`${draft}${text}`);
    }
  }

  return (
    <div className="flex flex-col gap-1.5">
      <div
        className={cn(
          "flex min-h-11 flex-wrap items-center gap-1.5 rounded-md border border-input bg-card px-2 py-1.5 shadow-xs focus-within:border-ring focus-within:ring-[3px] focus-within:ring-ring/50",
          invalid && "border-destructive",
        )}
      >
        {value.map((word, index) => (
          <span
            key={`${word}-${index}`}
            className="inline-flex items-center gap-1 rounded-md bg-secondary py-1 pr-1 pl-2.5 text-sm text-secondary-foreground"
          >
            {word}
            <button
              type="button"
              onClick={() => remove(index)}
              aria-label={`Quitar ${word}`}
              className="flex size-6 items-center justify-center rounded text-muted-foreground hover:bg-background hover:text-foreground"
            >
              <X aria-hidden="true" className="size-3.5" />
            </button>
          </span>
        ))}
        <input
          id={id}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={onKeyDown}
          onPaste={onPaste}
          onBlur={() => add(draft)}
          disabled={full}
          maxLength={maxLength}
          placeholder={full ? `Llegaste al máximo de ${max}` : placeholder}
          aria-invalid={invalid || undefined}
          aria-describedby={[describedBy, notice ? noticeId : null].filter(Boolean).join(" ") || undefined}
          className="min-w-40 flex-1 bg-transparent px-1 py-1 text-base outline-none placeholder:text-muted-foreground md:text-sm"
        />
      </div>
      <div className="flex justify-between gap-3 text-xs text-muted-foreground">
        <span id={noticeId} aria-live="polite" className={cn(notice && "text-warning")}>
          {notice ?? "Escribe y presiona Enter o coma para agregar."}
        </span>
        <span className="tabular-nums">
          {value.length}/{max}
        </span>
      </div>
    </div>
  );
}
