import json
import random

random.seed(42)

c1_records = []
with open("data/stage_c_cut2_results.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        if not line.strip():
            continue
        item = json.loads(line)
        if item.get("config") == "C1_FULL_CONTEXT" or item.get("config") == "C1":
            c1_records.append(item)

print(f"Total C1 records found: {len(c1_records)}")

# Pick 15 random samples
samples = random.sample(c1_records, 15)

for idx, s in enumerate(samples, 1):
    q_id = s.get("uid") or s.get("sample_id")
    category = s.get("category")
    gen_text = s.get("prediction", "").strip()
    gold_answer = s.get("ground_truth", "")
    is_correct = s.get("is_correct")
    prompt_tokens = s.get("prompt_tokens")
    num_ctx = s.get("num_ctx")
    query = s.get("query", "")
    
    # Check if ends with punctuation or complete sentence
    ends_punct = len(gen_text) > 0 and gen_text[-1] in ".!?:)\"'\u201d"
    
    print(f"=== SAMPLE {idx:02d} | ID: {q_id} | Cat: {category} ===")
    print(f"Prompt Tokens: {prompt_tokens} | num_ctx: {num_ctx} | is_correct: {is_correct}")
    print(f"Query: {query}")
    print(f"Gold: {gold_answer}")
    print(f"Prediction (length: {len(gen_text)} chars, ends_punct={ends_punct}):")
    print(f"\"{gen_text}\"")
    print()

