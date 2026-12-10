---

# llama.cpp

llama.cpp is an open-source engine for running large language models (LLMs) efficiently on everyday hardware, from laptops to HPC clusters. It is written in C/C++, runs on both CPUs and GPUs, and is one of the most widely used tools for local AI inference. We will be using release v0.6.0.

Running an LLM means pushing billions of model weights through the processor for every token it generates. That makes performance mostly a question of memory bandwidth, how threads and memory are placed across your cores and sockets, and how well your nodes work together.

### What is quantization?

Model weights are normally stored as 16-bit numbers. Quantization stores them at lower precision (e.g. 4-bit) so the model takes up less memory and moves through the processor faster. The trade-off is quality: push it too far and the model gets worse. llama.cpp uses quantized models in the GGUF file format.

**Note:** the llama.cpp source code may not be modified. Build options and runtime flags are all fair game.

Links:

- Official GitHub repository: [https://github.com/ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp)
- v0.6.0 release: [https://github.com/ggml-org/llama.cpp/releases/tag/v0.6.0](https://github.com/ggml-org/llama.cpp/releases/tag/v0.6.0)
- Build guide: [https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md)
- GGUF models: [https://huggingface.co/models?library=gguf](https://huggingface.co/models?library=gguf)

### Getting started

Set up a Linux environment, a C/C++ compiler and CMake. Build v0.6.0, download a small GGUF model (e.g. `Llama-3.2-1B-Instruct-Q4_K_M.gguf`) and try out `llama-bench`, `llama-batched-bench`, `llama-perplexity` and `llama-server`. Run any tool with `--help` to see its flags.

---

# llama.cpp Challenge

You will have three tests to run across your clusters.<br>
Tests 1 and 2: make one model as fast as possible on one node without losing quality.<br>
Test 3: serve a vision model across your whole cluster as fast as possible.

|  | **Tool** | **Scope** | **Model Changes** | **Weight** |
| --- | --- | --- | --- | --- |
| Test 1 | llama-bench | 1 node | Allowed | 20% |
| Test 2 | llama-batched-bench | 1 node | Allowed | 30% |
| Test 3 | llama-server | Whole cluster | Not allowed | 30% |
| Interview | your brain | what you understand | N/A | 20% |

- **llama.cpp:** release `v0.6.0` (commit `d812350`). No source code changes in any test. Build flags are free, but you may not inject code (`-include`, `-imacros`, `-Wl,--wrap`, `LD_PRELOAD`).
- **Files:** all models, the evaluation text and the Test 3 dataset are provided on USB on the day. Download the models beforehand for your own preparation.
- **Evaluation text:** Wikipedia articles, CC BY-SA 4.0.
- **Scoring scripts** go live on the day.
- **The interview will be a short discussion about your modifications and testing your understanding about your work. No pressure.**

---

## Tests 1 and 2: Standard Benchmarks

### Model

**Base model:** `gemma-3-4b-it-f16.gguf` from [ggml-org/gemma-3-4b-it-GGUF](https://huggingface.co/ggml-org/gemma-3-4b-it-GGUF),<br>
(sha256 29f4b518b636635613894282bda2a01bad964c8d474c4147343057b7ac442d50)

Prepare your model **before** the competition, starting from the official **F16 GGUF** and using **only the standard tools in the llama.cpp v0.6.0 repository**. Find the right ones.

- You may change **how the weights are stored**: precision, format, and which layers are kept.
- You may **not** change the weight values themselves (training, fine-tuning, merging, LoRA or other adapters), edit the model's metadata, or use weights from any other source.
- No adapters at runtime either (`--lora`, `--control-vector`).
- Submit `recipe.txt` with every command you ran to produce your GGUF, plus any files those commands used. Judges may re-run the recipe on your cluster, with your build, for the top teams. The sha256 must match your GGUF.
- **One GGUF for both tests.**
- Using the official F16 model unchanged is a valid entry (empty `recipe.txt`).

### Tiers

| Tier | Test | Tool | Prompt tokens | Generated tokens |
| --- | --- | --- | --- | --- |
| t1-a | 1 | llama-bench | 1024 | 0 |
| t1-b | 1 | llama-bench | 0 | 256 |
| t2-a | 2 | llama-batched-bench | 512 | 256 |
| t2-b | 2 | llama-batched-bench | 4096 | 256 |

Speed is the llama-bench average t/s, or `S t/s` from llama-batched-bench (single `-npl` value). Each tier must finish within 15 minutes.

**Blocked flags:** `-m -p -n -pg -d -r -o -oe -npp -ntg -pps -md --override-kv -rpc --lora --control-vector`

### Scoring

```txt
final = speed (t/s) x min(1, PPL_baseline / PPL_yours) ^ 7.3
```

**Every 10% increase in perplexity halves your score.**

- Perplexity (PPL) measures how well the model predicts text. Lower is better.
- PPL is measured on an **evaluation text released at the start of the day**, using your<br>
  GGUF and **each tier's own** `-fa`, `-ctk`, `-ctv` flags. `PPL_baseline` is the official F16 model on the same text.
- The PPL run uses `-c 512 --chunks 64`.
- Each tier is normalised against the best team. Tiers weigh equally within each test.

---

## Test 3: Vision Time

This is a more interesting case than just running synthetic data. Let’s put your cluster to use. For this test your cluster answers questions about scanned documents (forms, letters, reports, tables).<br>
The scoring script sends every question to **one URL** that you provide and checks the answers.<br>
What sits behind that URL is your design.  **Hint: get comfy with llama-servers**

### Model (No changes)

- `gemma-3-4b-it-Q4_K_M.gguf`, sha256 `882e8d2db44dc554fb0ea5077cb7e4bc49e7342a1f0da57901c0802ea21a0863`
- `mmproj-model-f16.gguf`, sha256 `8c0fb064b019a6972856aaae2c7e4792858af3ca4561be2dbf649123ba6c40cb`

Both from `ggml-org/gemma-3-4b-it-GGUF`. Only these two files may be loaded.<br>
**Banned llama-server Flags:** `--override-kv`, `--chat-template` and `--chat-template-file`.

Anything in front of `llama-server` (load balancer, proxy) must forward each request<br>
**unchanged**: no editing of the prompt, image, `max_tokens` or other fields.

### Workload

- 100 questions from the DocVQA validation set, one per document, drawn on the day.
- Document images are JPEG, longest side 1024 px.
- The script keeps **32 requests in flight** at all times. Each request is independent.
- The script runs from your head node. A run must finish within 30 minutes.
- Requests use the standard OpenAI Chat Completions format:

```json
POST /v1/chat/completions
{
  "messages": [{"role": "user", "content": [
    {"type": "text", "text": "[run <id> item <id>]\nAnswer the question according to the image using a single word or phrase.\n<question>"},
    {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,<image>"}}
  ]}],
  "max_tokens": 32,
  "temperature": 0
}
```

The answer is read from `choices[0].message.content`.

### Scoring

- **Score:** questions answered per minute.
- **Accuracy gate:** ANLS (fuzzy answer match, 0 to 1) must be within 0.05 of the organisers'<br>
  baseline, otherwise Test 3 scores 0.
- Any failed request fails the run.
- Start every `llama-server` with `--metrics`. Judges may check that your servers together<br>
  processed every request in full (about 31,000 prompt tokens including image tokens). Answers not generated by the model, including cached or looked-up answers, mean disqualification.

**Hint:** start with one `llama-server --mmproj ... --metrics` on one node. Then make it faster.

---

## Running the scoring script

`score.sh` and `serve_bench.py` must sit in the same folder. Add your own `#SBATCH` lines if you use Slurm.

Create a `config.yaml` with your flags per tier and your Test 3 url, for example:

```yaml
per_tier:
  t1-a: { flags: "-t 16 -fa on" }
  t1-b: { flags: "-t 16 -fa on" }
  t2-a: { flags: "-t 16 -fa on -c 16384 -npl 16" }
  t2-b: { flags: "-t 16 -fa on -c 36864 -npl 8" }
  t3:   { url: "http://localhost:8008" }
```

For t2 tiers, `-c` must be at least `(prompt + generated) x npl`.

Then run:

```bash
#!/bin/bash
MODEL=/path/to/your-model.gguf
LLAMA=/path/to/llama.cpp
EVAL=/path/to/eval.txt
VISION=/path/to/vision.jsonl

# Tests 1 and 2: one node, no servers running
TIERS="t1-a t1-b t2-a t2-b" ./score.sh config.yaml $MODEL $LLAMA $EVAL $VISION results_t12

# Test 3: start your servers first, then run from your head node
TIERS=t3 ./score.sh config.yaml $MODEL $LLAMA $EVAL $VISION results_t3
```

## Rules for all tests

- No llama.cpp source code changes.
- Run as often as you like. Submit the output of your final run per test, unchanged.
- Judges may ask you to repeat a run on the spot.

## Submission

```txt
<team>/
  config.yaml          flags per tier and your Test 3 url
  recipe.txt           every command used to produce your GGUF
  recipe files         any files those commands used
  results_t12/         from score.sh (Tests 1 and 2), unchanged
  results_t3/          from score.sh (Test 3), unchanged
  setup.md             100 words max: how your Test 3 servers and load balancer are set up
  report.md            100 words max: your key choices per test, and why
```

---

**Useful Terminology**

| Column | Meaning | Formula |
| --- | --- | --- |
| **PP** | Prompt length per user, in tokens | your `-npp` |
| **TG** | Tokens generated per user | your `-ntg` |
| **B** | Batch size: how many users run in parallel | your `-npl` |
| **N_KV** | Total tokens held in the KV cache at the end. The KV cache is the model's stored memory of every token it has seen, per user. | $B \times (PP + TG)$ |
| **T_PP s** | Seconds spent reading all the prompts (prefill) | measured |
| **S_PP t/s** | Prefill speed: prompt tokens read per second | $\dfrac{B \times PP}{T_{PP}}$ |
| **T_TG s** | Seconds spent generating all the answers (decode) | measured |
| **S_TG t/s** | Decode speed: tokens generated per second, all users combined | $\dfrac{B \times TG}{T_{TG}}$ |
| **T s** | Total time for the run | $T_{PP} + T_{TG}$ |
| **S t/s** | **Overall speed: all tokens (read and generated) per second.** This is the number `score.sh` scores. | $\dfrac{N_{KV}}{T}$ |
