import { useId, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes } from "react";
import { Link, useInRouterContext, useLocation } from "react-router-dom";
import { Icon, type IconName } from "../layout/icons";
import { navFor } from "../layout/nav";
import { SOURCE_LABEL } from "../../utils/format";

type BtnVariant = "primary" | "secondary" | "quiet" | "danger";
const btn: Record<BtnVariant, string> = {
  primary: "bg-leaf text-white hover:bg-leaf-deep disabled:bg-ink-soft/50",
  secondary: "bg-panel text-leaf-deep border border-leaf/40 hover:border-leaf hover:bg-leaf-pale",
  quiet: "text-leaf-deep hover:bg-leaf-pale",
  danger: "bg-panel text-danger border border-danger/40 hover:bg-danger-pale",
};

export function Button({ variant = "primary", busy, children, className = "", ...rest }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: BtnVariant; busy?: boolean }) {
  return (
    <button
      {...rest}
      disabled={rest.disabled || busy}
      aria-busy={busy || undefined}
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-ctl px-4 py-2 font-bold transition-colors disabled:cursor-not-allowed ${btn[variant]} ${className}`}
    >
      {busy && <Spinner small />}
      {children}
    </button>
  );
}

export function LinkButton({ to, variant = "primary", children, className = "" }:
  { to: string; variant?: BtnVariant; children: ReactNode; className?: string }) {
  return (
    <Link to={to} className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-ctl px-4 py-2 font-bold transition-colors ${btn[variant]} ${className}`}>
      {children}
    </Link>
  );
}

interface FieldProps { label: string; hint?: ReactNode; error?: string; unit?: string }

export function Field({ label, hint, error, unit, className = "", ...rest }: FieldProps & InputHTMLAttributes<HTMLInputElement>) {
  const id = useId();
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1 block font-bold">
        {label}
        {unit && <span className="font-normal text-ink-soft"> ({unit})</span>}
        {rest.required && <span className="sr-only"> (required)</span>}
      </label>
      <input
        id={id}
        {...rest}
        aria-invalid={!!error || undefined}
        aria-describedby={hint || error ? `${id}-d` : undefined}
        className="min-h-11 w-full rounded-ctl border border-line bg-panel px-3 py-2 text-ink placeholder:text-ink-soft/70 hover:border-ink-soft/50 aria-invalid:border-danger"
      />
      {(hint || error) && (
        <p id={`${id}-d`} className={`mt-1 text-sm ${error ? "text-danger" : "text-ink-soft"}`}>{error ?? hint}</p>
      )}
    </div>
  );
}

export function Select({ label, hint, children, className = "", ...rest }:
  { label: string; hint?: ReactNode } & SelectHTMLAttributes<HTMLSelectElement>) {
  const id = useId();
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1 block font-bold">{label}</label>
      <select id={id} {...rest} aria-describedby={hint ? `${id}-d` : undefined}
        className="ui-select min-h-11 w-full rounded-ctl border border-line bg-panel py-2 pr-10 pl-3 text-ink hover:border-ink-soft/50">
        {children}
      </select>
      {hint && <p id={`${id}-d`} className="mt-1 text-sm text-ink-soft">{hint}</p>}
    </div>
  );
}

export function Checkbox({ label, hint, ...rest }: { label: string; hint?: string } & InputHTMLAttributes<HTMLInputElement>) {
  const id = useId();
  return (
    <div className="flex items-start gap-3">
      <input id={id} type="checkbox" {...rest} className="mt-1 size-5 accent-leaf" />
      <label htmlFor={id}>
        <span className="font-bold">{label}</span>
        {hint && <span className="block text-sm text-ink-soft">{hint}</span>}
      </label>
    </div>
  );
}

export function Spinner({ small }: { small?: boolean }) {
  return <span aria-hidden className={`inline-block animate-spin rounded-full border-2 border-current border-r-transparent ${small ? "size-4" : "size-6"}`} />;
}

export function Loading({ label = "Loading" }: { label?: string }) {
  return (
    <div role="status" className="flex items-center gap-3 py-8 text-ink-soft">
      <Spinner /> <span>{label}…</span>
    </div>
  );
}

