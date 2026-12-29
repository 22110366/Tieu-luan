import React from 'react';
import { motion } from 'framer-motion';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  ResponsiveContainer,
  Cell,
  LabelList,
} from 'recharts';
import {
  Play,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Cpu,
  Layers,
  Database,
  ArrowRight,
  BookOpen,
} from 'lucide-react';
import { ConfigType, ModeType, QueryResult, fmtVn, fmtInt } from '../types';

interface XRayViewProps {
  activeStep: number;
  isFreeMode: boolean;
  mode: ModeType;
  query: string;
  setQuery: (q: string) => void;
  config: ConfigType;
  setConfig: (c: ConfigType) => void;
  sessionId: string;
  setSessionId: (s: string) => void;
  step4Variant: 'STEP4_MAIN' | 'STEP4_MIRAGE';
  onSelectStep4Variant: (v: 'STEP4_MAIN' | 'STEP4_MIRAGE') => void;
  loading: boolean;
  result: QueryResult | null;
  onRunQuery: () => void;
  onJumpStep: (step: number) => void;
  onSwitchToReplay: () => void;
}

function zoneLabelVi(zone: string): { label: string; color: string; bg: string } {
  switch (zone) {
    case 'HIGH':
    case 'HIGH_CONFIDENCE':
      return { label: 'Vùng Cao (HIGH)', color: '#0973BA', bg: '#E6F2FA' };
    case 'LOW':
    case 'LOW_CONFIDENCE':
      return { label: 'Vùng Thấp (LOW)', color: '#475569', bg: '#F1F5F9' };
    case 'AMBIGUOUS':
    case 'AMBIGUOUS_FALLBACK':
      return { label: 'Vùng Mơ hồ (Tầng 2)', color: '#EC2027', bg: '#FEF2F2' };
    case 'MIRAGE_DOWNGRADE':
      return { label: 'Ảo ảnh Độ lớn (Mirage → Tầng 2)', color: '#EC2027', bg: '#FEF2F2' };
    case 'ALWAYS_RETRIEVE':
      return { label: 'Always-Retrieve (C2)', color: '#0973BA', bg: '#E6F2FA' };
    default:
      return { label: zone || 'Chưa chạy', color: '#475569', bg: '#F1F5F9' };
  }
}

