import requests

TARGET_MODEL = 'gemini-3.5-flash-lite'
with open('.env', 'r', encoding='utf-8') as f:
    for line in f:
        if line.startswith('GEMINI_API_KEY'):
            name, key = line.strip().split('=', 1)
            key = key.strip().strip('"').strip("'")
            url = f'https://generativelanguage.googleapis.com/v1beta/models/{TARGET_MODEL}:generateContent?key={key}'
            try:
                r = requests.post(url, json={'contents': [{'parts': [{'text': 'OK'}]}]}, timeout=10)
                err_snippet = "" if r.status_code == 200 else r.text[:120].replace('\n', ' ')
                print(f"{name} (...{key[-6:]}): HTTP {r.status_code} {err_snippet}")
            except Exception as e:
                print(f"{name} (...{key[-6:]}): Exception {e}")
