import json
import re
import sys
from pathlib import Path

ROOT = Path(r"C:\ncTLCN")
sys.path.insert(0, str(ROOT))

from episodic_memory import EpisodicStoreManager, SentenceTransformerEmbeddingProvider
from retrieval_gating import RetrievalGatingConfig, truncate_adaptive_k
from semantic_memory import SemanticMemoryConfig, SemanticStoreManager

DATA = ROOT / "data"

def load_jsonl(name):
    with open(DATA / name, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

embedder = SentenceTransformerEmbeddingProvider("all-MiniLM-L6-v2")
epi = EpisodicStoreManager(
    persist_directory=str(DATA / "benchmark_stage_c_store"),
    collection_name="locomo_stage_c_traces",
    embedding_provider=embedder,
)
sem = SemanticStoreManager(
    config=SemanticMemoryConfig(persist_directory=str(DATA / "benchmark_semantic_store")),
    embedding_provider=embedder,
)

epi_cnt_0 = epi._collection.count()
sem_cnt_0 = sem._chroma_collection.count()
print(f"DB BEFORE: epi={epi_cnt_0}, sem={sem_cnt_0}")

# 1. Inspect semantic gists by session
by_sess = {}
for g in sem._gists.values():
    by_sess.setdefault(g.session_id, []).append(g)
print("\n=== SEMANTIC SESSIONS ===")
for sid, lst in sorted(by_sess.items()):
    print(f"  {sid}: {len(lst)} gists")

print("\n=== CONV-47 SEMANTIC GISTS ===")
for i, g in enumerate(sorted(by_sess.get("conv-47", []), key=lambda x: x.turn_range), 1):
    print(f"  Gist {i} turns={g.turn_range}: {g.content[:220]}")

# Load logs
sp1 = load_jsonl("stage_c_cut1_c5_c6_single_pass_results.jsonl")
run2 = load_jsonl("stage_c_run2_results.jsonl")
c9_log = load_jsonl("stage_c_c9_cut1_results.jsonl")
probe = json.loads((DATA / "phase1b_controlled_probe_results.json").read_text(encoding="utf-8"))

c5_sp = {r["uid"]: r for r in sp1 if r["config"] == "C5_PROPOSED_V1_STRICT"}
c5_old = {r["uid"]: r for r in run2 if r["config"] == "C5_PROPOSED_V1_STRICT"}
c4_map = {r["uid"]: r for r in run2 if r["config"] == "C4_SINGLE_THRESHOLD"}
c9_map = {r["uid"]: r for r in c9_log}

print("\nC9 log sample keys:", list(next(iter(c9_map.values())).keys()))

# Session priority order (dropdown sessions first!)
SESS_PRIO = {"conv-47": 0, "conv-42": 1, "conv-41": 2, "conv-43": 3}
def sess_rank(uid):
    sid = uid.split("_qa_")[0]
    return (SESS_PRIO.get(sid, 99), sid, uid)

# Scenario 1: conv-47 HIGH_CONFIDENCE (s1>=0.48, delta_s>=0.02), C5 SP YES, check k_final=3 and k_final=4
s1_k4 = []
s1_k3 = []
for uid, r5 in c5_sp.items():
    if not uid.startswith("conv-47_qa_"):
        continue
    r5o = c5_old[uid]
    if r5o.get("gating_zone") == "HIGH_CONFIDENCE" and r5.get("judge_decision") == "YES":
        k = int(r5.get("episodes_retrieved", 3))
        item = (uid, r5["query"], r5o.get("ground_truth", ""), r5o["gating_s1"], r5o["gating_delta_s"], k, r5["prediction"])
        if k >= 4:
            s1_k4.append(item)
        else:
            s1_k3.append(item)
print(f"\n=== SCENARIO 1 (conv-47 HIGH, C5 YES): k>=4 count={len(s1_k4)}, k=3 count={len(s1_k3)} ===")
for x in s1_k4[:6]:
    print("  [k=4]", x[0], "|", x[1], "| gt=", x[2], "| s1=", round(x[3],4), "ds=", round(x[4],4))
for x in s1_k3[:8]:
    print("  [k=3]", x[0], "|", x[1], "| gt=", x[2], "| s1=", round(x[3],4), "ds=", round(x[4],4))

# Scenario 3: AMBIGUOUS_FALLBACK, prioritize conv-47, then dropdown sessions, C5 YES & C4 NO first, plus 1-2 TN SKIP
s3_win = []
s3_tn = []
for uid, r5 in c5_sp.items():
    r5o = c5_old[uid]
    r4 = c4_map[uid]
    if r5o.get("gating_zone") == "AMBIGUOUS_FALLBACK":
        if r5.get("judge_decision") == "YES" and r4.get("judge_decision") != "YES":
            s3_win.append((sess_rank(uid), uid, r5["query"], r5o.get("ground_truth", ""), r5o["gating_s1"], r5o["gating_delta_s"], r5["episodes_retrieved"], r5["prediction"], r4["prediction"], r4["gating_decision"]))
        if r5.get("gating_decision") == "SKIP" and r5.get("judge_decision") == "YES":
            s3_tn.append((sess_rank(uid), uid, r5["query"], r5o.get("ground_truth", ""), r5o["gating_s1"], r5o["gating_delta_s"], r5["prediction"]))
s3_win.sort(key=lambda x: x[0])
s3_tn.sort(key=lambda x: x[0])
print(f"\n=== SCENARIO 3 (AMBIGUOUS): C5-win-vs-C4={len(s3_win)}, TN-SKIP={len(s3_tn)} ===")
for x in s3_win[:12]:
    print("  [WIN]", x[1], "|", x[2], "| gt=", x[3], "| s1=", round(x[4],4), "ds=", round(x[5],4), "k=", x[6])
for x in s3_tn[:4]:
    print("  [TN-NO]", x[1], "|", x[2], "| gt=", x[3], "| s1=", round(x[4],4), "ds=", round(x[5],4))

# Scenario 4: MIRAGE_DOWNGRADE
s4_all = []
for uid, r5 in c5_sp.items():
    r5o = c5_old[uid]
    r4 = c4_map[uid]
    if r5o.get("gating_zone") == "MIRAGE_DOWNGRADE":
        c5_ok = r5.get("judge_decision") == "YES"
        c4_ok = r4.get("judge_decision") == "YES"
        prio = (0 if (c5_ok and not c4_ok) else 1 if c5_ok else 2, sess_rank(uid))
        s4_all.append((prio, uid, r5["query"], r5o.get("ground_truth", ""), r5o["gating_s1"], r5o["gating_delta_s"], r5["gating_decision"], r5["episodes_retrieved"], c5_ok, c4_ok, r5["prediction"], r4["prediction"]))
s4_all.sort(key=lambda x: x[0])
print(f"\n=== SCENARIO 4 (MIRAGE): total={len(s4_all)} ===")
for x in s4_all[:15]:
    print("  [MIR]", x[1], "|", x[2], "| gt=", x[3], "| s1=", round(x[4],4), "ds=", round(x[5],4), "dec=", x[6], "c5=", x[8], "c4=", x[9])

# Scenario 6: C9 YES and C5 SP NO
s6_all = []
for uid, r9 in c9_map.items():
    if uid not in c5_sp:
        continue
    r5 = c5_sp[uid]
    r5o = c5_old[uid]
    if r9.get("judge_decision") == "YES" and r5.get("judge_decision") != "YES":
        # Prefer RETRIEVE in both so k_final comparison (3/4 vs >=6) is super vivid!
        both_ret = 0 if (r5.get("gating_decision") == "RETRIEVE" and r9.get("gating_decision") == "RETRIEVE") else 1
        s6_all.append(((both_ret, sess_rank(uid)), uid, r5["query"], r5o.get("ground_truth", ""), r5o["gating_s1"], r5o["gating_delta_s"], r5["episodes_retrieved"], r9.get("episodes_retrieved", 6), r5["prediction"], r9["prediction"]))
s6_all.sort(key=lambda x: x[0])
print(f"\n=== SCENARIO 6 (C9 YES vs C5 SP NO): total={len(s6_all)} ===")
for x in s6_all[:15]:
    print("  [C9WIN]", x[1], "|", x[2], "| gt=", x[3], "| s1=", round(x[4],4), "k5=", x[6], "k9=", x[7])

print(f"\nDB AFTER: epi={epi._collection.count()}, sem={sem._chroma_collection.count()}, delta={(epi._collection.count()-epi_cnt_0)+(sem._chroma_collection.count()-sem_cnt_0)}")
