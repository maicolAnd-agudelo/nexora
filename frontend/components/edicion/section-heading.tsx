type SectionHeadingProps = {
  kicker?: string;
  title: string;
  lead?: string;
};

/** Antetítulo, titular en serifa y entradilla, como en una página de periódico. */
export function SectionHeading({ kicker, title, lead }: SectionHeadingProps) {
  return (
    <div className="flex flex-col gap-3">
      {kicker && (
        <p className="text-xs font-semibold uppercase tracking-[0.12em] text-brick">{kicker}</p>
      )}
      <h1 className="font-serif text-4xl font-semibold leading-tight tracking-tight text-balance sm:text-5xl">
        {title}
      </h1>
      {lead && (
        <p className="max-w-3xl font-serif text-lg leading-relaxed text-muted-foreground sm:text-xl">
          {lead}
        </p>
      )}
    </div>
  );
}
