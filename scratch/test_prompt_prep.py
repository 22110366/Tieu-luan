import json
import requests

data = json.load(open('data/locomo10_raw.json', 'r', encoding='utf-8'))
c = data[0]
conv = c['conversation']
# To reach ~4,000 tokens in Gemma 2 tokenizer:
all_turns = []
for c in data:
    conv = c['conversation']
    for k, v in conv.items():
        if k.startswith('session_') and not k.endswith('_date_time') and isinstance(v, list):
            dt = conv.get(k + '_date_time', '2023-01-01')
            for t in v:
                all_turns.append(f"- [Memory Date: {dt}] {t.get('speaker', 'USER').upper()}: {t.get('text', '')}")

# Slice to ~27,000 characters of dialogue
joined = '\n\n'.join(all_turns)
bounded = joined[-27500:]
prompt_a = f"""You are an AI assistant with access to conversational long-term memory. Answer the user's question accurately and concisely based on the provided context. Always respond strictly in English. If the context does not contain the answer, or if the question has a false premise, state clearly that it is not mentioned.

Reference Context:
### RETRIEVED MEMORY SEGMENTS:
{bounded}

Question: What martial arts has John done?
Answer:"""

print("Prompt A character length:", len(prompt_a))

res = requests.post(
    'http://localhost:11434/api/generate',
    json={
        'model': 'gemma2:9b',
        'prompt': prompt_a,
        'stream': False,
        'options': {'num_predict': 1, 'num_gpu': 999, 'temperature': 0.0, 'num_ctx': 8192}
    }
)
d = res.json()
print("Prompt A tokens (prompt_eval_count):", d.get('prompt_eval_count'))
print("Prompt A eval duration (s):", d.get('prompt_eval_duration', 0) / 1e9)
