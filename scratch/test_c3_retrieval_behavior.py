import json
import sys
import os

sys.path.insert(0, os.path.abspath("."))
sys.stdout.reconfigure(encoding='utf-8')

from episodic_memory import EpisodicStoreManager, SentenceTransformerEmbeddingProvider
from retrieval_gating import RetrievedEpisode

store_path = r"c:\ncTLCN\data\benchmark_test_store"
embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
episodic_store = EpisodicStoreManager(
    persist_directory=store_path,
    collection_name="locomo_test_traces",
    backend="chroma",
    embedding_provider=embedder,
)

test_q = [
    ("conv-49_qa_0008_cat1", "What hobby did Evan start practicing a few years ago that he enjoys?", "Watercolor painting"),
    ("conv-49_qa_0053_cat2", "When did Evan and Sam decide to paint together?", "Saturday after 11 September, 2023."),
    ("conv-47_qa_0011_cat2", "How was John feeling on April 10, 2022?", "seeking solitude"),
]

print("=== KIỂM TRA ĐỘNG TÁC TRUY XUẤT CỦA C3 (Score-Cutoff alpha=0.85) ===")
for uid, q, gt in test_q:
    print(f"\n--- UID: {uid} ---")
    print(f"Câu hỏi: {q}")
    print(f"Ground Truth: {gt}")
    
    # 1. Top-5 gốc
    raw_eps = episodic_store.retrieve_episodic(q, top_k=5)
    print(f"Top-5 thô:")
    for i, ep in enumerate(raw_eps, 1):
        print(f"  [{i}] sim={ep.similarity:.4f} | date={ep.timestamp} | text={ep.content[:100]}...")
        
    if raw_eps:
        s_1 = raw_eps[0].similarity
        cutoff = 0.85 * s_1
        c3_eps = [ep for ep in raw_eps if ep.similarity >= cutoff]
        print(f"C3 cutoff = 0.85 * {s_1:.4f} = {cutoff:.4f}")
        print(f"Số đoạn giữ lại sau cutoff: {len(c3_eps)} / {len(raw_eps)}")
        for i, ep in enumerate(c3_eps, 1):
            print(f"    Giữ đoạn [{i}]: sim={ep.similarity:.4f} | text={ep.content[:100]}...")
