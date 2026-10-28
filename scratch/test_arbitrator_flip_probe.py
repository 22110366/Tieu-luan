import os
import sys
import time
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"c:\ncTLCN")

from retrieval_gating import GeminiArbitratorClient, build_ta_are_prompt

client = GeminiArbitratorClient()
print("Arbitrator URL:", client.base_url)
print("Key ending:", client.api_key[-8:] if client.api_key else "None")

q1 = "Would John be considered a patriotic person?"
q2 = "Why did James embody the appearance of the game character from the woman he saw during a walk?"

p1 = build_ta_are_prompt(query=q1)
p2 = build_ta_are_prompt(query=q2)

print("\n--- THỬ NGHIỆM ĐỘ NHẤT QUÁN CÂU 1 (q1: conv-41_qa_0014_cat3) ---")
for i in range(5):
    text, t_in, t_out, lat = client.evaluate(p1)
    print(f"Lần {i+1}: Output='{text}' | in={t_in}, out={t_out}, lat={lat:.1f}ms")
    time.sleep(1.0)

print("\n--- THỬ NGHIỆM ĐỘ NHẤT QUÁN CÂU 2 (q2: conv-47_qa_0080_cat4) ---")
for i in range(5):
    text, t_in, t_out, lat = client.evaluate(p2)
    print(f"Lần {i+1}: Output='{text}' | in={t_in}, out={t_out}, lat={lat:.1f}ms")
    time.sleep(1.0)
