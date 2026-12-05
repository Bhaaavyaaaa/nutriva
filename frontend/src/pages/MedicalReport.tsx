import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  Upload, FileText, ShieldAlert, Sparkles, ScanText, Pencil, Check, X,
  AlertTriangle, Stethoscope, ChevronDown, Trash2, Utensils, CheckCircle2, Eye,
} from "lucide-react";
import { Card, CardHeader } from "@/components/ui/Card";
import { Modal } from "@/components/ui/Modal";
import { Button } from "@/components/ui/Button";
import { Pill } from "@/components/ui/Pill";
import { FullPageLoader, EmptyState } from "@/components/ui/States";
import {
  medicalService,
  type Concern,
  type Finding,
  type ReportDetail,
  type ReportSummary,
} from "@/services/medical";
import { cn } from "@/lib/cn";

const STATUS_TEXT: Record<string, string> = {
  high: "text-danger",
  low: "text-attention",
  normal: "text-brand",
};
const STATUS_CHIP: Record<string, string> = {
  high: "bg-danger/12 text-danger",
  low: "bg-attention/12 text-attention",
  normal: "bg-brand/12 text-brand",
};

function rangeText(f: Finding): string {
  if (f.ref_low != null && f.ref_high != null) return `${f.ref_low} – ${f.ref_high}`;
  if (f.ref_high != null) return `< ${f.ref_high}`;
  if (f.ref_low != null) return `> ${f.ref_low}`;
  return "—";
}

