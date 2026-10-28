import os
import re

patterns = [r"lát\s*cắt\s*2", r"cut\s*2", r"lát\s*cắt", r"cut\s*1"]

def search_text(filepath):
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
            for p in patterns:
                matches = re.findall(p, content, re.IGNORECASE)
                if matches:
                    print(f"[{p}] in {filepath}: {len(matches)} matches")
    except Exception as e:
        pass

for root, dirs, files in os.walk(r"c:\ncTLCN"):
    if ".git" in root or "__pycache__" in root or "chroma" in root or "benchmark" in root:
        continue
    for f in files:
        if f.endswith((".md", ".py", ".json", ".txt")):
            search_text(os.path.join(root, f))
