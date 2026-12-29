import React, { useEffect, useState, useCallback } from 'react';
import { ShieldCheck, Flame, Radio, History, MessageSquare, Database } from 'lucide-react';
import {
  ConfigType,
  HealthResponse,
  ModeType,
  OodBenchResponse,
  ParetoC9Response,
  PresetsResponse,
  QueryResult,
  WarmupResponse,
  fmtInt,
  fmtVn,
} from './types';
import { XRayView } from './components/XRayView';
import { OodBenchView } from './components/OodBenchView';
import { ParetoC9View } from './components/ParetoC9View';
import { SummaryView } from './components/SummaryView';

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [presetsData, setPresetsData] = useState<PresetsResponse | null>(null);
  const [oodData, setOodData] = useState<OodBenchResponse | null>(null);
  const [paretoData, setParetoData] = useState<ParetoC9Response | null>(null);

  const [mode, setMode] = useState<ModeType>('replay');
  const [activeStep, setActiveStep] = useState<number>(1);
  const [isFreeMode, setIsFreeMode] = useState<boolean>(false);
  const [step4Variant, setStep4Variant] = useState<'STEP4_MAIN' | 'STEP4_MIRAGE'>('STEP4_MAIN');

  const [query, setQuery] = useState<string>('');
  const [config, setConfig] = useState<ConfigType>('C5');
  const [sessionId, setSessionId] = useState<string>('conv-47');
  const [activePresetId, setActivePresetId] = useState<string | null>(null);

  const [loading, setLoading] = useState<boolean>(false);
  const [result, setResult] = useState<QueryResult | null>(null);
  const [dbDelta, setDbDelta] = useState<number>(0);

  const [warmingUp, setWarmingUp] = useState<boolean>(false);
  const [warmupInfo, setWarmupInfo] = useState<WarmupResponse | null>(null);

  // Initial fetch of health, presets, and benchmarks
  useEffect(() => {
    fetch('/api/health')
      .then((r) => r.json())
      .then((d: HealthResponse) => setHealth(d))
      .catch(() => {});

    fetch('/api/presets')
      .then((r) => r.json())
      .then((d: PresetsResponse) => setPresetsData(d))
      .catch(() => {});

    fetch('/api/benchmarks/ood')
      .then((r) => r.json())
      .then((d: OodBenchResponse) => setOodData(d))
      .catch(() => {});

    fetch('/api/benchmarks/pareto-c9')
      .then((r) => r.json())
      .then((d: ParetoC9Response) => setParetoData(d))
      .catch(() => {});
  }, []);

  const executeQuery = useCallback(
    async (
      qText: string,
      cfg: ConfigType,
      sid: string,
      runMode: ModeType,
      presetId: string | null
    ) => {
      if (!qText.trim()) return;
      setLoading(true);
      try {
        const resp = await fetch('/api/query', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            query: qText,
            config: cfg,
            session_id: sid,
            mode: runMode,
            preset_id: presetId,
          }),
        });
        const data: QueryResult = await resp.json();
        setResult(data);
        setDbDelta(data.db_delta ?? 0);
      } catch (err) {
        setResult(null);
      } finally {
        setLoading(false);
      }
    },
    []
  );

  const loadPresetAndRun = useCallback(
    (presetId: string, overrideMode?: ModeType) => {
      const presets = presetsData?.presets;
      if (!presets || !presets[presetId]) return;
      const p = presets[presetId];
      const q = p.query as string;
      const cfg = (p.config as ConfigType) || 'C5';
      const sid = (p.session_id as string) || 'conv-47';
      setQuery(q);
      setConfig(cfg);
      setSessionId(sid);
      setActivePresetId(presetId);
      executeQuery(q, cfg, sid, overrideMode || mode, presetId);
    },
    [presetsData, mode, executeQuery]
  );

  const handleSelectStep = (stepNum: number) => {
    setIsFreeMode(false);
    setActiveStep(stepNum);
    if (stepNum === 1) {
      setActivePresetId(null);
      setResult(null);
      setQuery('');
      return;
    }
    if (stepNum === 2) {
      loadPresetAndRun('P07');
    } else if (stepNum === 3) {
      loadPresetAndRun('P05');
    } else if (stepNum === 4) {
      setStep4Variant('STEP4_MAIN');
      loadPresetAndRun('STEP4_MAIN');
    } else if (stepNum === 7) {
      loadPresetAndRun('P01');
    }
  };

  const handleSelectStep4Variant = (variant: 'STEP4_MAIN' | 'STEP4_MIRAGE') => {
    setStep4Variant(variant);
    loadPresetAndRun(variant);
  };

  const handleOpenFreeQA = () => {
    setIsFreeMode(true);
    setActiveStep(0);
    setActivePresetId(null);
    setConfig('C5');
    setSessionId('conv-47');
    setQuery('What did Melanie paint in 2022?');
    setResult(null);
  };

  const handleWarmup = async () => {
    setWarmingUp(true);
    try {
      const r = await fetch('/api/warmup', { method: 'POST' });
      const d: WarmupResponse = await r.json();
      setWarmupInfo(d);
      setDbDelta(d.db_delta ?? 0);
    } catch {
      // ignore
    } finally {
      setWarmingUp(false);
    }
  };

  const handleToggleMode = (nextMode: ModeType) => {
    setMode(nextMode);
    if (activePresetId && query.trim() && (activeStep === 2 || activeStep === 3 || activeStep === 4 || activeStep === 7)) {
      executeQuery(query, config, sessionId, nextMode, activePresetId);
    }
  };

  const stepButtons = [
    { step: 1, short: 'B1 Giới thiệu', time: '0:00' },
    { step: 2, short: 'B2 P07 RETRIEVE', time: '0:20' },
    { step: 3, short: 'B3 P05 SKIP', time: '1:00' },
    { step: 4, short: 'B4 Tầng 2 Cut 1', time: '1:35' },
    { step: 5, short: 'B5 OOD N=400', time: '2:25' },
    { step: 6, short: 'B6 Pareto C2/C5/C9', time: '3:05' },
    { step: 7, short: 'B7 P01 Semantic', time: '4:00' },
    { step: 8, short: 'B8 Tổng kết', time: '4:40' },
  ];

  const currentView = isFreeMode
    ? 'xray'
    : activeStep === 5
    ? 'ood'
    : activeStep === 6
    ? 'pareto'
    : activeStep === 8
    ? 'summary'
    : 'xray';

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-[#F8FAFC] text-[#1E293B] select-none">
      {/* FIXED TOP BAR (56px) */}
      <header className="h-14 bg-white border-b border-slate-200 px-4 flex items-center justify-between shrink-0 shadow-xs">
        <div className="flex items-center gap-3">
          <div className="h-8 w-8 rounded-md bg-[#0973BA] text-white font-extrabold text-xs flex items-center justify-center shadow-xs">
            V3
          </div>
          <div>
            <div className="text-sm font-bold text-slate-900 leading-tight">
              Dual-Memory &amp; Retrieval Gating
            </div>
            <div className="text-[11px] text-slate-500 leading-tight">
              TLCN Khoa CNTT • HCM-UTE • Phạm Quốc Long (22110366) • GVHD: ThS. Đoàn Minh Trí
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          {/* ChromaDB Counts */}
          {health && (
            <div className="hidden xl:flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-50 border border-slate-200 text-[11px] text-slate-600 tabular-nums">
              <Database className="w-3.5 h-3.5 text-[#0973BA]" />
              <span>
                {fmtInt(health.chromadb.episodic_count)} Epi / {fmtInt(health.chromadb.semantic_count)}{' '}
                Sem
              </span>
            </div>
          )}

          {/* Read-only eval_mode badge */}
          <div
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded-md border text-xs font-bold tabular-nums ${
              dbDelta === 0
                ? 'bg-emerald-50 border-emerald-300 text-[#16A34A]'
                : 'bg-red-50 border-red-300 text-[#EC2027]'
            }`}
            title="Kho ChromaDB được khóa ở chế độ chỉ đọc trong suốt phiên trình diễn"
          >
            <ShieldCheck className="w-4 h-4" />
            <span>eval_mode = True • Δ = {dbDelta} bản ghi</span>
          </div>

          {/* LIVE / REPLAY LOG Mode Switch */}
          <div className="inline-flex items-center bg-slate-100 p-0.5 rounded-md border border-slate-300">
            <button
              onClick={() => handleToggleMode('live')}
              className={`px-2.5 py-1 rounded text-xs font-bold flex items-center gap-1 transition-all ${
                mode === 'live'
                  ? 'bg-[#16A34A] text-white shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Radio className="w-3.5 h-3.5" />
              <span>LIVE</span>
            </button>
            <button
              onClick={() => handleToggleMode('replay')}
              className={`px-2.5 py-1 rounded text-xs font-bold flex items-center gap-1 transition-all ${
                mode === 'replay'
                  ? 'bg-[#0973BA] text-white shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <History className="w-3.5 h-3.5" />
              <span>REPLAY LOG</span>
            </button>
          </div>

          {/* Warm-up Model Button */}
          <button
            onClick={handleWarmup}
            disabled={warmingUp}
            className="px-2.5 py-1.5 rounded-md border border-slate-300 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700 flex items-center gap-1.5 transition-colors tabular-nums"
          >
            <Flame className={`w-3.5 h-3.5 text-amber-500 ${warmingUp ? 'animate-pulse' : ''}`} />
            <span>
              {warmingUp
                ? 'Đang làm nóng...'
                : warmupInfo
                ? `Sẵn sàng (${fmtVn(warmupInfo.total_ms, 0)} ms)`
                : 'Warm-up Model'}
            </span>
          </button>
        </div>
      </header>

      {/* GUIDED 8-STEP STEPPER (48px) */}
      <nav className="h-12 bg-slate-50 border-b border-slate-200 px-4 flex items-center justify-between gap-2 shrink-0">
        <div className="flex items-center gap-1.5 overflow-x-auto">
          {stepButtons.map((sb) => {
            const active = !isFreeMode && activeStep === sb.step;
            return (
              <button
                key={sb.step}
                onClick={() => handleSelectStep(sb.step)}
                className={`px-2.5 py-1.5 rounded-md text-xs font-semibold flex items-center gap-1.5 transition-all whitespace-nowrap border ${
                  active
                    ? 'bg-[#0973BA] text-white border-[#0973BA] shadow-xs'
                    : 'bg-white text-slate-700 border-slate-200 hover:border-[#0973BA]/50 hover:text-[#0973BA]'
                }`}
              >
                <span>{sb.short}</span>
                <span
                  className={`text-[10px] tabular-nums ${
                    active ? 'text-sky-100' : 'text-slate-400'
                  }`}
                >
                  {sb.time}
                </span>
              </button>
            );
          })}
        </div>

        <button
          onClick={handleOpenFreeQA}
          className={`px-3 py-1.5 rounded-md text-xs font-bold flex items-center gap-1.5 transition-all shrink-0 border ${
            isFreeMode
              ? 'bg-[#EC2027] text-white border-[#EC2027] shadow-xs'
              : 'bg-white text-[#EC2027] border-[#EC2027]/40 hover:bg-red-50'
          }`}
        >
          <MessageSquare className="w-3.5 h-3.5" />
          <span>Hỏi tự do</span>
        </button>
      </nav>

      {/* MAIN WORKSPACE (100vh - 104px, locked height) */}
      <main className="flex-1 min-h-0 p-3 overflow-hidden select-text">
        {currentView === 'xray' && (
          <XRayView
            activeStep={activeStep}
            isFreeMode={isFreeMode}
            mode={mode}
            query={query}
            setQuery={setQuery}
            config={config}
            setConfig={setConfig}
            sessionId={sessionId}
            setSessionId={setSessionId}
            step4Variant={step4Variant}
            onSelectStep4Variant={handleSelectStep4Variant}
            loading={loading}
            result={result}
            onRunQuery={() =>
              executeQuery(query, config, sessionId, mode, isFreeMode ? null : activePresetId)
            }
            onJumpStep={handleSelectStep}
            onSwitchToReplay={() => handleToggleMode('replay')}
          />
        )}
        {currentView === 'ood' && <OodBenchView data={oodData} />}
        {currentView === 'pareto' && <ParetoC9View data={paretoData} />}
        {currentView === 'summary' && <SummaryView onOpenFreeQA={handleOpenFreeQA} />}
      </main>
    </div>
  );
}
