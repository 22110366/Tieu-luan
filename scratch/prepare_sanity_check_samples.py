import json
import random
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import SentenceTransformerEmbeddingProvider, EpisodicStoreManager

# 1. Rút 10 câu mẫu phân tầng (stratified) từ Draw 42 đã dùng ở Giai đoạn B
# Cố định random seed = 42 theo Mục 6 QUY_TAC_NGHIEN_CUU_AGENT.md
random.seed(42)

b_runs_path = r"c:\ncTLCN\data\benchmark_stage_b_runs.jsonl"
c1_items = []
with open(b_runs_path, "r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            obj = json.loads(line)
            if obj.get("config") == "C1_FULL_CONTEXT":
                c1_items.append(obj)

by_cat = {}
for item in c1_items:
    by_cat.setdefault(item["cat_num"], []).append(item)

sampled_items = []
for cat in sorted(by_cat.keys()):
    sampled_items.extend(random.sample(by_cat[cat], 2))

# 2. Lấy dữ liệu hội thoại từ benchmark_test_store để tạo C1 Full-Context prompt
store_path = r"c:\ncTLCN\data\benchmark_test_store"
embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
episodic_store = EpisodicStoreManager(
    persist_directory=store_path,
    collection_name="locomo_test_traces",
    backend="chroma",
    embedding_provider=embedder,
)

prepared_samples = []
for idx, s in enumerate(sampled_items, 1):
    sid = s["sample_id"]
    traces = episodic_store.get_conversation_traces(sid)
    ep_texts = [f"- [Memory Date: {t.get('timestamp', '')}] {t.get('role', 'user').upper()}: {t.get('content', '')}" for t in traces]
    joined = "\n\n".join(ep_texts)
    bounded = joined[-14000:] # Cắt gọt ngân sách chuẩn C1 của đề tài

    system_prompt = (
        "You are an AI assistant with access to conversational long-term memory. "
        "Answer the user's question accurately and concisely based on the provided context. "
        "Always respond strictly in English. "
        "If the context does not contain the answer, or if the question has a false premise, state clearly that it is not mentioned."
    )
    user_prompt = f"Reference Context:\n### RETRIEVED MEMORY SEGMENTS:\n{bounded}\n\nQuestion: {s['question']}\nAnswer:"
    full_prompt = f"{system_prompt}\n\n{user_prompt}"

    prepared_samples.append({
        "sample_index": idx,
        "uid": s["uid"],
        "cat_num": s["cat_num"],
        "sample_id": sid,
        "question": s["question"],
        "ground_truth_answer": s["ground_truth_answer"],
        "gemini_prediction": s["prediction_text"],
        "gemini_is_correct": s["is_correct"],
        "prompt_char_len": len(full_prompt),
        "prompt": full_prompt,
    })

out_path = r"c:\ncTLCN\data\sanity_check_10_samples.json"
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(prepared_samples, f, indent=2, ensure_ascii=False)

print(f"Đã chuẩn bị thành công 10 câu mẫu phân tầng C1 và lưu tại {out_path}:")
for p in prepared_samples:
    print(f"[{p['sample_index']:02d}] Cat {p['cat_num']} | {p['uid']} | {p['question'][:65]}... | GT: {p['ground_truth_answer'][:40]}")
