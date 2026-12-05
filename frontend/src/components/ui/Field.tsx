import { cn } from "@/lib/cn";
import { forwardRef, type InputHTMLAttributes, useId } from "react";

interface FieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string;
  hint?: string;
}

/** Accessible labelled input: label tied to input, error announced politely. */
export const Field = forwardRef<HTMLInputElement, FieldProps>(function Field(
  { label, error, hint, id, className, ...props },
  ref,
) {
  const autoId = useId();
  const inputId = id ?? autoId;
  const describedBy = error
    ? `${inputId}-error`
    : hint
      ? `${inputId}-hint`
      : undefined;

  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={inputId} className="text-[0.8rem] font-medium text-ink-secondary">
        {label}
      </label>
      <input
        ref={ref}
        id={inputId}
        aria-invalid={!!error}
        aria-describedby={describedBy}
        className={cn(
          "h-11 rounded-control bg-canvas px-3.5 text-sm text-ink",
          "border transition-colors placeholder:text-ink-muted",
          "focus:outline-none focus-visible:border-brand/60",
          error ? "border-danger/60" : "border-line-strong hover:border-ink-muted",
          className,
        )}
        {...props}
      />
      {error ? (
        <p id={`${inputId}-error`} className="text-[0.75rem] text-danger">
          {error}
        </p>
      ) : hint ? (
        <p id={`${inputId}-hint`} className="text-[0.75rem] text-ink-muted">
          {hint}
        </p>
      ) : null}
    </div>
  );
});
