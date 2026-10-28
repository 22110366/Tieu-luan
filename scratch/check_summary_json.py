import json

with open('data/benchmark_stage_b_summary.json', 'r', encoding='utf-8') as f:
    summary = json.load(f)

cfgs = summary['configurations']
print("Configurations in summary:")
for k, v in cfgs.items():
    print(k, v['overall_qa_accuracy'], v['overall_token_f1'], v['mean_prompt_tokens'])
