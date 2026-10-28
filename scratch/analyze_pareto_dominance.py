# -*- coding: utf-8 -*-
"""
Phan tich toan hoc chinh xac ve Pareto Dominance giua 6 cau hinh.
"""

configs = [
    {"id": "C1", "name": "C1 (Full-Context)", "acc_direct": 30.53, "acc_boot": 30.51, "prompt_tok": 3836.2, "total_tok": 3836.2, "chunks": 0.0},
    {"id": "C2", "name": "C2 (Always Top-5)", "acc_direct": 40.35, "acc_boot": 40.43, "prompt_tok": 476.4, "total_tok": 476.4, "chunks": 5.0},
    {"id": "C3", "name": "C3 (Score Cutoff 0.45)", "acc_direct": 38.78, "acc_boot": 38.79, "prompt_tok": 378.2, "total_tok": 378.2, "chunks": 3.89},
    {"id": "C4", "name": "C4 (Single Threshold 0.48)", "acc_direct": 38.33, "acc_boot": 38.36, "prompt_tok": 383.8, "total_tok": 383.8, "chunks": 3.89},
    {"id": "C5", "name": "C5 (Proposed V1 Strict)", "acc_direct": 36.59, "acc_boot": 36.64, "prompt_tok": 295.5, "total_tok": 336.2, "chunks": 2.63},
    {"id": "C6", "name": "C6 (Proposed V2 Macro)", "acc_direct": 36.70, "acc_boot": 36.71, "prompt_tok": 295.5, "total_tok": 336.2, "chunks": 2.63},
]

def check_dominance(acc_key, tok_key):
    print(f"\n=======================================================")
    print(f"XET VOI TRUC ACCURACY = '{acc_key}' VA TRUC TOKEN = '{tok_key}'")
    print(f"=======================================================")
    
    # 1. Pairwise dominance matrix
    n = len(configs)
    dom_matrix = {}
    for i, c1 in enumerate(configs):
        dom_matrix[c1["id"]] = {}
        for j, c2 in enumerate(configs):
            if i == j:
                dom_matrix[c1["id"]][c2["id"]] = "-"
                continue
            # c1 dominates c2 if c1.acc >= c2.acc and c1.tok <= c2.tok and (c1.acc > c2.acc or c1.tok < c2.tok)
            c1_dom_c2 = (c1[acc_key] >= c2[acc_key] and c1[tok_key] <= c2[tok_key]) and (c1[acc_key] > c2[acc_key] or c1[tok_key] < c2[tok_key])
            dom_matrix[c1["id"]][c2["id"]] = "DOMINATES" if c1_dom_c2 else "no"
            
    # Print Table
    header = f"{'From \\ To':<12}" + "".join([f"{c['id']:<8}" for c in configs])
    print(header)
    print("-" * len(header))
    for c1 in configs:
        row = f"{c1['id']:<12}" + "".join([f"{dom_matrix[c1['id']][c2['id']]:<8}" for c2 in configs])
        print(row)
        
    print("\n--- KET LUAN PARETO FRONTIER ---")
    frontier = []
    for c in configs:
        dominated_by = []
        for other in configs:
            if dom_matrix[other["id"]][c["id"]] == "DOMINATES":
                dominated_by.append(other["id"])
        if dominated_by:
            print(f"[*] {c['name']} (Acc: {c[acc_key]}%, Tok: {c[tok_key]}): BI DOMINATE boi {dominated_by}")
        else:
            print(f"[V] {c['name']} (Acc: {c[acc_key]}%, Tok: {c[tok_key]}): KHONG BI AI DOMINATE -> NAM TREN DUONG BIEN PARETO")
            frontier.append(c["id"])
            
    print(f"\n=> TAP HOP DUONG BIEN PARETO (PARETO FRONTIER): {frontier}")
    return frontier

if __name__ == "__main__":
    print("PHAN TICH PARETO DOMINANCE THEO LY THUYET TOI UU HOA DA MUC TIEU")
    check_dominance("acc_direct", "prompt_tok")
    check_dominance("acc_direct", "total_tok")
    check_dominance("acc_boot", "prompt_tok")
    check_dominance("acc_boot", "total_tok")
