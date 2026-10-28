import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

transcript_path = r'C:\Users\PC\.gemini\antigravity-ide\brain\49f42177-053a-4a83-8509-4f2cb4291f6b\.system_generated\logs\transcript.jsonl'

with open(transcript_path, 'r', encoding='utf-8') as f:
    for idx, line in enumerate(f):
        if idx in range(1684, 1694):
            r = json.loads(line)
            t = r.get('type')
            cnt = str(r.get('content'))
            print(f"[{idx}] type={t}")
            print("  content:", cnt)