type Tone = "info" | "success" | "caution" | "danger";
const toneCls: Record<Tone, string> = {
  info: "bg-water-pale border-water/40",
  success: "bg-leaf-pale border-leaf/40",
  caution: "bg-caution-pale border-caution/40",
  danger: "bg-danger-pale border-danger/40",
};
const toneIcon: Record<Tone, string> = { info: "i", success: "✓", caution: "!", danger: "×" };
const toneWord: Record<Tone, string> = { info: "Note", success: "Done", caution: "Check", danger: "Problem" };

export function Notice({ tone = "info", title, children }: { tone?: Tone; title?: string; children?: ReactNode }) {
  return (
    <div role={tone === "danger" ? "alert" : "note"} className={`flex gap-3 rounded-panel border px-4 py-3 ${toneCls[tone]}`}>
      <span aria-hidden className="num mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-panel text-sm font-bold">{toneIcon[tone]}</span>
      <div className="min-w-0">
        <span className="sr-only">{toneWord[tone]}: </span>
        {title && <p className="font-bold">{title}</p>}
        {children && <div className="text-[0.95rem]">{children}</div>}
      </div>
    </div>
  );
}

export function ErrorNotice({ error, onRetry }: { error: string | null; onRetry?: () => void }) {
  if (!error) return null;
  return (
    <Notice tone="danger" title={error}>
      {onRetry && <button onClick={onRetry} className="mt-1 font-bold underline underline-offset-2">Try again</button>}
    </Notice>
  );
}