export function MedicalReport() {
  const [reports, setReports] = useState<ReportSummary[]>([]);
  const [active, setActive] = useState<ReportDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  async function openReport(id: number) {
    try {
      setActive(await medicalService.get(id));
      setOpen(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't open that report.");
    }
  }

  async function loadList(selectFirst: boolean) {
    const list = await medicalService.list();
    setReports(list);
    if (selectFirst) setActive(list.length ? await medicalService.get(list[0].id) : null);
  }

  useEffect(() => {
    loadList(true)
      .catch(() => setError("Couldn't load reports."))
      .finally(() => setLoading(false));
  }, []);

  async function onFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const detail = await medicalService.upload(file);
      setActive(detail);
      setOpen(true); // results pop up straight away
      await loadList(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function removeReport(id: number) {
    if (!window.confirm("Delete this report? Anything it added to your meal plan is removed too.")) return;
    try {
      await medicalService.remove(id);
      await loadList(active?.id === id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't delete the report.");
    }
  }

  if (loading) return <FullPageLoader label="Loading reports" />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">Medical Report</h1>
        <Pill accent="health">Health signals</Pill>
      </div>

      {/* Safety note */}
      <div className="flex items-start gap-2 rounded-control border border-line bg-surface px-3.5 py-2.5 text-[0.78rem] text-ink-secondary">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-attention" />
        NUTRIVA is a decision-support prototype, not a diagnosis. It shows what it read from
        your report and lets you decide what goes into your meal plan. For demos, use the
        synthetic sample reports.
      </div>

      {/* Upload */}
      <Card accent="health">
        <input
          ref={fileRef}
          type="file"
          accept="application/pdf,image/png,image/jpeg"
          onChange={onFile}
          className="hidden"
        />
        <div className="flex flex-col items-center gap-3 py-4 text-center">
          <div className="rounded-full bg-health/12 p-3">
            <Upload className="h-6 w-6 text-health" />
          </div>
          <div>
            <p className="text-sm font-medium text-ink">Upload a lab report</p>
            <p className="mt-0.5 text-[0.78rem] text-ink-muted">
              PDF (digital or scanned) or a clear photo (JPG/PNG), up to 8 MB.
            </p>
          </div>
          <Button onClick={() => fileRef.current?.click()} loading={uploading}>
            <FileText className="h-4 w-4" /> Choose file
          </Button>
          {uploading && (
            <p className="text-[0.78rem] text-ink-muted">
              Reading your report… scanned reports and photos can take up to 30 seconds.
            </p>
          )}
          {error && <p className="text-[0.8rem] text-danger">{error}</p>}
        </div>
      </Card>

      {active ? (
        <LatestReportCard report={active} onOpen={() => setOpen(true)} />
      ) : (
        <Card>
          <EmptyState
            icon={<FileText className="h-6 w-6" />}
            title="No report uploaded yet"
            description="Upload a report to see every value NUTRIVA reads from it."
          />
        </Card>
      )}

      {/* Report history */}
      {reports.length > 0 && (
        <Card>
          <CardHeader eyebrow="History" title="Your reports" />
          <ul className="divide-y divide-line">
            {reports.map((r) => (
              <li key={r.id} className="flex items-center gap-3 py-2.5">
                <button
                  onClick={() => openReport(r.id)}
                  className={cn(
                    "flex flex-1 items-center justify-between gap-3 text-left hover:text-ink",
                    active?.id === r.id ? "text-ink" : "text-ink-secondary",
                  )}
                >
                  <span className="truncate text-sm">{r.filename}</span>
                  <span className="shrink-0 text-[0.7rem] text-ink-muted">
                    {new Date(r.created_at).toLocaleDateString()}
                  </span>
                </button>
                <button
                  onClick={() => removeReport(r.id)}
                  className="rounded p-1 text-ink-muted hover:text-danger"
                  aria-label="Delete report"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {active && (
        <Modal
          open={open}
          onClose={() => setOpen(false)}
          title={active.filename}
          subtitle={
            <span className="inline-flex flex-wrap items-center gap-1.5">
              {active.extraction_method === "ocr" ? (
                <Pill accent="attention"><ScanText className="h-3 w-3" /> Read with OCR</Pill>
              ) : active.extraction_method === "text" ? (
                <Pill accent="neutral">Digital PDF</Pill>
              ) : null}
              {active.ai_generated_summary && (
                <Pill accent="brand"><Sparkles className="h-3 w-3" /> AI summary</Pill>
              )}
              <span>{new Date(active.created_at).toLocaleDateString()}</span>
            </span>
          }
        >
          <ReportView key={active.id} report={active} onChange={setActive} onDone={() => setOpen(false)} />
        </Modal>
      )}
    </div>
  );
}

/** Compact card on the page; the full results live in the pop-up. */
function LatestReportCard({ report, onOpen }: { report: ReportDetail; onOpen: () => void }) {
  const flagged = report.findings.filter((f) => f.status !== "normal").length;
  const included = report.concerns.filter((c) => c.included);
  return (
    <Card>
      <CardHeader
        eyebrow="Latest report"
        title={report.filename}
        right={
          <Button size="sm" variant="secondary" onClick={onOpen}>
            <Eye className="h-3.5 w-3.5" /> View results
          </Button>
        }
      />
      <div className="mb-3 grid grid-cols-3 gap-2 text-center">
        <Stat value={report.findings.length} label="tests read" />
        <Stat value={flagged} label="outside range" tone={flagged ? "text-danger" : undefined} />
        <Stat value={included.length} label="used in plan" tone={included.length ? "text-brand" : undefined} />
      </div>
      {included.length > 0 ? (
        <div className="flex flex-wrap gap-1.5">
          {included.map((c) => (
            <span key={c.key} className="inline-flex items-center gap-1 rounded-pill bg-brand/10 px-2.5 py-1 text-[0.72rem] font-medium text-brand">
              <CheckCircle2 className="h-3 w-3" /> {c.title}
            </span>
          ))}
        </div>
      ) : report.concerns.length > 0 ? (
        <p className="text-[0.8rem] text-ink-muted">
          {report.concerns.length} possible concern{report.concerns.length === 1 ? "" : "s"} found — open the results to choose what goes into your plan.
        </p>
      ) : (
        <p className="text-[0.8rem] text-ink-muted">{report.summary}</p>
      )}
    </Card>
  );
}

function Stat({ value, label, tone }: { value: number; label: string; tone?: string }) {
  return (
    <div className="rounded-control bg-elevated px-2 py-2.5">
      <div className={cn("metric text-[1.3rem] font-semibold text-ink", tone)}>{value}</div>
      <div className="mt-0.5 text-[0.68rem] text-ink-muted">{label}</div>
    </div>
  );
}

/* ------------------------------------------------------------------------- */

function ReportView({
  report,
  onChange,
  onDone,
}: {
  report: ReportDetail;
  onChange: (r: ReportDetail) => void;
  onDone: () => void;
}) {
  const isOcr = report.extraction_method === "ocr";
  const flagged = report.findings.filter((f) => f.status !== "normal").length;

  return (
    <div className="space-y-4">
      {/* 1. Summary */}
      <Card accent="brand">
        <CardHeader eyebrow="Summary" title={`${report.findings.length} tests read · ${flagged} outside range`} />
        <p className="text-sm leading-relaxed text-ink-secondary">{report.summary}</p>
        {isOcr && report.findings.length > 0 && (
          <p className="mt-3 text-[0.78rem] text-ink-muted">
            This report was a scan, so it was read from the image. Please check each value
            against your report and use <Pencil className="inline h-3 w-3" /> to fix any mistake.
          </p>
        )}
      </Card>

      {/* 2. Concerns with include checkboxes - the decision comes first */}
      {report.concerns.length > 0 ? (
        <ConcernsCard report={report} onChange={onChange} onDone={onDone} />
      ) : report.findings.length > 0 ? (
        <Card accent="brand">
          <CardHeader eyebrow="Things to look at" title="Nothing needs to change" />
          <p className="text-sm text-ink-muted">
            All recognised values are within range, so your plan stays as it is.
          </p>
        </Card>
      ) : null}

      {/* 3. Everything found */}
      {report.findings.length > 0 && (
        <Card>
          <CardHeader eyebrow="What we found in your report" title="Your values" />
          <div className="overflow-hidden rounded-control border border-line">
            <div className="hidden grid-cols-[1.6fr_1fr_1fr_auto] gap-3 bg-elevated px-3.5 py-2 text-[0.68rem] uppercase tracking-wide text-ink-muted sm:grid">
              <span>Test</span><span>Result</span><span>Normal range</span><span>Status</span>
            </div>
            {report.findings.map((f, i) => (
              <FindingRow
                key={f.id}
                finding={f}
                striped={i % 2 === 1}
                onSave={async (value) =>
                  onChange(await medicalService.editFinding(report.id, f.id, value))
                }
              />
            ))}
          </div>
          <p className="mt-2 text-[0.7rem] text-ink-muted">
            Ranges marked “lab” come from your report; others are typical adult ranges.
          </p>
        </Card>
      )}

      {/* 4. Other values */}
      {report.other_values.length > 0 && (
        <Card>
          <details className="group">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-2">
              <div>
                <div className="eyebrow mb-1">Other values in your report</div>
                <div className="text-[0.95rem] font-semibold text-ink">
                  {report.other_values.length} value{report.other_values.length === 1 ? "" : "s"} not used for food planning
                </div>
              </div>
              <ChevronDown className="h-4 w-4 text-ink-muted transition-transform group-open:rotate-180" />
            </summary>
            <ul className="mt-3 divide-y divide-line">
              {report.other_values.map((o) => (
                <li key={o.name} className="flex items-center justify-between gap-3 py-2 text-[0.82rem]">
                  <span className="text-ink-secondary">{o.name}</span>
                  <span className="metric text-ink">
                    {o.value} {o.unit}
                    {o.reference && <span className="ml-2 text-ink-muted">({o.reference})</span>}
                  </span>
                </li>
              ))}
            </ul>
            <p className="mt-2 text-[0.72rem] text-ink-muted">
              These are shown so nothing is hidden. Ask your doctor about them.
            </p>
          </details>
        </Card>
      )}
    </div>
  );
}

function FindingRow({
  finding: f,
  striped,
  onSave,
}: {
  finding: Finding;
  striped: boolean;
  onSave: (value: number) => Promise<void>;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(String(f.value));
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  async function save() {
    const v = Number(draft);
    if (!Number.isFinite(v) || v < 0) {
      setErr("Enter a valid number.");
      return;
    }
    setSaving(true);
    setErr(null);
    try {
      await onSave(v);
      setEditing(false);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Couldn't save.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className={cn("px-3.5 py-3", striped ? "bg-canvas" : "bg-surface")}>
      <div className="grid grid-cols-2 items-center gap-x-3 gap-y-1 sm:grid-cols-[1.6fr_1fr_1fr_auto]">
        <span className="col-span-2 text-sm font-medium text-ink sm:col-span-1">
          {f.label}
          {f.edited && <span className="ml-1.5 text-[0.65rem] font-normal text-ink-muted">(corrected)</span>}
        </span>
        <span className="flex items-center gap-1.5">
          {editing ? (
            <>
              <input
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                inputMode="decimal"
                autoFocus
                className="metric w-20 rounded border border-line-strong bg-canvas px-1.5 py-0.5 text-sm text-ink"
              />
              <button onClick={save} disabled={saving} aria-label="Save" className="text-brand">
                <Check className="h-4 w-4" />
              </button>
              <button
                onClick={() => { setEditing(false); setDraft(String(f.value)); setErr(null); }}
                aria-label="Cancel"
                className="text-ink-muted"
              >
                <X className="h-4 w-4" />
              </button>
            </>
          ) : (
            <>
              <span className={cn("metric text-sm font-semibold", STATUS_TEXT[f.status])}>
                {f.value} <span className="text-[0.72rem] font-normal text-ink-muted">{f.unit}</span>
              </span>
              <button
                onClick={() => setEditing(true)}
                aria-label={`Correct ${f.label}`}
                className="rounded p-0.5 text-ink-muted hover:text-ink"
              >
                <Pencil className="h-3 w-3" />
              </button>
            </>
          )}
        </span>
        <span className="metric text-[0.78rem] text-ink-secondary">
          {rangeText(f)}
          {f.range_source === "report" && (
            <span className="ml-1 text-[0.62rem] uppercase text-ink-muted">lab</span>
          )}
        </span>
        <span className={cn("w-fit rounded-pill px-2 py-0.5 text-[0.62rem] font-medium uppercase", STATUS_CHIP[f.status])}>
          {f.status}
        </span>
      </div>
      {f.status !== "normal" && (
        <p className="mt-1 text-[0.75rem] text-ink-muted">{f.nutrition_implication}</p>
      )}
      {err && <p className="mt-1 text-[0.75rem] text-danger">{err}</p>}
    </div>
  );
}

function ConcernsCard({
  report,
  onChange,
  onDone,
}: {
  report: ReportDetail;
  onChange: (r: ReportDetail) => void;
  onDone: () => void;
}) {
  const saved = report.concerns.filter((c) => c.included).map((c) => c.key);
  const [picked, setPicked] = useState<Set<string>>(new Set(saved));
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const dirty =
    picked.size !== saved.length || saved.some((k) => !picked.has(k));

  function toggle(c: Concern) {
    if (!c.adjustable) return;
    setMessage(null);
    setPicked((prev) => {
      const next = new Set(prev);
      if (next.has(c.key)) next.delete(c.key);
      else next.add(c.key);
      return next;
    });
  }

  async function save() {
    setSaving(true);
    setErr(null);
    try {
      const updated = await medicalService.setIncluded(report.id, [...picked]);
      onChange(updated);
      const n = updated.concerns.filter((c) => c.included).length;
      setMessage(
        n
          ? `Saved. ${n} item${n === 1 ? "" : "s"} now shape your targets and food choices.`
          : "Saved. Nothing from this report is used in your plan.",
      );
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Couldn't save your choices.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card accent="attention">
      <CardHeader
        eyebrow="Things to look at"
        title={`${report.concerns.length} possible concern${report.concerns.length === 1 ? "" : "s"}`}
      />
      <p className="mb-4 text-[0.8rem] text-ink-muted">
        Tick what you want NUTRIVA to use in your meal plan. Nothing changes until you save.
      </p>

      <div className="space-y-3">
        {report.concerns.map((c) => {
          const on = picked.has(c.key);
          return (
            <div
              key={c.key}
              className={cn(
                "rounded-control border p-3.5 transition-colors",
                on ? "border-brand/50 bg-brand/5" : "border-line bg-canvas",
              )}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="text-sm font-semibold text-ink">{c.title}</div>
                  <div className="mt-1 flex flex-wrap gap-1">
                    {c.triggered_by.map((t) => (
                      <span key={t} className="rounded-pill bg-elevated px-2 py-0.5 text-[0.65rem] text-ink-secondary">
                        {t}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
              <p className="mt-2 text-[0.8rem] leading-relaxed text-ink-secondary">{c.info}</p>
              {c.diet_change && (
                <p className="mt-1.5 flex items-start gap-1.5 text-[0.8rem] text-ink">
                  <Utensils className="mt-0.5 h-3.5 w-3.5 shrink-0 text-mint" />
                  <span><span className="text-ink-muted">If included: </span>{c.diet_change}</span>
                </p>
              )}
              {c.warning && (
                <div className="mt-2.5 flex items-start gap-2 rounded-control border border-attention/30 bg-attention/8 px-2.5 py-2 text-[0.76rem] text-ink-secondary">
                  {c.adjustable ? (
                    <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-attention" />
                  ) : (
                    <Stethoscope className="mt-0.5 h-3.5 w-3.5 shrink-0 text-attention" />
                  )}
                  {c.warning}
                </div>
              )}
              {c.adjustable ? (
                <label className="mt-3 flex cursor-pointer items-center gap-2 text-[0.82rem] font-medium text-ink">
                  <input
                    type="checkbox"
                    checked={on}
                    onChange={() => toggle(c)}
                    className="h-4 w-4 accent-[var(--color-brand)]"
                  />
                  Include in my meal plan
                </label>
              ) : (
                <p className="mt-3 text-[0.75rem] text-ink-muted">
                  For your doctor — this isn't something food changes can address.
                </p>
              )}
            </div>
          );
        })}
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <Button onClick={save} loading={saving} disabled={!dirty}>
          Save choices
        </Button>
        {message && (
          <span className="text-[0.8rem] text-ink-secondary">
            {message}{" "}
            <Link to="/plan" onClick={onDone} className="font-medium text-brand underline-offset-2 hover:underline">
              Regenerate my plan
            </Link>
          </span>
        )}
        {err && <span className="text-[0.8rem] text-danger">{err}</span>}
      </div>
    </Card>
  );
}
