import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { ShieldCheck, AlertCircle, BarChart3 } from 'lucide-react';
import { OodBenchResponse, fmtVn, fmtInt } from '../types';

interface OodBenchViewProps {
  data: OodBenchResponse | null;
}

export const OodBenchView: React.FC<OodBenchViewProps> = ({ data }) => {
  if (!data) {
    return (
      <div className="h-full flex items-center justify-center text-slate-500 text-sm">
        Đang tải dữ liệu Lát cắt 2 OOD từ log Single-Pass...
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3 h-full min-h-0">
      {/* Header Banner */}
      <div className="bg-white border border-slate-200 rounded-lg px-4 py-2.5 shadow-sm flex items-center justify-between shrink-0">
        <div>
          <h2 className="text-sm font-bold text-slate-800">
            B5. Đánh giá Tổng quát hóa Ngoài phân phối — {data.dataset} (N = {fmtInt(data.n_questions)} câu)
          </h2>
          <p className="text-xs text-slate-500">
            Kho haystack thực tế: <strong>{fmtInt(data.haystack_traces)} traces</strong> • Giữ nguyên
            100% bộ tham số đóng băng từ Dev (không tinh chỉnh lại).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="px-3 py-1.5 rounded-md bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-bold flex items-center gap-1.5 tabular-nums">
            <ShieldCheck className="w-4 h-4 text-[#16A34A]" />
            <span>
              Tầng 2 OOD: {fmtVn(data.tier2_ood.pct_of_400, 2)}% ({data.tier2_ood.n}/400) ≤ 15%
            </span>
          </div>
          <div className="px-3 py-1.5 rounded-md bg-[#E6F2FA] border border-[#0973BA]/30 text-[#0973BA] text-xs font-bold tabular-nums">
            C5 vs C4: p = {fmtVn(data.mcnemar_c5_vs_c4.p_exact, 5)} (NS)
          </div>
        </div>
      </div>

      {/* Main 2-column content */}
      <div className="grid grid-cols-12 gap-3 flex-1 min-h-0">
        {/* Left: Table + Footnotes (6 cols) */}
        <div className="col-span-6 bg-white border border-slate-200 rounded-lg p-3.5 shadow-sm flex flex-col justify-between min-h-0">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wide text-[#0973BA] mb-2">
              BẢNG KẾT QUẢ LÁT CẮT 2 OOD (N = 400)
            </h3>
            <table className="w-full text-xs border-collapse tabular-nums">
              <thead>
                <tr className="border-b-2 border-slate-300 text-slate-700 bg-slate-50">
                  <th className="text-left py-2 px-2 font-bold">Cấu hình</th>
                  <th className="text-right py-2 px-2 font-bold">Bootstrap QA (%)</th>
                  <th className="text-right py-2 px-2 font-bold">Prompt Tok</th>
                  <th className="text-right py-2 px-2 font-bold">Tổng (P+G)</th>
                  <th className="text-right py-2 px-2 font-bold">Acc/100P</th>
                  <th className="text-right py-2 px-2 font-bold">Acc/100T</th>
                </tr>
              </thead>
              <tbody>
                {data.main_table.map((r) => {
                  const isC5 = r.code === 'C5';
                  return (
                    <tr
                      key={r.code}
                      className={`border-b border-slate-200 ${
                        isC5 ? 'bg-[#E6F2FA] font-bold text-[#0973BA]' : 'text-slate-700'
                      }`}
                    >
                      <td className="py-2.5 px-2">{r.label}</td>
                      <td className="py-2.5 px-2 text-right">
                        {fmtVn(r.bootstrap_mean, 2)}% ± {fmtVn(r.bootstrap_std, 2)}%
                      </td>
                      <td className="py-2.5 px-2 text-right">{fmtVn(r.prompt_tok, 1)}</td>
                      <td className="py-2.5 px-2 text-right">{fmtVn(r.total_tok, 1)}</td>
                      <td className="py-2.5 px-2 text-right">{fmtVn(r.acc_per_100_prompt, 2)}</td>
                      <td className="py-2.5 px-2 text-right">{fmtVn(r.acc_per_100_total, 2)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>

            {/* Footnotes */}
            <div className="mt-3 space-y-1.5 text-xs text-slate-600 bg-slate-50 border border-slate-200 rounded-md p-2.5 leading-relaxed">
              <div>
                <strong>• C1 (Full-Context):</strong> suy giảm mạnh còn{' '}
                <strong className="text-[#EC2027] tabular-nums">
                  {fmtVn(data.footnote_c1.bootstrap_mean, 2)}% ± {fmtVn(data.footnote_c1.bootstrap_std, 2)}%
                </strong>{' '}
                (tốn {fmtVn(data.footnote_c1.prompt_tok, 1)} prompt tokens — do giới hạn cửa sổ ngữ
                cảnh và suy thoái chú ý).
              </div>
              <div>
                <strong>• C6 (V2 Macro-Routing):</strong> đạt{' '}
                <strong className="tabular-nums">{fmtVn(data.footnote_c6.bootstrap_mean, 2)}%</strong>{' '}
                ({fmtVn(data.footnote_c6.prompt_tok, 1)} Prompt / {fmtVn(data.footnote_c6.total_tok, 1)}{' '}
                Tổng), tương đương C5 trên tập OOD.
              </div>
              <div>
                <strong>• Vùng Tầng 2 OOD (43/400 câu):</strong> C5 đạt{' '}
                <strong className="text-[#0973BA] tabular-nums">
                  {fmtVn(data.tier2_ood.c5_pct, 2)}% ({data.tier2_ood.c5_ok}/{data.tier2_ood.n})
                </strong>{' '}
                so với C4{' '}
                <strong className="text-[#EC2027] tabular-nums">
                  0,00% ({data.tier2_ood.c4_ok}/{data.tier2_ood.n}, p = {fmtVn(data.tier2_ood.p_exact, 5)})
                </strong>
                .
              </div>
            </div>
          </div>

          {/* OOD Bottleneck Note */}
          <div className="mt-2 bg-amber-50 border border-amber-200 rounded-md p-2.5 text-xs text-amber-900 flex items-start gap-2">
            <AlertCircle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
            <div>
              <strong>Hạn chế trên OOD:</strong> Độ chính xác giảm ở{' '}
              <code>temporal-reasoning</code> (<strong>4,6%</strong>) và{' '}
              <code>knowledge-update</code> (<strong>36,1%</strong>) do hạn chế của Bi-encoder/cosine
              và sàn <code>K_min = 3</code>.
            </div>
          </div>
        </div>

        {/* Right: 6 OOD Categories Grouped BarChart (6 cols) */}
        <div className="col-span-6 bg-white border border-slate-200 rounded-lg p-3.5 shadow-sm flex flex-col min-h-0">
          <div className="flex items-center justify-between mb-2 shrink-0">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-800 flex items-center gap-1.5">
              <BarChart3 className="w-4 h-4 text-[#0973BA]" />
              Phân rã Độ chính xác theo 6 Nhóm năng lực OOD (N = 400)
            </h3>
            <span className="text-[11px] text-slate-500">Direct QA Accuracy (%)</span>
          </div>

          <div className="flex-1 min-h-0">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={data.categories_6}
                margin={{ top: 14, right: 16, left: 0, bottom: 16 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis
                  dataKey="display"
                  tick={{ fontSize: 11, fill: '#334155', fontWeight: 600 }}
                  interval={0}
                  angle={-10}
                  textAnchor="end"
                  height={44}
                />
                <YAxis
                  domain={[0, 100]}
                  ticks={[0, 20, 40, 60, 80, 100]}
                  tickFormatter={(v) => `${v}%`}
                  tick={{ fontSize: 11, fill: '#64748B' }}
                  width={42}
                />
                <Tooltip
                  formatter={(v: any, name: string) => [`${fmtVn(Number(v), 1)}%`, name]}
                  contentStyle={{ fontSize: 12, borderRadius: 6 }}
                />
                <Legend wrapperStyle={{ fontSize: 12, paddingTop: 4 }} />
                <Bar dataKey="C2" name="C2 (Always Top-5)" fill="#64748B" radius={[3, 3, 0, 0]} isAnimationActive={false} />
                <Bar dataKey="C4" name="C4 (Ngưỡng đơn 0,48)" fill="#94A3B8" radius={[3, 3, 0, 0]} isAnimationActive={false} />
                <Bar dataKey="C5" name="C5 (Đề xuất SP)" fill="#0973BA" radius={[3, 3, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};