export const XRayView: React.FC<XRayViewProps> = ({
  activeStep,
  isFreeMode,
  mode,
  query,
  setQuery,
  config,
  setConfig,
  sessionId,
  setSessionId,
  step4Variant,
  onSelectStep4Variant,
  loading,
  result,
  onRunQuery,
  onJumpStep,
  onSwitchToReplay,
}) => {
  const isOverviewStep = activeStep === 1 && !isFreeMode && !result;

  const chartData = (result?.scores || [0, 0, 0, 0, 0]).map((score, idx) => {
    const rank = idx + 1;
    const isEpisodicKept =
      result?.decision === 'RETRIEVE' &&
      result?.target_store === 'EPISODIC' &&
      rank <= (result?.k_final || 0);
    const isTier2 = result?.tier_used === 2;
    let fill = '#CBD5E1';
    if (isEpisodicKept) {
      fill = isTier2 ? '#EC2027' : '#0973BA';
    } else if (result?.target_store === 'SEMANTIC') {
      fill = '#94A3B8';
    }
    return {
      name: `s${rank}`,
      score: Number(score.toFixed(4)),
      label: fmtVn(score, 3),
      fill,
    };
  });

  const maxScore = Math.max(0.65, ...(result?.scores || [0.55]).map((s) => s + 0.08));
  const zInfo = zoneLabelVi(result?.zone || '');

  // Determine 4-step pipeline node highlights
  const step1Active = Boolean(result);
  const step2Active = Boolean(result);
  const step3Active = result?.tier_used === 2;
  const step4Active = Boolean(result && result.decision !== 'ERROR');

  return (
    <div className="grid grid-cols-12 gap-3 h-full min-h-0">
      {/* LEFT COLUMN (44% -> 5 cols on 12-col grid) */}
      <div className="col-span-5 flex flex-col gap-2.5 h-full min-h-0">
        {/* Query Control Card */}
        <div className="bg-white border border-slate-200 rounded-lg p-3 shadow-sm shrink-0">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wide text-[#0973BA]">
                {isFreeMode
                  ? 'Chế độ Hỏi tự do (Q&A Hội đồng)'
                  : activeStep === 1
                  ? 'B1. TỔNG QUAN GIAO DIỆN'
                  : activeStep === 2
                  ? 'B2. Kịch bản P07 — Tầng 1 RETRIEVE'
                  : activeStep === 3
                  ? 'B3. Kịch bản P05 — Tầng 1 SKIP'
                  : activeStep === 4
                  ? 'B4. Kịch bản Tầng 2 TA-ARE (Lát cắt 1)'
                  : 'B7. Kịch bản P01 — Semantic Store (C6 vs C5)'}
              </span>
            </div>
            {/* Session & Config quick controls */}
            <div className="flex items-center gap-1.5">
              <select
                value={sessionId}
                onChange={(e) => setSessionId(e.target.value)}
                className="text-xs font-semibold bg-slate-50 border border-slate-300 rounded px-2 py-1 text-slate-700 focus:outline-none focus:border-[#0973BA]"
                title="Chọn phiên hội thoại trong kho chỉ đọc"
              >
                <option value="conv-47">conv-47</option>
                <option value="conv-42">conv-42</option>
                <option value="conv-41">conv-41</option>
                <option value="conv-43">conv-43</option>
              </select>
              <div className="inline-flex rounded border border-slate-300 overflow-hidden bg-slate-50">
                {(['C5', 'C6', 'C2', 'C9'] as ConfigType[]).map((cfg) => (
                  <button
                    key={cfg}
                    onClick={() => setConfig(cfg)}
                    className={`px-2 py-1 text-xs font-bold transition-colors ${
                      config === cfg
                        ? cfg === 'C6'
                          ? 'bg-[#0F766E] text-white'
                          : cfg === 'C9'
                          ? 'bg-[#EC2027] text-white'
                          : 'bg-[#0973BA] text-white'
                        : 'text-slate-600 hover:bg-slate-200'
                    }`}
                  >
                    {cfg}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Step 4 Pill Toggle (#1 Ambiguous vs #5 Mirage) */}
          {activeStep === 4 && !isFreeMode && (
            <div className="flex items-center gap-1.5 mb-2">
              <button
                onClick={() => onSelectStep4Variant('STEP4_MAIN')}
                className={`flex-1 text-xs py-1 px-2 rounded border font-semibold transition-all ${
                  step4Variant === 'STEP4_MAIN'
                    ? 'bg-[#FEF2F2] border-[#EC2027] text-[#EC2027]'
                    : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                #1 Ca chính: AMBIGUOUS (conv-47)
              </button>
              <button
                onClick={() => onSelectStep4Variant('STEP4_MIRAGE')}
                className={`flex-1 text-xs py-1 px-2 rounded border font-semibold transition-all ${
                  step4Variant === 'STEP4_MIRAGE'
                    ? 'bg-[#FEF2F2] border-[#EC2027] text-[#EC2027]'
                    : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                #5 Xem thêm: MIRAGE (conv-42)
              </button>
            </div>
          )}

          <div className="flex gap-2">
            <textarea
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              rows={2}
              placeholder="Nhập câu hỏi tiếng Anh (ví dụ: What did Melanie paint in 2022?)..."
              className="flex-1 text-sm border border-slate-300 rounded-md px-2.5 py-1.5 text-slate-800 focus:outline-none focus:border-[#0973BA] resize-none leading-snug"
            />
            <button
              onClick={onRunQuery}
              disabled={loading || !query.trim()}
              className="px-3.5 bg-[#0973BA] hover:bg-[#075d97] disabled:bg-slate-300 text-white rounded-md font-semibold text-xs flex flex-col items-center justify-center gap-1 transition-colors shrink-0 min-w-[84px]"
            >
              <Play className={`w-4 h-4 ${loading ? 'animate-pulse' : ''}`} />
              <span>{loading ? 'Đang chạy...' : 'Chạy truy vấn'}</span>
            </button>
          </div>
        </div>

        {/* Animated 4-Step Read-Path X-Ray Pipeline */}
        <div className="bg-white border border-slate-200 rounded-lg p-2.5 shadow-sm shrink-0">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Luồng xử lý Đường Đọc (Read-Path V3)
            </span>
            {result && (
              <span
                className={`text-[11px] font-bold px-2 py-0.5 rounded-full ${
                  result.source_badge === 'LIVE'
                    ? 'bg-green-100 text-[#16A34A] border border-green-300'
                    : result.source_badge === 'LOG REPLAY'
                    ? 'bg-[#E6F2FA] text-[#0973BA] border border-[#0973BA]/30'
                    : 'bg-red-100 text-[#EC2027] border border-red-300'
                }`}
              >
                Nguồn: {result.source_badge}
              </span>
            )}
          </div>

          <div className="grid grid-cols-4 gap-1.5 items-stretch">
            {/* Node 1 */}
            <motion.div
              animate={{ scale: loading ? 0.98 : 1 }}
              transition={{ type: 'spring', stiffness: 320, damping: 24 }}
              className={`rounded-md p-2 border text-center flex flex-col justify-center ${
                step1Active
                  ? 'bg-[#E6F2FA] border-[#0973BA] text-[#0973BA]'
                  : 'bg-slate-50 border-slate-200 text-slate-500'
              }`}
            >
              <div className="text-[10px] font-bold uppercase">B1. Dual Probe</div>
              <div className="text-xs font-semibold tabular-nums mt-0.5">
                {result ? `s₁=${fmtVn(result.s_1, 3)}` : 'Top-5 (k=5)'}
              </div>
              <div className="text-[10px] tabular-nums opacity-80">
                {result ? `Δs=${fmtVn(result.delta_s, 3)}` : 'τ=[0,44; 0,48]'}
              </div>
            </motion.div>

            {/* Node 2 */}
            <motion.div
              animate={{ scale: step2Active ? 1 : 0.98 }}
              transition={{ type: 'spring', stiffness: 320, damping: 24 }}
              className="rounded-md p-2 border text-center flex flex-col justify-center"
              style={{
                backgroundColor: step2Active ? zInfo.bg : '#F8FAFC',
                borderColor: step2Active ? zInfo.color : '#E2E8F0',
                color: step2Active ? zInfo.color : '#64748B',
              }}
            >
              <div className="text-[10px] font-bold uppercase">B2. Phân vùng</div>
              <div className="text-[11px] font-bold mt-0.5 leading-tight">
                {result ? result.zone.replace('_FALLBACK', '').replace('_DOWNGRADE', '') : '3 vùng'}
              </div>
              <div className="text-[10px] opacity-80">δ_margin=0,02</div>
            </motion.div>

            {/* Node 3 */}
            <motion.div
              animate={{ scale: step3Active ? 1.02 : 1 }}
              transition={{ type: 'spring', stiffness: 320, damping: 24 }}
              className={`rounded-md p-2 border text-center flex flex-col justify-center ${
                step3Active
                  ? 'bg-[#FEF2F2] border-[#EC2027] text-[#EC2027] shadow-sm'
                  : 'bg-slate-50 border-slate-200 text-slate-400'
              }`}
            >
              <div className="text-[10px] font-bold uppercase">B3. Tầng 2</div>
              <div className="text-[11px] font-bold mt-0.5">
                {step3Active ? 'TA-ARE Gọi' : 'Bỏ qua (0 tok)'}
              </div>
              <div className="text-[10px] tabular-nums">
                {step3Active ? `${fmtInt(result?.gating_tokens)} tok` : 'Tầng 1 chốt'}
              </div>
            </motion.div>

            {/* Node 4 */}
            <motion.div
              animate={{ scale: step4Active ? 1 : 0.98 }}
              transition={{ type: 'spring', stiffness: 320, damping: 24 }}
              className={`rounded-md p-2 border text-center flex flex-col justify-center ${
                !step4Active
                  ? 'bg-slate-50 border-slate-200 text-slate-400'
                  : result?.target_store === 'SEMANTIC'
                  ? 'bg-[#F0FDFA] border-[#0F766E] text-[#0F766E]'
                  : result?.decision === 'SKIP'
                  ? 'bg-slate-100 border-slate-400 text-slate-700'
                  : 'bg-[#E6F2FA] border-[#0973BA] text-[#0973BA]'
              }`}
            >
              <div className="text-[10px] font-bold uppercase">B4. Quyết định</div>
              <div className="text-[11px] font-bold mt-0.5">
                {result
                  ? result.decision === 'SKIP'
                    ? 'SKIP (0 đoạn)'
                    : result.target_store === 'SEMANTIC'
                    ? 'SEMANTIC (2)'
                    : `RETRIEVE (k=${result.k_final})`
                  : 'Adaptive-k'}
              </div>
              <div className="text-[10px] tabular-nums">
                {(result?.config || config) === 'C9'
                  ? 'K_min=6, N=20'
                  : result
                  ? 'K_min=3'
                  : 'Single-Pass'}
              </div>
            </motion.div>
          </div>
        </div>

        {/* Overview Card (Step 1) OR Answer + KPI + Comparisons */}
        {isOverviewStep ? (
          <div className="bg-white border border-slate-200 rounded-lg p-3.5 shadow-sm flex-1 flex flex-col justify-between min-h-0">
            <div>
              <div className="text-[#0973BA] font-bold text-sm mb-2">
                Tổng quan giao diện minh họa
              </div>
              <p className="text-xs text-slate-600 leading-relaxed mb-3">
                Ứng dụng minh họa cơ chế Retrieval Gating hai tầng trên kho ChromaDB chỉ đọc (
                <strong className="text-slate-800">eval_mode = True, Δ = 0</strong>) với bộ tham số
                đóng băng: <code>τ_low = 0,44</code>, <code>τ_high = 0,48</code>,{' '}
                <code>δ_margin = 0,02</code>, <code>k_probe = 5</code>, <code>K_min = 3</code>.
              </p>
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                  <div className="font-bold text-slate-800 mb-1 flex items-center gap-1.5">
                    <Database className="w-3.5 h-3.5 text-[#0973BA]" />
                    Kho bộ nhớ kép
                  </div>
                  <div className="text-slate-600 leading-snug">
                    5.094 vết Episodic (Lát cắt 1) và 43 Semantic Gists (all-MiniLM-L6-v2).
                  </div>
                </div>
                <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                  <div className="font-bold text-slate-800 mb-1 flex items-center gap-1.5">
                    <Cpu className="w-3.5 h-3.5 text-[#EC2027]" />
                    Chế độ chạy (LIVE / REPLAY)
                  </div>
                  <div className="text-slate-600 leading-snug">
                    Chạy trực tiếp Ollama gemma2:9b + Gemini API hoặc phát lại từ log Single-Pass.
                  </div>
                </div>
              </div>
            </div>

            <div className="pt-2 border-t border-slate-100">
              <div className="text-[11px] font-bold uppercase text-slate-500 mb-1.5">
                Kịch bản mẫu:
              </div>
              <div className="grid grid-cols-3 gap-2">
                <button
                  onClick={() => onJumpStep(2)}
                  className="py-2 px-2.5 bg-[#0973BA] hover:bg-[#075d97] text-white rounded text-xs font-semibold flex items-center justify-center gap-1"
                >
                  <span>B2. P07 (RETRIEVE)</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => onJumpStep(3)}
                  className="py-2 px-2.5 bg-slate-700 hover:bg-slate-800 text-white rounded text-xs font-semibold"
                >
                  B3. P05 (SKIP)
                </button>
                <button
                  onClick={() => onJumpStep(4)}
                  className="py-2 px-2.5 bg-[#EC2027] hover:bg-[#c81920] text-white rounded text-xs font-semibold"
                >
                  B4. Tầng 2 (Cut 1)
                </button>
              </div>
            </div>
          </div>
        ) : (
          <div className="bg-white border border-slate-200 rounded-lg p-3 shadow-sm flex-1 flex flex-col gap-2.5 min-h-0 overflow-hidden">
            {/* Live error banner */}
            {result?.live_warning && (
              <div className="bg-red-50 border border-red-300 rounded-md p-2 flex items-start justify-between gap-2 shrink-0">
                <div className="flex items-start gap-1.5 text-xs text-red-800">
                  <AlertTriangle className="w-4 h-4 text-[#EC2027] shrink-0 mt-0.5" />
                  <span>{result.live_warning}</span>
                </div>
                <button
                  onClick={onSwitchToReplay}
                  className="text-[11px] font-bold bg-[#EC2027] text-white px-2 py-1 rounded shrink-0"
                >
                  Chuyển REPLAY LOG
                </button>
              </div>
            )}

            {/* 4 Compact KPI Cards */}
            <div className="grid grid-cols-4 gap-2 shrink-0">
              <div className="bg-slate-50 border border-slate-200 rounded p-2">
                <div className="text-[10px] font-semibold uppercase text-slate-500">Prompt Tok</div>
                <div className="text-base font-bold text-slate-800 tabular-nums">
                  {result ? fmtInt(result.prompt_tokens) : '—'}
                </div>
              </div>
              <div className="bg-slate-50 border border-slate-200 rounded p-2">
                <div className="text-[10px] font-semibold uppercase text-slate-500">Gating Tok</div>
                <div
                  className={`text-base font-bold tabular-nums ${
                    (result?.gating_tokens || 0) > 0 ? 'text-[#EC2027]' : 'text-slate-800'
                  }`}
                >
                  {result ? fmtInt(result.gating_tokens) : '—'}
                </div>
              </div>
              <div className="bg-[#E6F2FA] border border-[#0973BA]/30 rounded p-2">
                <div className="text-[10px] font-semibold uppercase text-[#0973BA]">Tổng (P+G)</div>
                <div className="text-base font-bold text-[#0973BA] tabular-nums">
                  {result ? fmtInt(result.prompt_tokens + result.gating_tokens) : '—'}
                </div>
              </div>
              <div className="bg-slate-50 border border-slate-200 rounded p-2">
                <div className="text-[10px] font-semibold uppercase text-slate-500">Độ trễ (ms)</div>
                <div className="text-base font-bold text-slate-800 tabular-nums">
                  {result ? fmtVn(result.latency_total_ms, 0) : '—'}
                </div>
              </div>
            </div>

            {/* Model Answer Box */}
            <div className="flex-1 min-h-0 flex flex-col">
              <div className="flex items-center justify-between mb-1">
                <span className="text-[11px] font-bold uppercase text-slate-500">
                  Câu trả lời của Generator (gemma2:9b)
                </span>
                {result?.ground_truth && (
                  <span className="text-[11px] font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 px-2 py-0.5 rounded">
                    Đáp án chuẩn: {result.ground_truth}
                  </span>
                )}
              </div>
              <div className="flex-1 overflow-y-auto bg-slate-50 border border-slate-200 rounded-md p-2.5 text-xs text-slate-800 leading-relaxed">
                {loading ? (
                  <div className="text-slate-400 italic animate-pulse">
                    Đang thực thi Dual Probe &amp; sinh phản hồi...
                  </div>
                ) : result?.answer ? (
                  result.answer
                ) : (
                  <span className="text-slate-400 italic">
                    Nhấn "Chạy truy vấn" để xem phản hồi và phân tích luồng gating.
                  </span>
                )}
              </div>
            </div>

            {/* Step 4: C5 vs C4 Side-by-Side Comparison */}
            {result?.c4_reference && (
              <div className="shrink-0 bg-slate-50 border border-slate-200 rounded-md p-2">
                <div className="text-[11px] font-bold text-slate-700 mb-1.5 flex items-center justify-between">
                  <span>Đối chiếu trực tiếp trên cùng câu hỏi: C5 (Tầng 2) vs C4 (Ngưỡng đơn 0,48)</span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-[11px]">
                  <div className="bg-emerald-50 border border-emerald-200 rounded p-2">
                    <div className="flex items-center justify-between font-bold text-emerald-800 mb-0.5">
                      <span className="flex items-center gap-1">
                        <CheckCircle2 className="w-3.5 h-3.5" /> C5 (V3 Tầng 2)
                      </span>
                      <span>ĐÚNG • {fmtInt(result.prompt_tokens)} tok</span>
                    </div>
                    <div className="text-emerald-900 line-clamp-2">{result.answer}</div>
                  </div>
                  <div className="bg-red-50 border border-red-200 rounded p-2">
                    <div className="flex items-center justify-between font-bold text-red-800 mb-0.5">
                      <span className="flex items-center gap-1">
                        <XCircle className="w-3.5 h-3.5" /> C4 ({result.c4_reference.decision})
                      </span>
                      <span>SAI • {fmtInt(result.c4_reference.prompt_tokens)} tok</span>
                    </div>
                    <div className="text-red-900 line-clamp-2">{result.c4_reference.answer}</div>
                  </div>
                </div>
              </div>
            )}

            {/* Step 7 (P01): C6 SEMANTIC vs C5 SKIP Comparison */}
            {result?.comparison && (
              <div className="shrink-0 bg-slate-50 border border-slate-200 rounded-md p-2">
                <div className="flex items-center justify-between text-[11px] font-bold text-slate-700 mb-1.5">
                  <span>So sánh trực tiếp biến thể Vùng Thấp: C6 (V2 Macro) vs C5 (V1 Strict)</span>
                  {result.matched_macro_patterns?.length > 0 && (
                    <span className="text-[10px] bg-[#F0FDFA] text-[#0F766E] border border-[#0F766E]/30 px-1.5 py-0.5 rounded">
                      Khớp regex: {result.matched_macro_patterns.join(', ')}
                    </span>
                  )}
                </div>
                <div className="grid grid-cols-2 gap-2 text-[11px]">
                  <div className="bg-[#F0FDFA] border border-[#0F766E]/40 rounded p-2">
                    <div className="font-bold text-[#0F766E] mb-0.5">
                      C6 → SEMANTIC ({result.comparison.c6.semantic_gists_count} gists •{' '}
                      {fmtInt(result.comparison.c6.prompt_tokens)} tok)
                    </div>
                    <div className="text-slate-700 line-clamp-2">{result.comparison.c6.response}</div>
                  </div>
                  <div className="bg-white border border-slate-300 rounded p-2">
                    <div className="font-bold text-slate-600 mb-0.5">
                      C5 → SKIP (0 chunks • {fmtInt(result.comparison.c5.prompt_tokens)} tok)
                    </div>
                    <div className="text-slate-600 line-clamp-2">{result.comparison.c5.response}</div>
                  </div>
                </div>
              </div>
            )}

            {/* Footnote / Caveat */}
            {result?.caveat && (
              <div className="shrink-0 text-[11px] text-amber-900 bg-amber-50 border border-amber-200 rounded px-2.5 py-1.5 leading-snug">
                <strong>Ghi chú:</strong>{' '}
                {result.preset_id === 'STEP4_MAIN' || result.preset_id === 'STEP4_MIRAGE'
                  ? 'Ví dụ minh họa từ Lát cắt 1; kết luận dựa trên toàn bộ 210 câu vùng Tầng 2 (C5 35,71% vs C4 21,43%, p = 0,00001).'
                  : result.preset_id === 'P01'
                  ? 'Phép thử có kiểm soát — 8/8 là độ đúng định tuyến, không phải 100% câu trả lời đều đầy đủ (ở P04 mô hình từ chối trả lời do 2 gist không phủ hết nhiều tháng).'
                  : result.caveat}
              </div>
            )}
          </div>
        )}
      </div>

      {/* RIGHT COLUMN (56% -> 7 cols on 12-col grid) */}
      <div className="col-span-7 flex flex-col gap-2.5 h-full min-h-0">
        {/* Top Chart Card: Top-5 Cosine Scores + Dual Thresholds */}
        <div className="bg-white border border-slate-200 rounded-lg p-3 shadow-sm h-[47%] flex flex-col min-h-0">
          <div className="flex items-center justify-between mb-2 shrink-0">
            <div>
              <h3 className="text-xs font-bold uppercase tracking-wide text-slate-800 flex items-center gap-1.5">
                <Layers className="w-4 h-4 text-[#0973BA]" />
                Phổ điểm Cosine Top-5 (Dual Probe) &amp; Ngưỡng đóng băng
              </h3>
              <p className="text-[11px] text-slate-500">
                τ_high = 0,48 (xanh) • τ_low = 0,44 (xám) • δ_margin = 0,02 (chống Ảo ảnh độ lớn)
              </p>
            </div>
            {/* Big tabular-nums badges */}
            <div className="flex items-center gap-2">
              <div className="px-2.5 py-1 rounded bg-slate-50 border border-slate-200 text-right">
                <div className="text-[10px] uppercase font-semibold text-slate-500">Đỉnh s₁</div>
                <div className="text-sm font-bold text-[#0973BA] tabular-nums">
                  {result ? fmtVn(result.s_1, 4) : '—'}
                </div>
              </div>
              <div className="px-2.5 py-1 rounded bg-slate-50 border border-slate-200 text-right">
                <div className="text-[10px] uppercase font-semibold text-slate-500">Biên Δs = s₁−s₅</div>
                <div
                  className={`text-sm font-bold tabular-nums ${
                    result && result.delta_s < 0.02 && result.s_1 >= 0.48
                      ? 'text-[#EC2027]'
                      : 'text-slate-800'
                  }`}
                >
                  {result ? fmtVn(result.delta_s, 4) : '—'}
                </div>
              </div>
              <div
                className="px-2.5 py-1 rounded border text-right"
                style={{
                  backgroundColor: result ? zInfo.bg : '#F8FAFC',
                  borderColor: result ? zInfo.color : '#E2E8F0',
                }}
              >
                <div className="text-[10px] uppercase font-semibold text-slate-500">Cắt Adaptive-k</div>
                <div
                  className="text-sm font-bold tabular-nums"
                  style={{ color: result ? zInfo.color : '#475569' }}
                >
                  {result
                    ? result.decision === 'SKIP'
                      ? 'SKIP (k=0)'
                      : result.target_store === 'SEMANTIC'
                      ? '2 Gists'
                      : `k*=${result.k_star} → k=${result.k_final}`
                    : '—'}
                </div>
              </div>
            </div>
          </div>

          <div className="flex-1 min-h-0">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 18, right: 92, left: 0, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis
                  dataKey="name"
                  tick={{ fontSize: 12, fill: '#334155', fontWeight: 600 }}
                  axisLine={{ stroke: '#CBD5E1' }}
                />
                <YAxis
                  domain={[0, Number(maxScore.toFixed(2))]}
                  tickFormatter={(v) => fmtVn(v, 2)}
                  tick={{ fontSize: 11, fill: '#64748B' }}
                  width={44}
                />
                <Tooltip
                  formatter={(value: any) => [fmtVn(Number(value), 4), 'Cosine Score']}
                  contentStyle={{ fontSize: 12, borderRadius: 6, borderColor: '#CBD5E1' }}
                />
                <ReferenceLine
                  y={0.48}
                  stroke="#0973BA"
                  strokeWidth={2}
                  strokeDasharray="6 4"
                  label={{
                    value: 'τ_high = 0,48',
                    position: 'right',
                    fill: '#0973BA',
                    fontSize: 11,
                    fontWeight: 700,
                  }}
                />
                <ReferenceLine
                  y={0.44}
                  stroke="#64748B"
                  strokeWidth={1.5}
                  strokeDasharray="4 4"
                  label={{
                    value: 'τ_low = 0,44',
                    position: 'right',
                    fill: '#475569',
                    fontSize: 11,
                    fontWeight: 600,
                  }}
                />
                <Bar dataKey="score" radius={[4, 4, 0, 0]} maxBarSize={68} isAnimationActive={false}>
                  {chartData.map((entry, idx) => (
                    <Cell key={`cell-${idx}`} fill={entry.fill} />
                  ))}
                  <LabelList
                    dataKey="label"
                    content={(props: any) => {
                      const { x, y, width, value } = props;
                      if (x === undefined || y === undefined || !value) return null;
                      return (
                        <text
                          x={Number(x) + Number(width) / 2}
                          y={Number(y) - 7}
                          textAnchor="middle"
                          fill="#1E293B"
                          fontSize={11}
                          fontWeight={700}
                          stroke="#FFFFFF"
                          strokeWidth={4}
                          paintOrder="stroke"
                        >
                          {value}
                        </text>
                      );
                    }}
                  />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Bottom Card: Context Inspector (Episodic Adaptive-k / SKIP / Semantic Gists) */}
        <div className="bg-white border border-slate-200 rounded-lg p-3 shadow-sm flex-1 flex flex-col min-h-0">
          <div className="flex items-center justify-between mb-2 shrink-0">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-800 flex items-center gap-1.5">
              {result?.target_store === 'SEMANTIC' ? (
                <>
                  <BookOpen className="w-4 h-4 text-[#0F766E]" />
                  <span>NGỮ CẢNH TỪ KHO NGỮ NGHĨA (SEMANTIC STORE — 2 GISTS)</span>
                </>
              ) : (
                <span>
                  {(result?.config || config) === 'C9'
                    ? 'NGỮ CẢNH HẬU TRUY XUẤT (ADAPTIVE-K, K_MIN = 6, POOL N = 20)'
                    : 'NGỮ CẢNH HẬU TRUY XUẤT (ADAPTIVE-K, K_MIN = 3)'}
                </span>
              )}
            </h3>
            {result && (
              <span className="text-[11px] font-semibold text-slate-500 tabular-nums">
                {result.decision === 'SKIP'
                  ? '0/5 đoạn được nạp (SKIP)'
                  : result.target_store === 'SEMANTIC'
                  ? `${result.semantic_gists.length} Semantic Gists được nạp`
                  : `Giữ ${result.kept_chunks.length} đoạn • Cắt bỏ ${result.dropped_chunks.length} đoạn`}
              </span>
            )}
          </div>

          <div className="flex-1 overflow-y-auto space-y-2 pr-1">
            {!result ? (
              <div className="h-full flex flex-col items-center justify-center text-slate-400 text-xs text-center px-6">
                <Layers className="w-8 h-8 mb-2 opacity-40" />
                <p>
                  Chọn một bước kịch bản ở thanh trên (B2–B4, B7) hoặc nhập câu hỏi bất kỳ và nhấn{' '}
                  <strong>Chạy truy vấn</strong> để xem phổ điểm Top-5 và ngữ cảnh được chọn.
                </p>
              </div>
            ) : result.target_store === 'SEMANTIC' && result.semantic_gists.length > 0 ? (
              result.semantic_gists.map((g) => (
                <div
                  key={g.rank}
                  className="p-2.5 rounded-md border-l-4 border-[#0F766E] bg-[#F0FDFA] border border-[#0F766E]/30"
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-bold text-[#0F766E]">
                      Semantic Gist #{g.rank} ({g.session_id || result.session_id})
                    </span>
                    <span className="text-[11px] font-bold bg-white text-[#0F766E] border border-[#0F766E]/30 px-2 py-0.5 rounded tabular-nums">
                      Cosine = {fmtVn(g.score, 4)}
                    </span>
                  </div>
                  <p className="text-xs text-slate-700 leading-relaxed">{g.content}</p>
                </div>
              ))
            ) : result.decision === 'SKIP' ? (
              <div className="space-y-2">
                <div className="p-3 rounded-md bg-slate-100 border border-slate-300 text-slate-700 text-xs">
                  <div className="font-bold text-slate-800 mb-0.5">
                    Quyết định SKIP — Không nạp ngữ cảnh Episodic (0 chunks)
                  </div>
                  <p className="text-slate-600">
                    Đỉnh điểm <code>s₁ = {fmtVn(result.s_1, 4)} &lt; τ_low = 0,44</code>. Hệ thống
                    ngắt truy xuất ngay tại Tầng 1 (0 token Tầng 2), giúp tiết kiệm tối đa prompt
                    tokens.
                  </p>
                </div>
                {result.dropped_chunks.slice(0, 3).map((ch) => (
                  <div
                    key={ch.rank}
                    className="p-2 rounded border border-dashed border-slate-300 bg-slate-50/70 opacity-75"
                  >
                    <div className="flex items-center justify-between text-[11px] text-slate-500 mb-0.5">
                      <span className="font-semibold">
                        Ứng viên #{ch.rank} (Bỏ qua do SKIP) • {ch.role}
                      </span>
                      <span className="tabular-nums font-bold">s = {fmtVn(ch.score, 4)}</span>
                    </div>
                    <p className="text-xs text-slate-500 line-clamp-2">{ch.content}</p>
                  </div>
                ))}
              </div>
            ) : (
              <>
                {result.kept_chunks.map((ch) => (
                  <div
                    key={`k-${ch.rank}`}
                    className={`p-2.5 rounded-md border-l-4 border ${
                      result.tier_used === 2
                        ? 'border-l-[#EC2027] border-red-200 bg-red-50/40'
                        : 'border-l-[#0973BA] border-[#0973BA]/30 bg-[#E6F2FA]/45'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <div className="flex items-center gap-2">
                        <span
                          className={`text-[10px] font-bold px-1.5 py-0.5 rounded text-white ${
                            result.tier_used === 2 ? 'bg-[#EC2027]' : 'bg-[#0973BA]'
                          }`}
                        >
                          GIỮ #{ch.rank}
                        </span>
                        <span className="text-[11px] font-semibold text-slate-600">
                          {ch.role} {ch.timestamp ? `• ${ch.timestamp}` : ''}
                        </span>
                      </div>
                      <span className="text-[11px] font-bold text-slate-800 tabular-nums">
                        s = {fmtVn(ch.score, 4)}
                      </span>
                    </div>
                    <p className="text-xs text-slate-800 leading-snug">{ch.content}</p>
                  </div>
                ))}
                {result.dropped_chunks.map((ch) => (
                  <div
                    key={`d-${ch.rank}`}
                    className="p-2 rounded-md border border-dashed border-slate-300 bg-slate-50 opacity-70"
                  >
                    <div className="flex items-center justify-between mb-0.5">
                      <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-slate-200 text-slate-600">
                        CẮT BỎ (Adaptive-k) #{ch.rank}
                      </span>
                      <span className="text-[11px] font-semibold text-slate-500 tabular-nums">
                        s = {fmtVn(ch.score, 4)}
                      </span>
                    </div>
                    <p className="text-xs text-slate-500 line-clamp-2">{ch.content}</p>
                  </div>
                ))}
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
