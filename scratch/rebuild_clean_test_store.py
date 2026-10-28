import json
import os
import shutil
import sys
import time
from dateutil import parser

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")
from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager, EpisodicTrace

def rebuild_clean_store():
    store_path = r"c:\ncTLCN\data\benchmark_test_store"
    print(f"=== BƯỚC T2: XÓA SẠCH VÀ REBUILD CHROMA TEST STORE TẠI {store_path} ===")
    
    # 1. Xóa sạch thư mục Chroma cũ đã bị ô nhiễm
    if os.path.exists(store_path):
        print(f"Đang xóa thư mục ô nhiễm: {store_path}...")
        shutil.rmtree(store_path)
        print("Đã xóa sạch thư mục cũ thành công!")
    
    # 2. Đọc lại đúng 4 cuộc hội thoại kiểm thử gốc (conv-47..50)
    raw_path = r"c:\ncTLCN\data\locomo10_raw.json"
    with open(raw_path, "r", encoding="utf-8") as f:
        locomo = json.load(f)

    test_convs = [locomo[6], locomo[7], locomo[8], locomo[9]]
    test_traces = []

    for c_idx, conv in enumerate(test_convs):
        sample_id = conv.get("sample_id", f"conv_{c_idx+6}")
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
                test_traces.append(EpisodicTrace(
                    content=f"[{s_name} {spk}]: {txt}",
                    role=role,
                    session_id=f"{sample_id}_{s_name}",
                    turn_id=idx + 1,
                    timestamp=dt_iso,
                    metadata={"sample_id": sample_id, "session": s_name}
                ))

    print(f"Tổng số traces hội thoại gốc thu thập: {len(test_traces)}")
    assert len(test_traces) == 2447, f"LỖI: Số traces không đúng 2447 mà là {len(test_traces)}"

    # 3. Khởi tạo store mới tinh và nạp đúng 2,447 traces
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name="locomo_test_traces",
        backend="chroma",
        embedding_provider=embedder,
    )

    print(f"Số lượng trace ban đầu trong store mới: {episodic_store.count()} (phải là 0)")
    assert episodic_store.count() == 0, f"LỖI: Store mới khởi tạo nhưng count={episodic_store.count()}"

    print(f"Đang nạp 2,447 traces vào ChromaDB theo lô...")
    t0 = time.perf_counter()
    batch_size = 200
    for i in range(0, len(test_traces), batch_size):
        batch = test_traces[i:i+batch_size]
        for tr in batch:
            episodic_store.write_event(tr)
        print(f"  - Đã nạp {min(i+batch_size, len(test_traces))}/{len(test_traces)} traces...")
    
    elapsed = time.perf_counter() - t0
    final_count = episodic_store.count()
    print(f"\n>>> KẾT QUẢ REBUILD T2: Hoàn thành nạp trong {elapsed:.2f}s!")
    print(f">>> SỐ LƯỢNG TRACE CHÍNH XÁC TRONG STORE: {final_count} / 2,447")
    assert final_count == 2447, f"LỖI: Số lượng sau khi nạp là {final_count}, không bằng 2447!"
    print(">>> XÁC NHẬN BƯỚC T2 THÀNH CÔNG 100%!")

if __name__ == "__main__":
    rebuild_clean_store()
