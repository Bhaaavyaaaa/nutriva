import { cn } from "@/lib/cn";

/** Full-page centered loading state used while auth/session resolves. */
export function FullPageLoader({ label = "Loading" }: { label?: string }) {
  return (
    <div className="grid min-h-dvh place-items-center bg-canvas">
      <div className="flex flex-col items-center gap-3">
        <span
          className="h-6 w-6 animate-spin rounded-full border-2 border-line-strong border-t-brand"
          aria-hidden
        />
        <span className="text-sm text-ink-muted">{label}…</span>
      </div>
    </div>
  );
}

/** Inline empty-state block. Every feature area uses this instead of a blank panel. */
export function EmptyState({
  icon,
  title,
  description,
  className,
}: {
  icon?: React.ReactNode;
  title: string;
  description?: string;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center gap-2 rounded-card border border-dashed border-line-strong px-6 py-10 text-center",
        className,
      )}
    >
      {icon && <div className="text-ink-muted">{icon}</div>}
      <p className="text-sm font-medium text-ink">{title}</p>
      {description && (
        <p className="max-w-sm text-[0.8rem] text-ink-muted">{description}</p>
      )}
    </div>
  );
}

/** Inline error block with a retry action - used instead of a blank page. */
export function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-card border border-danger/30 bg-danger/5 px-6 py-10 text-center">
      <p className="text-sm font-medium text-ink">Something went wrong</p>
      <p className="max-w-sm text-[0.8rem] text-ink-muted">{message}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="rounded-pill bg-elevated px-4 py-1.5 text-[0.8rem] text-ink hover:bg-line"
        >
          Try again
        </button>
      )}
    </div>
  );
}
