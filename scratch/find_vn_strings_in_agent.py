import ast
import re

vn_pattern = re.compile(r'[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđĐ]')

with open('dual_memory_agent.py', 'r', encoding='utf-8') as f:
    code = f.read()

tree = ast.parse(code)

found = []
for node in ast.walk(tree):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        val = node.value
        if vn_pattern.search(val):
            found.append((node.lineno, val[:100].replace('\n', ' ')))

with open('scratch/vn_strings_in_agent.txt', 'w', encoding='utf-8') as f_out:
    f_out.write(f"Tong so chuoi tieng Viet: {len(found)}\n")
    for lineno, snippet in found:
        f_out.write(f"L{lineno}: {snippet}\n")

print("Done scanning.")
