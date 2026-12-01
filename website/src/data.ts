// Loads public/data.json, which build/project_data.py writes from validated results only.
export interface Claim {
  id: string;
  text: string;
  display_values: string[];
  placement: "first-screen" | "disclosure" | "methods-and-limits";
  label: string;
}

export type Field = "ratio_ppi" | "ratio_strat" | "gap" | "width_ppi" | "width_strat" | "rmse_ppi" | "rmse_strat";
export type Values = Record<Field, string>;

export interface SystemCase {
  name: string;
  family: string;
  claim_id: string;
  values: Values & { truth: string };
}

export interface StudyData {
  schema: number;
  package_version: string;
  data_sha256: string;
  claims: Claim[];
  application: {
    n: string;
    n_claim_id: string;
    systems: SystemCase[];
    mean: { label: string; claim_ids: string[]; fields: Record<Field, string>; values: Values };
    gap_range: { min: string; max: string; claim_id: string };
  };
}

export async function loadData(): Promise<StudyData> {
  const res = await fetch(new URL("data.json", document.baseURI), { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = (await res.json()) as StudyData;
  const app = data?.application;
  if (data.schema !== 1 || !Array.isArray(data.claims) || !app || !Array.isArray(app.systems) || app.systems.length === 0 || !app.mean) {
    throw new Error("unexpected data shape");
  }
  return data;
}
