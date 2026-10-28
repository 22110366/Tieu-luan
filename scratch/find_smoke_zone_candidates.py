import os
import sys
import json

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from episodic_memory import EpisodicStoreManager, SentenceTransformerEmbeddingProvider

questions = json.load(open(r"c:\ncTLCN\data\stage_c_cut1_questions.json", encoding="utf-8"))
embed_provider = SentenceTransformerEmbeddingProvider(model_name="all-MiniLM-L6-v2")
store = EpisodicStoreManager(
    persist_directory=r"c:\ncTLCN\data\benchmark_stage_c_store",
    collection_name="locomo_stage_c_traces",
    backend="chroma",
    embedding_provider=embed_provider
)

print(f"Tổng số câu hỏi: {len(questions)}")

high_sim = []
ambiguous = []
mirage = []
low_sim = []

for q in questions[:300]:
    sid = q["sample_id"]
    query = q["question"]
    scope_filter = {"sample_id": sid} if sid and sid != "default_session" else None
    eps = store.retrieve_episodic(query, top_k=5, filter_dict=scope_filter)
    if not eps:
        continue
    s1 = float(eps[0].similarity)
    sk = float(eps[-1].similarity)
    ds = float(s1 - sk)
    
    item = {"q": q, "s1": s1, "sk": sk, "ds": ds}
    if s1 >= 0.48 and ds >= 0.02:
        high_sim.append(item)
    elif s1 >= 0.48 and ds < 0.02:
        mirage.append(item)
    elif 0.44 < s1 < 0.48:
        ambiguous.append(item)
    elif s1 <= 0.44:
        low_sim.append(item)

print(f"High sim (>=0.48, ds>=0.02): {len(high_sim)}")
print(f"Mirage (>=0.48, ds<0.02):    {len(mirage)}")
print(f"Ambiguous (0.44 < s1 < 0.48): {len(ambiguous)}")
print(f"Low sim (<=0.44):             {len(low_sim)}")

if high_sim:
    print("\nVí dụ High Sim:")
    print(high_sim[0]["q"]["uid"], high_sim[0]["s1"], high_sim[0]["ds"], high_sim[0]["q"]["question"])
if mirage:
    print("\nVí dụ Mirage:")
    print(mirage[0]["q"]["uid"], mirage[0]["s1"], mirage[0]["ds"], mirage[0]["q"]["question"])
if ambiguous:
    print("\nVí dụ Ambiguous:")
    print(ambiguous[0]["q"]["uid"], ambiguous[0]["s1"], ambiguous[0]["ds"], ambiguous[0]["q"]["question"])
if low_sim:
    print("\nVí dụ Low Sim:")
    print(low_sim[0]["q"]["uid"], low_sim[0]["s1"], low_sim[0]["ds"], low_sim[0]["q"]["question"])
