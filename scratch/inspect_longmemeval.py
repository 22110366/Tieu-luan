import json
import re
from collections import Counter

types = Counter()
count = 0

with open("data/longmemeval_s_raw.json", "r", encoding="utf-8") as f:
    for line in f:
        m = re.search(r'"question_type":\s*"([^"]+)"', line)
        if m:
            types[m.group(1)] += 1
            count += 1

print(f"Total questions found in LongMemEval: {count}")
print("Question types distribution:")
for k, v in types.items():
    print(f"  {k}: {v}")
