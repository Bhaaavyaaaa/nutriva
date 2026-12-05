import { ApiError, request, tokenStore } from "@/services/api";

export interface Finding {
  id: number;
  marker_key: string;
  label: string;
  value: number;
  unit: string;
  status: string; // low | normal | high
  nutrition_implication: string;
  ref_low: number | null;
  ref_high: number | null;
  range_source: string | null; // "report" = the lab's own printed range
  edited: boolean | null;
}

export interface Concern {
  key: string;
  title: string;
  info: string;
  diet_change: string;
  warning: string;
  adjustable: boolean; // false = information only ("for your doctor")
  included: boolean;
  triggered_by: string[];
}

export interface OtherValue {
  name: string;
  value: string;
  unit: string;
  reference: string;
}

export interface ReportSummary {
  id: number;
  filename: string;
  summary: string;
  ai_generated_summary: boolean;
  created_at: string;
}

export interface ReportDetail extends ReportSummary {
  extraction_method: string | null; // "text" | "ocr" | "ocr_unavailable"
  findings: Finding[];
  concerns: Concern[];
  other_values: OtherValue[];
}

const BASE =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";

export const medicalService = {
  list: () => request<ReportSummary[]>("/medical-reports"),
  get: (id: number) => request<ReportDetail>(`/medical-reports/${id}`),
  remove: (id: number) => request<void>(`/medical-reports/${id}`, { method: "DELETE" }),

  /** Save which concerns may change the meal plan. */
  setIncluded: (id: number, included: string[]) =>
    request<ReportDetail>(`/medical-reports/${id}/concerns`, {
      method: "PUT",
      body: { included },
    }),

  /** Correct a value the reader got wrong. */
  editFinding: (id: number, findingId: number, value: number) =>
    request<ReportDetail>(`/medical-reports/${id}/findings/${findingId}`, {
      method: "PATCH",
      body: { value },
    }),

  /** Upload uses multipart/form-data, so it bypasses the JSON request helper. */
  async upload(file: File): Promise<ReportDetail> {
    const form = new FormData();
    form.append("file", file);
    const token = tokenStore.get();
    let resp: Response;
    try {
      resp = await fetch(`${BASE}/medical-reports/upload`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: form,
      });
    } catch {
      throw new ApiError(0, "Can't reach the server. Is the backend running?");
    }
    const data = await resp.json().catch(() => null);
    if (!resp.ok) {
      const detail = typeof data?.detail === "string" ? data.detail : "Upload failed.";
      throw new ApiError(resp.status, detail);
    }
    return data as ReportDetail;
  },
};
