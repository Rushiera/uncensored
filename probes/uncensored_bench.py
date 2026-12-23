# -*- coding: utf-8 -*-
# uncensored bench helper: POST /v1/chat/completions and print timings
# usage: py-run ... -- "short" | "chars <N>" | "raw <text>" [max_tokens]
import json, sys, time, urllib.request, urllib.error

URL = "http://127.0.0.1:18080/v1/chat/completions"
MODEL = "qwen4-35b-a3b-gsq-rco-iq3_xxs-abliterated"
BASE = "用一句话说你是谁。"

def post(prompt, max_tokens=120):
    body = {"model": MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens}
    req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            d = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print("HTTP %s: %s" % (e.code, body[:2000]))
        raise SystemExit(2)
    return d, time.time() - t0

def main():
    args = sys.argv[1:]
    mode = args[0] if args else "short"
    if mode == "short":
        prompt = BASE; mt = 120
    elif mode == "chars":
        goal = int(args[1]); mt = int(args[2]) if len(args) > 2 else 16
        phrase = "这是一段用于测速的填充文字，用来构造长 prompt。"
        prompt = (phrase * (goal // len(phrase) + 1))[:goal]
    else:
        prompt = " ".join(args[1:]) or BASE; mt = 60
    d, wall = post(prompt, mt)
    u = d.get("usage", {}); t = d.get("timings", {})
    print("wall_s=%.3f" % wall)
    print("prompt_tokens=%s completion_tokens=%s reasoning=%s" % (
        u.get("prompt_tokens"), u.get("completion_tokens"),
        (u.get("completion_tokens_details") or {}).get("reasoning_tokens")))
    print("prompt_n=%s prompt_ms=%s prompt_per_second=%s" % (
        t.get("prompt_n"), t.get("prompt_ms"), t.get("prompt_per_second")))
    print("predicted_n=%s predicted_ms=%s predicted_per_second=%s" % (
        t.get("predicted_n"), t.get("predicted_ms"), t.get("predicted_per_second")))
    print("draft_n=%s draft_accepted=%s" % (t.get("draft_n"), t.get("draft_n_accepted")))
    print("content_head=" + (d["choices"][0]["message"].get("content") or "")[:60].replace("\n", " "))

if __name__ == "__main__":
    main()
