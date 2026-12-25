import argparse, base64, json, os, subprocess, sys, time, pathlib, requests

def get_key(integration="deepseek"):
    env_key = os.environ.get("DEEPSEEK_API_KEY")
    if env_key:
        return env_key
    raw = subprocess.check_output(["opencode", "auth", "export"], text=True, encoding="utf-8")
    data = json.loads(raw)
    for item in data:
        if item.get("integrationID") == integration and item.get("active", True):
            return item["value"]["key"]
    raise SystemExit(f"No key for {integration}")

def ocr(image_path, prompt, key, model="deepseek-flash"):
    b64 = base64.b64encode(pathlib.Path(image_path).read_bytes()).decode()
    payload = {
        "model": model,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}", "detail": "original"}},
            ],
        }],
        "temperature": 0,
    }
    r = requests.post("https://api.deepseek.com/chat/completions",
                      headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                      json=payload, timeout=180)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--prompt", default="请逐字识别并转写这一页的全部中文文字，保留原有段落、标点与版面顺序。只输出识别出的文字，不要解释或总结。")
    ap.add_argument("--out")
    ap.add_argument("--model", default="deepseek-flash")
    a = ap.parse_args()
    text = ocr(a.image, a.prompt, get_key(), a.model)
    if a.out:
        pathlib.Path(a.out).write_text(text, encoding="utf-8")
    else:
        print(text)
