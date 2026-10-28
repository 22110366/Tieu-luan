import os
import sys
import json
import time
import requests

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

TARGET_MODEL = "gemini-3.5-flash-lite"

def main():
    print("=" * 80)
    print("KIỂM TRA TOÀN DIỆN TRƯỚC KHI TIẾP TỤC VIỆC U (STAGE B BENCHMARK)")
    print("=" * 80)

    # 1. Đọc các API Key từ .env
    env_path = r"c:\ncTLCN\.env"
    keys_dict = {}
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line_s = line.strip()
                if "=" in line_s and not line_s.startswith("#"):
                    k, v = line_s.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if k.startswith("GEMINI_API_KEY"):
                        keys_dict[k] = v

    print(f"\n[BƯỚC 1] KIỂM TRA TOÀN BỘ KEY POOL ({len(keys_dict)} keys: {list(keys_dict.keys())}):")
    key_results = {}
    working_key = None

    for key_name, key_val in keys_dict.items():
        masked = f"...{key_val[-6:]}" if len(key_val) >= 6 else key_val
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{TARGET_MODEL}:generateContent?key={key_val}"
        t0 = time.perf_counter()
        try:
            r = requests.post(
                url,
                json={"contents": [{"parts": [{"text": "Ping"}]}]},
                headers={"Content-Type": "application/json"},
                timeout=15.0
            )
            lat_ms = (time.perf_counter() - t0) * 1000
            if r.status_code == 200:
                data = r.json()
                reply_text = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
                key_results[key_name] = {
                    "status": "PASS",
                    "code": 200,
                    "latency_ms": round(lat_ms, 1),
                    "note": f"HTTP 200 OK (Phản hồi: '{reply_text[:20]}...')",
                    "masked": masked
                }
                if working_key is None:
                    working_key = key_val
            else:
                err_text = r.text[:200].replace("\n", " ")
                key_results[key_name] = {
                    "status": "FAIL",
                    "code": r.status_code,
                    "latency_ms": round(lat_ms, 1),
                    "note": f"HTTP {r.status_code} - {err_text}",
                    "masked": masked
                }
        except Exception as e:
            lat_ms = (time.perf_counter() - t0) * 1000
            key_results[key_name] = {
                "status": "FAIL",
                "code": "EXCEPTION",
                "latency_ms": round(lat_ms, 1),
                "note": str(e),
                "masked": masked
            }

    for kn, res in key_results.items():
        print(f"  * {kn} ({res['masked']}): {res['status']} | Code={res['code']} | Độ trễ={res['latency_ms']}ms | Lý do: {res['note']}")

    # 2. KIỂM TRA MODEL CÒN TỒN TẠI KHÔNG
    print(f"\n[BƯỚC 2] KIỂM TRA MODEL CÒN TỒN TẠI KHÔNG (GET /v1beta/models):")
    if working_key is None:
        print("  LỖI: Không có key nào PASS ở Bước 1 để gọi GET /v1beta/models!")
        model_found = False
    else:
        url_models = f"https://generativelanguage.googleapis.com/v1beta/models?key={working_key}"
        try:
            r_mod = requests.get(url_models, timeout=15.0)
            if r_mod.status_code == 200:
                models_data = r_mod.json().get("models", [])
                model_names = [m.get("name", "") for m in models_data]
                target_full = f"models/{TARGET_MODEL}"
                model_found = target_full in model_names
                print(f"  - Tổng số model trả về từ API: {len(models_data)}")
                print(f"  - Target model '{target_full}': {'CÓ MẶT (PASS)' if model_found else 'KHÔNG TÌM THẤY (FAIL)'}")
                
                # In thông tin chi tiết về target model
                if model_found:
                    for m in models_data:
                        if m.get("name") == target_full:
                            print(f"    + Display Name: {m.get('displayName')}")
                            print(f"    + Input Token Limit: {m.get('inputTokenLimit')}")
                            print(f"    + Output Token Limit: {m.get('outputTokenLimit')}")
                            print(f"    + Supported Methods: {m.get('supportedGenerationMethods')}")
                else:
                    print("  CÁC MODEL HIỆN CÓ:")
                    for m in models_data:
                        print(f"    + {m.get('name')}")
            else:
                print(f"  LỖI: Gọi GET /v1beta/models thất bại: HTTP {r_mod.status_code} - {r_mod.text[:200]}")
                model_found = False
        except Exception as e:
            print(f"  LỖI: Exception khi gọi GET /v1beta/models: {e}")
            model_found = False

    # 3. KIỂM TRA TOÀN VẸN DỮ LIỆU
    print(f"\n[BƯỚC 3] KIỂM TRA TOÀN VẸN DỮ LIỆU:")
    
    # 3.1. Đếm dòng jsonl
    log_path = r"c:\ncTLCN\data\benchmark_stage_b_runs.jsonl"
    line_count = 0
    config_counts = {}
    uids = []
    if os.path.exists(log_path):
        with open(log_path, "r", encoding="utf-8") as f:
            for l_idx, line in enumerate(f, 1):
                ls = line.strip()
                if ls:
                    try:
                        rec = json.loads(ls)
                        line_count += 1
                        cfg = rec.get("config", "UNKNOWN")
                        config_counts[cfg] = config_counts.get(cfg, 0) + 1
                        uids.append(rec.get("uid"))
                    except Exception as e:
                        print(f"  CẢNH BÁO: Dòng {l_idx} không hợp lệ JSON: {e}")
    print(f"  3.1. File log: {log_path}")
    print(f"       - Tổng số dòng bản ghi hợp lệ: {line_count}")
    print(f"       - Phân bố theo cấu hình: {config_counts}")
    print(f"       - Đối chiếu với mốc dừng: {'ĐÚNG CHÍNH XÁC 105 CÂU (PASS)' if line_count == 105 else f'SAI LỆCH: {line_count} != 105 (FAIL)'}")

    # 3.2. Đếm traces trong Chroma benchmark_test_store
    store_path = r"c:\ncTLCN\data\benchmark_test_store"
    from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager
    embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
    episodic_store = EpisodicStoreManager(
        persist_directory=store_path,
        collection_name="locomo_test_traces",
        backend="chroma",
        embedding_provider=embedder,
    )
    trace_count = episodic_store.count()
    print(f"  3.2. Chroma Store: {store_path}")
    print(f"       - Tổng số traces hiện tại: {trace_count}")
    print(f"       - Đối chiếu với mốc chuẩn: {'ĐÚNG CHÍNH XÁC 2,447 TRACES (PASS)' if trace_count == 2447 else f'SAI LỆCH: {trace_count} != 2447 (FAIL)'}")

    # Kiểm tra sqlite trực tiếp
    import sqlite3
    sqlite_path = os.path.join(store_path, "chroma.sqlite3")
    if os.path.exists(sqlite_path):
        conn = sqlite3.connect(sqlite_path)
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM embeddings")
        emb_cnt = cur.fetchone()[0]
        conn.close()
        print(f"       - Bảng embeddings (SQLite trực tiếp): {emb_cnt} bản ghi (khớp = {emb_cnt == 2447})")

    # Tổng kết
    all_ok = (
        working_key is not None and
        model_found and
        line_count == 105 and
        trace_count == 2447
    )
    print("\n" + "=" * 80)
    print(f"TỔNG KẾT BƯỚC 1-3: {'TẤT CẢ ĐIỀU KIỆN ĐỀU ĐẠT CHUẨN (PASS)' if all_ok else 'CÓ ĐIỀU KIỆN CHƯA ĐẠT (STOP & REPORT)'}")
    print("=" * 80)

if __name__ == "__main__":
    main()
