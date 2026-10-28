import json
import re

abstention_items = []
with open("data/longmemeval_s_raw.json", "r", encoding="utf-8") as f:
    for line in f:
        # Check if question_id contains abs or question has abstention signs
        if '"question_id":' in line:
            curr_line = line
        if '"question_type":' in line:
            pass

# Let's read item by item using simple bracket matching or json parser
print("Scanning for question_id or answer with abstain...")
with open("data/longmemeval_s_raw.json", "r", encoding="utf-8") as f:
    content = f.read(5000000) # read first 5MB
    items = json.loads(content[:content.rfind("},") + 1] + "]")
    print(f"Loaded {len(items)} sample items from first 5MB.")
    for it in items[:10]:
        print("ID:", it.get("question_id"), "Type:", it.get("question_type"), "Answer:", it.get("answer"))

