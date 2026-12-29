import React from 'react';
import {
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
  LabelList,
} from 'recharts';
import { TrendingUp, AlertTriangle } from 'lucide-react';
import { ParetoC9Response, fmtVn, fmtInt } from '../types';

interface ParetoC9ViewProps {
  data: ParetoC9Response | null;
}

export const ParetoC9View: React.FC<ParetoC9ViewProps> = ({ data }) => {
  if (!data) {
    return (
      <div className="h-full flex items-center justify-center text-slate-500 text-sm">
        Đang tải dữ liệu Pareto &amp; C9 từ log Single-Pass...
      </div>
    );
  }

  const scatterData = data.pareto_points.map((pt) => {
    let color = '#64748B';
    let shortName = pt.code;
    if (pt.code === 'C5') {
      color = '#0973BA';
      shortName = 'C5/C6 (SP)';
    } else if (pt.code === 'C9') {
      color = '#EC2027';
      shortName = 'C9 (K_min=6)';
    } else if (pt.code === 'C2') {
      color = '#0F766E';
      shortName = 'C2 (Top-5)';
    } else if (pt.code === 'C4') {
      color = '#94A3B8';
      shortName = 'C4 (bị chi phối)';
    }
    return {
      code: pt.code,
      shortName,
      label: pt.label,
      x: pt.total_tok,
      y: pt.bootstrap_mean,
      acc100p: pt.acc_per_100_prompt,
      acc100t: pt.acc_per_100_total,
      color,
    };
  });

  return (
    <div className="flex flex-col gap-3 h-full min-h-0">
      {/* Header Banner */}
      <div className="bg-white border border-slate-200 rounded-lg px-4 py-2.5 shadow-sm flex items-center justify-between shrink-0">
        <div>
          <h2 className="text-sm font-bold text-slate-800">
            B6. Biên Pareto Chi phí – Độ chính xác &amp; Kiểm chứng C9 ({data.dataset}, N ={' '}
            {fmtInt(data.n_questions)})
          </h2>
          <p className="text-xs text-slate-500">
            Đánh đổi có kiểm soát giữa hiệu suất biên tối ưu (C5) và đóng khoảng cách độ chính xác
            (C9: K_min = 6, N = 20).
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs font-bold tabular-nums">
          <span className="px-2.5 py-1 rounded bg-[#E6F2FA] text-[#0973BA] border border-[#0973BA]/30">
            C5: 12,25 Acc/100P (−36,7% Prompt vs C2)
          </span>
          <span className="px-2.5 py-1 rounded bg-red-50 text-[#EC2027] border border-red-200">
            C9 vs C2: p = {fmtVn(data.mcnemar.C9_vs_C2.p_exact, 5)} (+
            {fmtVn(data.mcnemar.C9_vs_C2.total_tok_increase_pct, 1)}% Tổng Tok)
          </span>
        </div>
      </div>

      {/* Main 2-column grid */}
      <div className="grid grid-cols-12 gap-3 flex-1 min-h-0">
        {/* Left: Pareto Scatter Plot (6 cols) */}
        <div className="col-span-6 bg-white border border-slate-200 rounded-lg p-3.5 shadow-sm flex flex-col min-h-0">
          <div className="flex items-center justify-between mb-1.5 shrink-0">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-800 flex items-center gap-1.5">
              <TrendingUp className="w-4 h-4 text-[#0973BA]" />
              Biên Pareto: Tổng Token (P+G) vs Bootstrap QA Accuracy (%)
            </h3>
            <span className="text-[11px] text-slate-500">Góc trên-trái = Tối ưu hơn</span>
          </div>

          <div className="flex-1 min-h-0">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 22, right: 48, left: 6, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis
                  type="number"
                  dataKey="x"
                  name="Tổng Token (P+G)"
                  domain={[310, 580]}
                  tickFormatter={(v) => fmtInt(v)}
                  tick={{ fontSize: 11, fill: '#475569' }}
                  label={{
                    value: 'Tổng Token trung bình (Prompt + Gating)',
                    position: 'insideBottom',
                    offset: -10,
                    fontSize: 11,
                    fill: '#475569',
                    fontWeight: 600,
                  }}
                />
                <YAxis
                  type="number"
                  dataKey="y"
                  name="Bootstrap QA (%)"
                  domain={[35.5, 42.5]}
                  tickFormatter={(v) => `${fmtVn(v, 1)}%`}
                  tick={{ fontSize: 11, fill: '#475569' }}
                  width={50}
                />
                <Tooltip
                  cursor={{ strokeDasharray: '3 3' }}
                  content={({ active, payload }) => {
                    if (!active || !payload?.length) return null;
                    const p = payload[0].payload;
                    return (
                      <div className="bg-white border border-slate-300 rounded shadow-md p-2 text-xs tabular-nums">
                        <div className="font-bold text-slate-800 mb-1">{p.label}</div>
                        <div>Bootstrap QA: <strong>{fmtVn(p.y, 2)}%</strong></div>
                        <div>Tổng Token (P+G): <strong>{fmtVn(p.x, 1)}</strong></div>
                        <div>Hiệu suất biên: <strong>{fmtVn(p.acc100p, 2)}</strong> Acc/100P</div>
                      </div>
                    );
                  }}
                />
                <Scatter name="Cấu hình" data={scatterData} isAnimationActive={false}>
                  {scatterData.map((entry, idx) => (
                    <Cell key={`pt-${idx}`} fill={entry.color} r={8} />
                  ))}
                  <LabelList
                    dataKey="shortName"
                    content={(props: any) => {
                      const { x, y, value } = props;
                      if (x === undefined || y === undefined) return null;
                      const isC4 = String(value).startsWith('C4');
                      const isC3 = String(value) === 'C3';
                      const dx = isC4 ? 12 : isC3 ? -12 : 0;
                      const dy = isC4 ? 16 : -12;
                      const anchor = isC4 ? 'start' : isC3 ? 'end' : 'middle';
                      return (
                        <text
                          x={Number(x) + dx}
                          y={Number(y) + dy}
                          textAnchor={anchor}
                          fill={isC4 ? '#64748B' : '#1E293B'}
                          fontSize={11}
                          fontWeight={700}
                        >
                          {value}
                        </text>
                      );
                    }}
                  />
                </Scatter>
              </ScatterChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-1 text-[11px] text-slate-500 bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 shrink-0">
            <strong>Lưu ý trục X:</strong> C1 (Full-Context: 30,51% tại 3.836,2 tok) nằm xa ngoài
            phạm vi hiển thị (bị chi phối hoàn toàn bởi mọi cấu hình có truy xuất).
          </div>
        </div>

        {/* Right: Table C2 / C5 / C9 + Tier-2 N=210 Summary (6 cols) */}
        <div className="col-span-6 flex flex-col gap-3 min-h-0">
          <div className="bg-white border border-slate-200 rounded-lg p-3.5 shadow-sm flex-1 flex flex-col justify-between min-h-0">
            <div>
              <h3 className="text-xs font-bold uppercase tracking-wide text-[#0973BA] mb-2">
                Đối chiếu C2 (Baseline) — C5 (Resource Optimizer) — C9 (Đóng khoảng cách)
              </h3>
              <table className="w-full text-xs border-collapse tabular-nums">
                <thead>
                  <tr className="border-b-2 border-slate-300 text-slate-700 bg-slate-50">
                    <th className="text-left py-2 px-2 font-bold">Cấu hình</th>
                    <th className="text-right py-2 px-1.5 font-bold">Bootstrap QA</th>
                    <th className="text-right py-2 px-1.5 font-bold">Prompt</th>
                    <th className="text-right py-2 px-1.5 font-bold">Gating</th>
                    <th className="text-right py-2 px-1.5 font-bold">Tổng</th>
                    <th className="text-right py-2 px-1.5 font-bold">Acc/100P</th>
                    <th className="text-right py-2 px-1.5 font-bold">Acc/100T</th>
                  </tr>
                </thead>
                <tbody>
                  {data.c2_c5_c9_table.map((r) => {
                    const isC5 = r.code === 'C5';
                    const isC9 = r.code === 'C9';
                    return (
                      <tr
                        key={r.code}
                        className={`border-b border-slate-200 ${
                          isC5
                            ? 'bg-[#E6F2FA] font-bold text-[#0973BA]'
                            : isC9
                            ? 'bg-red-50/60 font-semibold text-slate-800'
                            : 'text-slate-700'
                        }`}
                      >
                        <td className="py-2.5 px-2">{r.label}</td>
                        <td className="py-2.5 px-1.5 text-right">
                          {fmtVn(r.bootstrap_mean, 2)}% ± {fmtVn(r.bootstrap_std, 2)}%
                        </td>
                        <td className="py-2.5 px-1.5 text-right">{fmtVn(r.prompt_tok, 1)}</td>
                        <td className="py-2.5 px-1.5 text-right">{fmtVn(r.gating_tok, 1)}</td>
                        <td className="py-2.5 px-1.5 text-right font-bold">
                          {fmtVn(r.total_tok, 1)}
                        </td>
                        <td className="py-2.5 px-1.5 text-right">
                          {fmtVn(r.acc_per_100_prompt, 2)}
                        </td>
                        <td className="py-2.5 px-1.5 text-right">
                          {fmtVn(r.acc_per_100_total, 2)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {/* C9 Note */}
            <div className="bg-amber-50 border border-amber-200 rounded-md p-2.5 text-xs text-amber-950 flex items-start gap-2 mt-2">
              <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
              <div className="leading-relaxed">
                <strong>Nhận xét (C9):</strong> Nâng <code>K_min = 6</code> và{' '}
                <code>N = 20</code> thu hẹp khoảng cách độ chính xác với C2 (41,43% vs 40,43%,{' '}
                <code>p = 0,15422</code>, chưa có ý nghĩa thống kê), nhưng tốn thêm{' '}
                <strong>{fmtVn(data.mcnemar.C9_vs_C2.total_tok_increase_pct, 1)}% tổng token</strong>{' '}
                (547,1 vs 476,4) và giảm hiệu suất biên (8,19 vs 12,25 Acc/100P).
              </div>
            </div>
          </div>

          {/* Tier-2 N=210 Highlight Strip */}
          <div className="bg-white border border-slate-200 rounded-lg p-3.5 shadow-sm shrink-0">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-xs font-bold uppercase tracking-wide text-[#EC2027]">
                KẾT QUẢ VÙNG TẦNG 2 — LÁT CẮT 1 (N = {data.tier2_cut1_n210.n} CÂU,{' '}
                {fmtVn(data.tier2_cut1_n210.pct_of_1782, 2)}%)
              </h3>
            </div>
            <div className="grid grid-cols-3 gap-2.5 text-xs tabular-nums">
              <div className="bg-slate-50 border border-slate-200 rounded p-2">
                <div className="text-slate-500 font-semibold">C4 (Ngưỡng đơn 0,48)</div>
                <div className="text-base font-bold text-slate-700 mt-0.5">
                  {fmtVn(data.tier2_cut1_n210.C4_pct, 2)}%{' '}
                  <span className="text-xs font-normal text-slate-500">
                    ({data.tier2_cut1_n210.C4_ok}/210)
                  </span>
                </div>
              </div>
              <div className="bg-[#E6F2FA] border border-[#0973BA]/40 rounded p-2">
                <div className="text-[#0973BA] font-semibold">C5 (V3 Tầng 2 SP)</div>
                <div className="text-base font-bold text-[#0973BA] mt-0.5">
                  {fmtVn(data.tier2_cut1_n210.C5_pct, 2)}%{' '}
                  <span className="text-xs font-normal">
                    ({data.tier2_cut1_n210.C5_ok}/210)
                  </span>
                </div>
                <div className="text-[11px] font-bold text-[#16A34A]">
                  +14,29% vs C4 (p = {fmtVn(data.tier2_cut1_n210.p_C5_vs_C4, 5)})
                </div>
              </div>
              <div className="bg-slate-50 border border-slate-200 rounded p-2">
                <div className="text-slate-500 font-semibold">C2 (Always Top-5)</div>
                <div className="text-base font-bold text-slate-700 mt-0.5">
                  {fmtVn(data.tier2_cut1_n210.C2_pct, 2)}%{' '}
                  <span className="text-xs font-normal text-slate-500">
                    ({data.tier2_cut1_n210.C2_ok}/210)
                  </span>
                </div>
                <div className="text-[11px] text-slate-500">Không khác C2 (p = 1,00000)</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
