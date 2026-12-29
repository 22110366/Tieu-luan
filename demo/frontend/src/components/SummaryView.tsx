import React from 'react';
import { Award, Zap, ShieldCheck, MessageSquare } from 'lucide-react';

interface SummaryViewProps {
  onOpenFreeQA: () => void;
}

export const SummaryView: React.FC<SummaryViewProps> = ({ onOpenFreeQA }) => {
  return (
    <div className="flex flex-col gap-3.5 h-full min-h-0 justify-between">
      {/* 3 Big Headline KPI Cards */}
      <div className="grid grid-cols-3 gap-3.5 shrink-0">
        <div className="bg-white border-t-4 border-t-[#0973BA] border border-slate-200 rounded-lg p-4 shadow-sm">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-xs font-bold uppercase tracking-wide text-slate-500">
              Hiệu suất Biên Pareto (Lát cắt 1)
            </span>
            <Award className="w-5 h-5 text-[#0973BA]" />
          </div>
          <div className="text-3xl font-extrabold text-[#0973BA] tabular-nums">
            12,25 <span className="text-base font-bold">Acc/100P</span>
          </div>
          <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">
            C5 Single-Pass đạt hiệu suất sử dụng token cao nhất trên tập N = 1.782 (so với C2 đạt
            8,47 Acc/100P; tổng P+G đạt 10,80 Acc/100T).
          </p>
        </div>

        <div className="bg-white border-t-4 border-t-[#16A34A] border border-slate-200 rounded-lg p-4 shadow-sm">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-xs font-bold uppercase tracking-wide text-slate-500">
              Tiết kiệm Chi phí Ngữ cảnh vs C2
            </span>
            <Zap className="w-5 h-5 text-[#16A34A]" />
          </div>
          <div className="text-3xl font-extrabold text-[#16A34A] tabular-nums">
            −36,7% <span className="text-base font-bold">Prompt Tok</span>
          </div>
          <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">
            Giảm từ 476,4 xuống 301,8 prompt tokens/lượt (−28,1% tổng token P+G: 342,4 vs 476,4)
            nhờ kết hợp Gating SKIP và cắt thích ứng Adaptive-k (K_min = 3).
          </p>
        </div>

        <div className="bg-white border-t-4 border-t-[#0F766E] border border-slate-200 rounded-lg p-4 shadow-sm">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-xs font-bold uppercase tracking-wide text-slate-500">
              Tổng quát hóa Ngoài phân phối (OOD)
            </span>
            <ShieldCheck className="w-5 h-5 text-[#0F766E]" />
          </div>
          <div className="text-3xl font-extrabold text-[#0F766E] tabular-nums">
            10,75% <span className="text-base font-bold">Tầng 2 (≤ 15%)</span>
          </div>
          <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">
            Giữ nguyên tham số đóng băng sang 400 câu LongMemEval (197.352 traces): đạt 14/43
            (32,56%) ở vùng Tầng 2 so với 0/43 của C4 (p = 0,00012).
          </p>
        </div>
      </div>

      {/* 2-Column Summary */}
      <div className="grid grid-cols-2 gap-3.5 flex-1 min-h-0">
        <div className="bg-white border border-slate-200 rounded-lg p-4 shadow-sm flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-bold text-[#0973BA] mb-2.5">Kết quả chính</h3>
            <ul className="space-y-2.5 text-xs text-slate-700 leading-relaxed">
              <li>
                <strong>1. Retrieval Gating 2 tầng trên LLM đóng băng:</strong> Kết hợp Dual Probe{' '}
                (<code>s₁, Δs</code>) và trọng tài TA-ARE (<code>40,7</code> gating tokens/câu ở
                Cut 1).
              </li>
              <li>
                <strong>2. Hiệu quả ở vùng Tầng 2:</strong> Trên 210 câu vùng Tầng 2 Lát cắt 1, C5
                đạt <strong>35,71%</strong> vượt C4 (21,43%, <code>p = 0,00001</code>), không khác
                C2 (35,71%, <code>p = 1,00000</code>).
              </li>
              <li>
                <strong>3. Đánh đổi Accuracy – Token:</strong> C5 tối ưu chi phí (12,25 Acc/100P,
                342,4 tổng token); C9 nâng độ chính xác (41,43%, <code>p = 0,15422</code> vs C2)
                nhưng tốn thêm 14,8% tổng token.
              </li>
              <li>
                <strong>4. Kiểm thử hệ thống:</strong> 41/41 unit test đạt, vận hành ở chế độ chỉ
                đọc <code>eval_mode = True</code> (<code>Δ = 0</code> bản ghi).
              </li>
            </ul>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4 shadow-sm flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-bold text-[#EC2027] mb-2.5">Hạn chế &amp; Hướng phát triển</h3>
            <ul className="space-y-2.5 text-xs text-slate-700 leading-relaxed">
              <li>
                <strong>1. Đánh đổi độ chính xác ở C5:</strong> Thấp hơn C2 3,37 đpt trên mẫu ghép
                cặp Lát cắt 1 (<code>p = 0,00001</code>) do cắt sàn <code>K_min = 3</code> và các ca
                SKIP.
              </li>
              <li>
                <strong>2. Giới hạn Bi-encoder:</strong> Nhóm <code>temporal-reasoning</code> OOD
                (4,6%) và Multi-hop bị giới hạn xếp hạng — hướng phát triển: Hybrid Retrieval
                (BM25 + Dense) và Cross-Encoder Reranker.
              </li>
              <li>
                <strong>3. Phạm vi Semantic Store:</strong> Kích hoạt 0/1.782 trên benchmark chính
                (kiểm chứng riêng 8/8 định tuyến qua Controlled Probe); đọc phối hợp 2 kho &amp; cập
                nhật tri thức dành cho KLTN.
              </li>
              <li>
                <strong>4. Đối chứng Tầng 2:</strong> TA-ARE thiên về <code>[YES]</code> (94,29%
                Cut 1; 97,67% Cut 2) và chưa chạy đối chứng với C4 hạ ngưỡng tĩnh 0,44 (đưa vào hướng
                phát triển).
              </li>
            </ul>
          </div>
        </div>
      </div>

      {/* Bottom CTA Banner */}
      <div className="bg-[#0973BA] text-white rounded-lg px-5 py-3.5 shadow-sm flex items-center justify-between shrink-0">
        <div>
          <div className="text-sm font-bold">
            Kết thúc phần minh họa — Sẵn sàng trao đổi cùng Hội đồng
          </div>
          <div className="text-xs text-sky-100 mt-0.5">
            Chuyển sang chế độ Hỏi tự do để nhập câu hỏi kiểm thử trực tiếp lên kho ChromaDB chỉ đọc
            (eval_mode = True).
          </div>
        </div>
        <button
          onClick={onOpenFreeQA}
          className="px-4 py-2.5 bg-white hover:bg-sky-50 text-[#0973BA] font-bold text-xs rounded-md shadow-sm flex items-center gap-2 transition-colors shrink-0"
        >
          <MessageSquare className="w-4 h-4" />
          <span>Quay về Hỏi tự do (Q&amp;A Hội đồng)</span>
        </button>
      </div>
    </div>
  );
};
