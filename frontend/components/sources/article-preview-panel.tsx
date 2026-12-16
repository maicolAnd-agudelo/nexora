"use client";

import { useState, useTransition } from "react";
import { FileSearch, Loader2, Save } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { StatusBadge } from "@/components/status-badge";
import { FormMessage } from "@/components/users/form-message";
import { previewArticleAction, saveSelectorAction } from "@/lib/actions/sources";
import type { ActionResult } from "@/lib/actions/result";
import type { components } from "@/lib/api/schema";
import { formatNumber } from "@/lib/format";
import { METHOD_LABELS } from "@/lib/source-labels";
import { cn } from "@/lib/utils";

type ArticlePreview = components["schemas"]["ArticlePreview"];
type Mode = "saved" | "custom" | "none";

type Props = {
  sourceId: string;
  savedSelector: string | null;
  /** Titulares de hoy de este medio, para elegir una URL sin buscarla. */
  headlines: { title: string; url: string }[];
};

const PREVIEW_CHARS = 1500;

/**
 * Prueba la extracción del texto de una noticia sin guardar nada. Se puede probar
 * el selector guardado, otro escrito aquí o ninguno, y guardar el que funcione.
 */
export function ArticlePreviewPanel({ sourceId, savedSelector, headlines }: Props) {
  const [url, setUrl] = useState(headlines[0]?.url ?? "");
  const [mode, setMode] = useState<Mode>(savedSelector ? "saved" : "custom");
  const [selector, setSelector] = useState(savedSelector ?? "");
  const [result, setResult] = useState<ActionResult<ArticlePreview> | null>(null);
  const [saveMessage, setSaveMessage] = useState<{ error?: string; success?: string }>({});
  const [pending, startTransition] = useTransition();
  const [saving, startSaving] = useTransition();

  function test() {
    setSaveMessage({});
    startTransition(async () => setResult(await previewArticleAction(sourceId, url, mode, selector)));
  }

  // Ofrece guardar lo probado si funcionó y es distinto de lo guardado: un selector
  // solo si fue él quien encontró el texto; "sin selector" si hubo algún texto.
  const tested = result?.ok ? result.data : null;
  const testedSelector = tested?.selector ?? null;
  const worked = testedSelector ? tested?.method === "selector" : Boolean(tested?.method);
  const canSave =
    tested !== null && worked && mode !== "saved" && testedSelector !== (savedSelector ?? null);

  function save() {
    startSaving(async () => {
      const response = await saveSelectorAction(sourceId, testedSelector);
      setSaveMessage(
        response.ok
          ? { success: testedSelector ? "Selector guardado." : "Selector quitado: se usará la extracción automática." }
          : { error: response.error },
      );
    });
  }

  const modes: { value: Mode; label: string; hint: string; mono?: boolean; disabled?: boolean }[] = [
    {
      value: "saved",
      label: "El guardado",
      hint: savedSelector ?? "Este medio no tiene selector",
      mono: Boolean(savedSelector),
      disabled: !savedSelector,
    },
    { value: "custom", label: "Otro selector", hint: "Escríbelo abajo; no se guarda al probar" },
    { value: "none", label: "Sin selector", hint: "JSON-LD y extracción automática" },
  ];

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-col gap-2">
        <Label htmlFor="preview-url">Noticia</Label>
        {headlines.length > 0 && (
          <select
            aria-label="Elegir un titular de hoy"
            value={headlines.some((item) => item.url === url) ? url : ""}
            onChange={(event) => event.target.value && setUrl(event.target.value)}
            className="h-10 w-full rounded-md border border-input bg-card px-3 text-sm"
          >
            <option value="">Elige un titular de hoy de este medio…</option>
            {headlines.map((item) => (
              <option key={item.url} value={item.url}>
                {item.title}
              </option>
            ))}
          </select>
        )}
        <Input
          id="preview-url"
          type="url"
          inputMode="url"
          value={url}
          onChange={(event) => setUrl(event.target.value)}
          placeholder="https://medio.com/seccion/la-noticia"
          className="h-10"
        />
      </div>

      <fieldset className="flex flex-col gap-2">
        <legend className="pb-2 text-sm font-medium">Probar con</legend>
        <div className="grid gap-2 sm:grid-cols-3">
          {modes.map((option) => (
            <label
              key={option.value}
              className={cn(
                "flex cursor-pointer gap-2.5 rounded-lg border border-input bg-card p-3",
                mode === option.value && "border-primary bg-accent/60 ring-1 ring-primary",
                option.disabled && "cursor-not-allowed opacity-60",
              )}
            >
              <input
                type="radio"
                name="selector-mode"
                checked={mode === option.value}
                disabled={option.disabled}
                onChange={() => setMode(option.value)}
                className="mt-0.5 size-4 accent-primary"
              />
              <span className="flex min-w-0 flex-col">
                <span className="text-sm font-semibold">{option.label}</span>
                <span className={cn("truncate text-xs text-muted-foreground", option.mono && "font-mono")}>{option.hint}</span>
              </span>
            </label>
          ))}
        </div>
      </fieldset>

      {mode === "custom" && (
        <div className="flex flex-col gap-2">
          <Label htmlFor="custom-selector">Selector</Label>
          <Input
            id="custom-selector"
            value={selector}
            onChange={(event) => setSelector(event.target.value)}
            placeholder=".article-body p"
            className="h-10 font-mono text-sm"
          />
        </div>
      )}

      <div>
        <Button className="h-10" disabled={pending || !url.trim()} onClick={test}>
          {pending ? <Loader2 className="animate-spin" /> : <FileSearch />}
          {pending ? "Descargando la noticia…" : "Probar la extracción"}
        </Button>
      </div>

      {result && !result.ok && <FormMessage error={result.error} />}

      {tested && (
        <div className="flex flex-col gap-3 rounded-lg border border-border p-4">
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge
              label={tested.method ? METHOD_LABELS[tested.method] : "Sin texto"}
              tone={tested.method === "selector" ? "success" : tested.method ? "info" : "danger"}
            />
            {tested.partial && <StatusBadge label="Parcial (contenido restringido)" tone="warning" />}
            <span className="text-sm text-muted-foreground">
              {formatNumber(tested.chars)} caracteres
              {tested.status_code !== null && ` · HTTP ${tested.status_code}`}
            </span>
          </div>

          {mode !== "none" && tested.selector && tested.method !== "selector" && tested.method !== null && (
            <p className="text-sm text-warning">
              El selector no encontró texto y se usó {METHOD_LABELS[tested.method].toLowerCase()}.
            </p>
          )}
          {tested.error && <FormMessage error={tested.error} />}

          {tested.text && (
            <div className="max-h-80 overflow-y-auto rounded-md bg-muted/60 p-3 text-sm leading-relaxed whitespace-pre-line">
              {tested.text.slice(0, PREVIEW_CHARS)}
              {tested.text.length > PREVIEW_CHARS && (
                <span className="text-muted-foreground">… ({formatNumber(tested.text.length - PREVIEW_CHARS)} caracteres más)</span>
              )}
            </div>
          )}

          {canSave && (
            <div className="flex flex-wrap items-center gap-3 border-t border-border pt-3">
              <Button variant="outline" className="h-10" disabled={saving} onClick={save}>
                {saving ? <Loader2 className="animate-spin" /> : <Save />}
                {testedSelector ? "Guardar este selector" : "Quitar el selector guardado"}
              </Button>
              <span className="font-mono text-xs text-muted-foreground">
                {savedSelector ?? "sin selector"} → {testedSelector ?? "sin selector"}
              </span>
            </div>
          )}
          <FormMessage error={saveMessage.error} success={saveMessage.success} />
        </div>
      )}
    </div>
  );
}
