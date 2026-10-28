import json
import os
import shutil
import sys
import time
from dateutil import parser

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")
from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager, EpisodicTrace

def build_stage_c_store():
    store_path = r"c:\ncTLCN\data\benchmark_stage_c_store"
    print(f"=== KHỞI TẠO VÀ BUILD CHROMA STORE CHO GIAI ĐOẠN C TẠI {store_path} ===")
    
    if os.path.exists(store_path):
        print(f"Đang xóa thư mục store cũ nếu có: {store_path}...")
        shutil.rmtree(store_path)
    
    # Đọc 8 cuộc hội thoại ngoài mẫu (conv-41 đến conv-50, chỉ số 2 đến 9 trong locomo10_raw.json)
    raw_path = r"c:\ncTLCN\data\locomo10_raw.json"
    with open(raw_path, "r", encoding="utf-8") as f:
        locomo = json.load(f)

    # locomo[0]=conv-26 (dev), locomo[1]=conv-30 (dev)
    # locomo[2..9] = conv-41, 42, 43, 44, 47, 48, 49, 50 (8 cuộc hội thoại Out-of-Sample)
    oos_convs = locomo[2:10]
    traces = []

    for conv in oos_convs:
        sample_id = conv.get("sample_id", "")
        c_dict = conv["conversation"]
        spk_a = c_dict.get("speaker_a", "UserA")
        sessions = [k for k in c_dict.keys() if k.startswith("session_") and not k.endswith("_date_time")]

        for s_name in sessions:
            dt_raw = c_dict.get(f"{s_name}_date_time", "8 May, 2023")
            try:
                dt_iso = parser.parse(dt_raw.replace("on ", "")).isoformat()
            except Exception:
                dt_iso = "2023-05-08T12:00:00+00:00"

            turn_list = c_dict[s_name]
            for idx, turn in enumerate(turn_list):
                spk = turn.get("speaker", "user")
                role = "user" if spk == spk_a else "assistant"
                txt = turn.get("text", "")
                traces.append(EpisodicTrace(
                    content=f"[{s_name} {spk}]: {txt}",
                    role=role,
                    session_id=f"{sample_id}_{s_name}",
                    turn_id=idx + 1,
                    timestamp=dt_iso,
                    metadata={"sample_id": sample_id, "session": s_name}
                ))

    print(f"Tổng số traces hội thoại 8 cuộc Out-of-Sample: {len(traces)}")
    assert len(traces) == 5094, f"LỖI: Số traces không đúng 5094 mà là {len(traces)}"

    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name="locomo_stage_c_traces",
        backend="chroma",
        embedding_provider=embedder,
    )

    print("Bắt đầu nạp traces vào Chroma theo từng batch...")
    t0 = time.time()
    batch_size = 200
    for i in range(0, len(traces), batch_size):
        b = traces[i:i + batch_size]
        for tr in b:
            episodic_store.write_event(tr)
        print(f"  Đã nạp {min(i + batch_size, len(traces))}/{len(traces)} traces...")

    print(f"Hoàn tất nạp store trong {time.time() - t0:.2f}s! Tổng traces trong Chroma: {episodic_store.count()}")
    assert episodic_store.count() == 5094, f"LỖI: Số traces sau khi nạp là {episodic_store.count()}, không khớp 5094!"

if __name__ == "__main__":
    build_stage_c_store()
