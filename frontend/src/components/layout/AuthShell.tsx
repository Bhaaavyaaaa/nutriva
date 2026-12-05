import { Logo } from "@/components/ui/Logo";

/** Centered split-free auth layout with a calm brand statement. */
export function AuthShell({
  title,
  subtitle,
  children,
  footer,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
  footer: React.ReactNode;
}) {
  return (
    <div className="grid min-h-dvh place-items-center px-4 py-10">
      <div className="w-full max-w-sm">
        <div className="mb-8 flex flex-col items-center text-center">
          <Logo showTagline />
        </div>

        <div className="rounded-feature border border-line bg-surface p-6 shadow-card sm:p-7">
          <h1 className="text-lg font-semibold text-ink">{title}</h1>
          <p className="mt-1 text-[0.85rem] text-ink-secondary">{subtitle}</p>
          <div className="mt-6">{children}</div>
        </div>

        <p className="mt-5 text-center text-[0.8rem] text-ink-muted">{footer}</p>

        <p className="mx-auto mt-8 max-w-xs text-center text-[0.68rem] leading-relaxed text-ink-muted">
          Academic decision-support prototype. Not a medical or diagnostic
          service. Please don't upload a real person's real medical report.
        </p>
      </div>
    </div>
  );
}