export function Panel({ title, action, children, className = "" }: { title?: ReactNode; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-panel border border-line bg-panel p-4 shadow-[0_1px_2px_rgba(23,48,31,0.04),0_6px_18px_-10px_rgba(23,48,31,0.12)] sm:p-6 ${className}`}>
      {(title || action) && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          {typeof title === "string" ? <h2>{title}</h2> : title}
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

function PageMark({ icon, children }: { icon?: IconName; children: ReactNode }) {
  const entry = navFor(useLocation().pathname);
  const name = icon ?? entry?.icon;
  return (
    <div className="flex items-start gap-4">
      {name && (
        <span aria-hidden className="page-icon hidden size-12 shrink-0 items-center justify-center rounded-panel sm:flex">
          <Icon name={name} className="size-6" />
        </span>
      )}
      <div className="min-w-0">
        {entry && entry.to !== "/" && <p className="page-eyebrow mb-1">{entry.group}</p>}
        {children}
      </div>
    </div>
  );
}

export function PageHeader({ title, intro, action, icon }: { title: string; intro?: ReactNode; action?: ReactNode; icon?: IconName }) {
  const inRouter = useInRouterContext();
  const text = (
    <>
      <h1>{title}</h1>
      {intro && <p className="mt-2.5 text-[1.05rem] leading-relaxed text-ink-soft">{intro}</p>}
    </>
  );
  return (
    <header className="mb-8 flex flex-wrap items-end justify-between gap-x-6 gap-y-4 border-b border-line pb-7">
      <div className="max-w-3xl">{inRouter ? <PageMark icon={icon}>{text}</PageMark> : text}</div>
      {action && <div className="flex flex-wrap gap-2">{action}</div>}
    </header>
  );
}

export function EmptyState({ title, children, action, icon = "planting" }: { title: string; children?: ReactNode; action?: ReactNode; icon?: IconName }) {
  return (
    <div className="empty-state rounded-panel border border-dashed border-leaf/35 px-6 py-12 text-center">
      <span aria-hidden className="mx-auto mb-4 flex size-14 items-center justify-center rounded-full bg-leaf-pale text-leaf">
        <Icon name={icon} className="size-7" />
      </span>
      <p className="font-display text-lg font-bold" style={{ fontStretch: "88%" }}>{title}</p>
      {children && <p className="mx-auto mt-1.5 max-w-md text-ink-soft">{children}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

const srcCls: Record<string, string> = {
  laboratory: "bg-leaf-pale text-leaf-deep border-leaf/30",
  user_entered: "bg-panel text-ink border-line",
  external_estimate: "bg-maize-pale text-caution border-maize/50",
  observed: "bg-water-pale text-water border-water/30",
  forecast: "bg-water-pale text-water border-dashed border-water/50",
};

/** Data provenance tag: distinguishes measured, entered, estimated, observed and forecast values (FR-014/054). */
export function SourceTag({ type, title }: { type: string; title?: string }) {
  return (
    <span title={title} className={`inline-block whitespace-nowrap rounded-full border px-2 py-0.5 text-xs font-bold ${srcCls[type] ?? srcCls.user_entered}`}>
      {SOURCE_LABEL[type] ?? type}
    </span>
  );
}

export function List({ items, tone }: { items?: string[]; tone?: Tone }) {
  if (!items?.length) return null;
  return (
    <ul className={`list-disc space-y-1.5 pl-5 leading-relaxed ${tone === "caution" ? "marker:text-caution" : "marker:text-leaf"}`}>
      {items.map((x) => <li key={x}>{x}</li>)}
    </ul>
  );
}

/** Warnings, missing data and limitations — always shown, never hidden (FR-030, FR-046, DE-008). */
export function Caveats({ warnings, missing, limitations }: { warnings?: string[]; missing?: string[]; limitations?: string[] }) {
  if (!warnings?.length && !missing?.length && !limitations?.length) return null;
  return (
    <div className="space-y-3">
      {!!warnings?.length && <Notice tone="caution" title="Things to check"><List items={warnings} tone="caution" /></Notice>}
      {!!missing?.length && <Notice tone="info" title="Missing information"><p>Adding this would make the result more reliable:</p><List items={missing} /></Notice>}
      {!!limitations?.length && (
        <details className="rounded-panel border border-line bg-panel px-4 py-3">
          <summary className="cursor-pointer font-bold">Limitations of this result</summary>
          <div className="mt-2"><List items={limitations} /></div>
        </details>
      )}
    </div>
  );
}

export function Sources({ sources, method }: { sources?: { source: string; retrieved_at: string; data_type: string; period?: string }[]; method?: string }) {
  if (!sources?.length && !method) return null;
  return (
    <div className="mt-4 border-t border-line pt-3 text-sm text-ink-soft">
      {sources?.map((s) => (
        <p key={s.source + s.data_type} className="flex flex-wrap items-center gap-2">
          <SourceTag type={s.data_type} />
          <span>{s.source}{s.period ? `, ${s.period}` : ""}, retrieved {new Date(s.retrieved_at).toLocaleDateString()}</span>
        </p>
      ))}
      {method && <p className="mt-1">Method: <code className="text-ink">{method}</code></p>}
    </div>
  );
}

/** Score with a text label so status never relies on colour alone (NFR-014). */
export function ScoreMeter({ score, label, max = 100 }: { score: number | null | undefined; label: string; max?: number }) {
  const has = score !== null && score !== undefined;
  const pct = has ? Math.max(0, Math.min(100, (score / max) * 100)) : 0;
  const word = !has ? "Not available" : pct >= 75 ? "Good" : pct >= 55 ? "Fair" : pct >= 40 ? "Weak" : "Poor";
  const color = !has ? "bg-line" : pct >= 75 ? "bg-leaf" : pct >= 55 ? "bg-maize" : pct >= 40 ? "bg-caution" : "bg-danger";
  return (
    <div>
      <div className="flex items-baseline justify-between gap-2">
        <span className="font-bold">{label}</span>
        <span className="text-sm"><span className="num text-base font-bold">{has ? Math.round(score) : "—"}</span>{has && <span className="text-ink-soft">/{max}</span>} <span className="text-ink-soft">{word}</span></span>
      </div>
      <div className="mt-1 h-2.5 overflow-hidden rounded-full bg-ground" role="meter" aria-label={label} aria-valuenow={has ? Math.round(score) : undefined} aria-valuemin={0} aria-valuemax={max} aria-valuetext={has ? `${Math.round(score)} of ${max}, ${word}` : "Not available"}>
        <div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

export function Disclaimer({ children }: { children?: ReactNode }) {
  return (
    <p className="mt-6 text-sm text-ink-soft">
      {children ?? "AgroMind gives decision support, not guarantees. For high-impact or uncertain decisions, talk to an agricultural extension officer."}
    </p>
  );
}
