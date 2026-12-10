#!/usr/bin/env python3
# CHPC 2026 AI task - Test 3: serving a vision model
# Usage: python3 serve_bench.py <data.jsonl> <server url> [parallel requests, default 32]
import base64, json, os, sys, time, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor

data, url = sys.argv[1], sys.argv[2]
parallel = int(sys.argv[3]) if len(sys.argv) > 3 else 32
items = [json.loads(line) for line in open(data)]
run_id = uuid.uuid4().hex[:8]  # starts every prompt, so nothing can be cached


def ask(item):
    # images live in an images/ folder next to the .jsonl, wherever the dataset is copied
    path = os.path.join(os.path.dirname(os.path.abspath(data)), "images", os.path.basename(item["image"]))
    image = base64.b64encode(open(path, "rb").read()).decode()
    content = [
        {"type": "text", "text": f"[run {run_id} item {item['id']}]\n"
                                 "Answer the question according to the image using a single word or phrase.\n" + item["question"]},
        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + image}},
    ]
    body = {"messages": [{"role": "user", "content": content}], "max_tokens": 32, "temperature": 0}
    req = urllib.request.Request(url + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    reply = json.load(urllib.request.urlopen(req, timeout=900))
    print("done", item["id"], flush=True)
    return reply["choices"][0]["message"]["content"]


def anls(answer, correct_answers):
    # DocVQA score: 1 - (edit distance / length), counted as 0 if below 0.5
    def edit_distance(a, b):
        row = list(range(len(b) + 1))
        for i, ca in enumerate(a, 1):
            prev, row[0] = row[0], i
            for j, cb in enumerate(b, 1):
                prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (ca != cb))
        return row[-1]
    a = answer.strip().lower()
    scores = [1 - edit_distance(a, c.lower()) / max(len(a), len(c), 1) for c in correct_answers]
    return max([s for s in scores if s > 0.5], default=0.0)


start = time.time()
with ThreadPoolExecutor(parallel) as pool:
    answers = list(pool.map(ask, items))  # any failed request stops the run
seconds = time.time() - start

accuracy = sum(anls(a, it["answers"]) for a, it in zip(answers, items)) / len(items)
print(f"\n{len(items)} items in {seconds:.1f} s | {len(items) / seconds * 60:.2f} items/min | ANLS {accuracy:.4f}")
