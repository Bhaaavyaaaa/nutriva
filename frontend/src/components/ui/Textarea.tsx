import { cn } from "@/lib/cn";
import { type TextareaHTMLAttributes, useId } from "react";

interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
  hint?: string;
}

export function Textarea({ label, hint, id, className, ...props }: TextareaProps) {
  const autoId = useId();
  const fieldId = id ?? autoId;
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={fieldId} className="text-[0.8rem] font-medium text-ink-secondary">
        {label}
      </label>
      <textarea
        id={fieldId}
        rows={3}
        className={cn(
          "rounded-control border border-line-strong bg-canvas px-3.5 py-2.5 text-sm text-ink",
          "placeholder:text-ink-muted focus:outline-none focus-visible:border-brand/60",
          "resize-none",
          className,
        )}
        {...props}
      />
      {hint && <p className="text-[0.75rem] text-ink-muted">{hint}</p>}
    </div>
  );
}
