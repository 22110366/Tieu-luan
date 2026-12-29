export type ModeType = 'live' | 'replay';
export type ConfigType = 'C5' | 'C6' | 'C2' | 'C9';
export type ViewType = 'xray' | 'ood' | 'pareto' | 'summary';

export interface HealthResponse {
  status: string;
  eval_mode: boolean;
  chromadb: {
    episodic_collection: string;
    episodic_count: number;
    semantic_collection: string;
    semantic_count: number;
  };
  ollama: {
    available: boolean;
    detail: string;
  };
  google_direct_key_configured: boolean;
}

export interface WarmupResponse {
  warmed_up: boolean;
  embedder_ready: boolean;
  ollama_ready: boolean;
  ollama_detail: string;
  ollama_warmup_ms: number;
  total_ms: number;
  db_delta: number;
}

export interface StepItem {
  step: number;
  time: string;
  title: string;
  view: ViewType;
  preset_id: string | null;
}

export interface PresetsResponse {
  steps: StepItem[];
  presets: Record<string, any>;
}

export interface ChunkItem {
  rank: number;
  score: number;
  role: string;
  timestamp: string;
  content: string;
  kept: boolean;
}

export interface SemanticGistItem {
  rank: number;
  score: number;
  session_id: string;
  content: string;
}

export interface QueryResult {
  source_badge: 'LIVE' | 'LOG REPLAY' | 'LIVE_ERROR';
  live_warning: string | null;
  preset_id: string | null;
  config: string;
  session_id: string;
  query: string;
  ground_truth?: string;
  scores: number[];
  s_1: number;
  delta_s: number;
  zone: string;
  tier_used: number;
  decision: string;
  target_store: string;
  k_star: number;
  k_final: number;
  kept_chunks: ChunkItem[];
  dropped_chunks: ChunkItem[];
  semantic_gists: SemanticGistItem[];
  matched_macro_patterns: string[];
  answer: string;
  prompt_tokens: number;
  gating_tokens: number;
  latency_probe_ms: number;
  latency_tier2_ms: number;
  latency_gen_ms: number;
  latency_total_ms: number;
  c4_reference?: {
    decision: string;
    prompt_tokens: number;
    answer: string;
    judge: string;
  } | null;
  comparison?: {
    c5: any;
    c6: any;
  } | null;
  caveat?: string | null;
  db_count_before: { episodic: number; semantic: number };
  db_count_after: { episodic: number; semantic: number };
  db_delta: number;
}

export interface BenchmarkRow {
  code: string;
  label: string;
  bootstrap_mean: number;
  bootstrap_std: number;
  direct_acc: number;
  prompt_tok: number;
  gating_tok: number;
  total_tok: number;
  acc_per_100_prompt: number;
  acc_per_100_total: number;
  latency_ms?: number;
}

export interface OodBenchResponse {
  dataset: string;
  n_questions: number;
  haystack_traces: number;
  main_table: BenchmarkRow[];
  footnote_c1: BenchmarkRow;
  footnote_c6: BenchmarkRow;
  mcnemar_c5_vs_c4: { diff_pct: number; p_exact: number };
  tier2_ood: {
    n: number;
    pct_of_400: number;
    c5_ok: number;
    c5_pct: number;
    c4_ok: number;
    c4_pct: number;
    p_exact: number;
  };
  categories_6: Array<{
    category: string;
    display: string;
    n: number;
    C2: number;
    C4: number;
    C5: number;
  }>;
}

export interface ParetoC9Response {
  dataset: string;
  n_questions: number;
  pareto_points: BenchmarkRow[];
  c2_c5_c9_table: BenchmarkRow[];
  footnote_c1: BenchmarkRow;
  footnote_c6: BenchmarkRow;
  mcnemar: {
    C5_vs_C2: { diff_pct: number; p_exact: number };
    C5_vs_C4: { diff_pct: number; p_exact: number };
    C9_vs_C2: { diff_pct: number; p_exact: number; total_tok_increase_pct: number };
  };
  tier2_cut1_n210: {
    n: number;
    pct_of_1782: number;
    C4_ok: number;
    C4_pct: number;
    C2_ok: number;
    C2_pct: number;
    C5_ok: number;
    C5_pct: number;
    p_C5_vs_C4: number;
    p_C5_vs_C2: number;
  };
}

/** Vietnamese decimal comma & thousands dot formatting */
export function fmtVn(val: number | undefined | null, decimals = 2): string {
  if (val === undefined || val === null || Number.isNaN(val)) return '—';
  const fixed = val.toFixed(decimals);
  const [intPart, decPart] = fixed.split('.');
  const withDots = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  return decPart !== undefined ? `${withDots},${decPart}` : withDots;
}

export function fmtInt(val: number | undefined | null): string {
  if (val === undefined || val === null || Number.isNaN(val)) return '—';
  return Math.round(val)
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, '.');
}
