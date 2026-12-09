#!/bin/bash
# CHPC 2026 AI task - Tests 1 - 3
# --------------------------------------------------------------------
#!!!!!!!!!!!!!!!!!!!! HOW TO RUN SCORE SCRIPT !!!!!!!!!!!!!!!!!!!!!!!!
# Usage: ./score.sh <config.yaml> <model.gguf> <llama.cpp dir> <eval.txt> <vision.jsonl> [out dir]

# LEAVE THIS
set -uo pipefail

CONFIG=${1:-}
MODEL=${2:-}
LLAMA=${3:-}
WIKI_DATASET=${4:-}     # perplexity text (from the USB)
VISION_DATASET=${5:-}   # Test 3 questions (from the USB, images/ next to it)
EVAL_SHA=1e518af42624560d1e05997bf59df3184ce93b9dde42d8afc58fc7427ebf81c4     # official eval.txt
VISION_SHA=24e4c4db7474ca7b943188fd8c3a165f60b2f303aa4d98ce85f1bd452428f556   # official vision.jsonl
OUT=${6:-results} # Output directory for storing summary
BASELINE_PPL=17.7063     # F16 perplexity on eval.txt
TIMEOUT=900                         # timeout for each tier (seconds)
# Judges Baseline for Test 3
ANLS_BASELINE=0.556                     # organisers' Test 3 accuracy
ANLS_MARGIN=0.05                        # t3 passes if ANLS >= baseline - margin
# Make sure that serve_bench.py sits in the same directory as the score.sh
BENCH=$(dirname "$0")/serve_bench.py    # must sit next to score.sh

# ---- Tiers: name -> "tool npp ntg" ----
declare -A TIER=(
  [t1-a]="bench 1024 0"
  [t1-b]="bench 0 256"
  [t2-a]="batched 512 256"
  [t2-b]="batched 4096 256"
)
ORDER="t1-a t1-b t2-a t2-b t3"

# Flags teams may not use (fixed sizes, model swaps, model overrides, shared prompt)
DENY="-m --model -p --n-prompt -n --n-gen -pg -d --n-depth -r --repetitions -o --output -oe --output-err
      -npp -ntg -pps -md --model-draft --override-kv -rpc --rpc
      --lora --lora-scaled --control-vector --control-vector-scaled"

# Ignore llama.cpp settings passed through environment variables
for v in $(env | grep -o '^LLAMA_ARG_[A-Z_]*'); do unset "$v"; done
unset LD_PRELOAD

die() { echo "ERROR: $*" >&2; exit 1; }

# ---- Checks ----
[ $# -ge 5 ]       || die "usage: $0 <config.yaml> <model.gguf> <llama.cpp dir> <eval.txt> <vision.jsonl> [out dir]"
[ -r "$CONFIG" ]   || die "config not found: $CONFIG"
[ -r "$MODEL" ]    || die "model not found: $MODEL"
[ -r "$WIKI_DATASET" ]   || die "perplexity dataset not found: $WIKI_DATASET"
[ -r "$VISION_DATASET" ] || die "Test 3 dataset not found: $VISION_DATASET"
[ "$(sha256sum < "$WIKI_DATASET" | cut -d' ' -f1)" = "$EVAL_SHA" ]     || die "$WIKI_DATASET is not the official evaluation text"
[ "$(sha256sum < "$VISION_DATASET" | cut -d' ' -f1)" = "$VISION_SHA" ] || die "$VISION_DATASET is not the official Test 3 dataset"
python3 -c "import yaml" 2>/dev/null || die "PyYAML missing: dnf install python3-pyyaml (or pip install pyyaml)"

if [ -n "$(git -C "$LLAMA" status --porcelain --untracked-files=no 2>/dev/null)" ]; then
  die "llama.cpp source has been modified. Code changes are not allowed."
fi
COMMIT=$(git -C "$LLAMA" rev-parse --short HEAD 2>/dev/null || echo unknown)
SHA=$(sha256sum "$MODEL" | cut -c1-16)
mkdir -p "$OUT"

# Read "<tier>.<key>" from the YAML config
cfg() { python3 -c "import yaml,sys; t=yaml.safe_load(open('$CONFIG'))['per_tier'].get('$1',{}); print(t.get('$2',''))"; }

# Keep only flags that affect quality (plus threads, which only affect speed)
ppl_flags() {
  local out=""
  while [ $# -gt 0 ]; do
    case $1 in
      -fa|--flash-attn|-ctk|--cache-type-k|-ctv|--cache-type-v|-t|--threads) out="$out $1 ${2:-}"; shift 2 ;;
      *) shift ;;
    esac
  done
  echo "$out"
}

echo "CHPC AI task | model $(basename "$MODEL") ($SHA) | llama.cpp $COMMIT | $(hostname -s)"
declare -A PPL_DONE
RESULTS=""

for t in ${TIERS:-$ORDER}; do

  # ---- Test 3: send the vision questions to the team's own servers ----
  if [ "$t" = t3 ]; then
    URL=$(cfg t3 url)
    [ -n "$URL" ] || die "t3: url missing in config"
    curl -sf "$URL/health" > /dev/null || die "t3: nothing answering at $URL (start your servers first)"
    echo ""
    echo "== t3  vision serving  url=$URL"
    timeout 1800 python3 "$BENCH" "$VISION_DATASET" "$URL" > "$OUT/t3.log" 2>&1
    LAST=$(tail -1 "$OUT/t3.log")
    RATE=$(echo "$LAST" | grep -o '[0-9.]* items/min' | cut -d' ' -f1)
    ANLS=$(echo "$LAST" | grep -o 'ANLS [0-9.]*' | cut -d' ' -f2)
    [ -n "$RATE" ] && [ -n "$ANLS" ] || { echo "   run failed (see $OUT/t3.log)"; RATE=0; ANLS=0; }
    GATE=$(python3 -c "print('PASS' if $ANLS >= $ANLS_BASELINE - $ANLS_MARGIN else 'FAIL')")
    FINAL=$RATE; [ "$GATE" = PASS ] || FINAL=0
    echo "   $RATE items/min   ANLS $ANLS ($GATE)   final: $FINAL"
    RESULTS+=$(printf "%-5s %10s items/min   ANLS %-6s %s   final %10s" "t3" "$RATE" "$ANLS" "$GATE" "$FINAL")$'\n'
    continue
  fi

  # ---- Tests 1 and 2 ----
  [ -n "${TIER[$t]:-}" ] || die "unknown tier $t"
  read -r TOOL NPP NTG <<< "${TIER[$t]}"
  FLAGS=$(cfg "$t" flags)
  LOG="$OUT/$t.log"

  for f in $FLAGS; do
    for d in $DENY; do [ "$f" = "$d" ] && die "$t: flag $f is not allowed"; done
  done
  [ "$TOOL" = bench ] && [[ "$FLAGS" == *,* ]] && die "$t: one config per llama-bench run (no comma lists)"

  echo ""
  echo "== $t  npp=$NPP ntg=$NTG  flags: $FLAGS"

  # Throughput run
  # First Run llama-bench
  if [ "$TOOL" = bench ]; then
    timeout "$TIMEOUT" "$LLAMA/build/bin/llama-bench" \
      -m "$MODEL" -p "$NPP" -n "$NTG" -r 3 -o jsonl $FLAGS > "$LOG" 2>&1
    SCORE=$(grep -o '"avg_ts": *[0-9.]*' "$LOG" | tail -1 | grep -o '[0-9.]*$')
  else
  # Then run llama-batch-bench
    timeout "$TIMEOUT" "$LLAMA/build/bin/llama-batched-bench" \
      -m "$MODEL" -npp "$NPP" -ntg "$NTG" $FLAGS > "$LOG" 2>&1
    grep '^|' "$LOG"
    SCORE=$(grep '^| *[0-9]' "$LOG" | tail -1 | tr -d ' ' | cut -d'|' -f11)   # last row, S t/s column
  fi
  [ -n "$SCORE" ] || { echo "   no result (see $LOG)"; SCORE=0; }
  echo "   score: $SCORE t/s"

  # Perplexity gate (run once per distinct set of quality flags)
  PF=$(ppl_flags $FLAGS)
  if [ -z "${PPL_DONE[k$PF]:-}" ]; then
    "$LLAMA/build/bin/llama-perplexity" \
      -m "$MODEL" -f "$WIKI_DATASET" -c 512 --chunks 64 $PF >> "$LOG" 2>&1
    PPL_DONE[k$PF]=$(grep -o 'Final estimate: PPL = [0-9.]*' "$LOG" | grep -o '[0-9.]*$')
  fi
  PPL=${PPL_DONE[k$PF]:-999}

  # Quality factor: every 10% extra perplexity halves the score
  FINAL=$(python3 -c "print(f'{$SCORE * min(1, $BASELINE_PPL / $PPL) ** 7.3:.2f}')")
  echo "   ppl: $PPL   final: $FINAL"
  RESULTS+=$(printf "%-5s %10s t/s   ppl %-8s final %10s" "$t" "$SCORE" "$PPL" "$FINAL")$'\n'
done

{
  echo ""
  echo "RESULTS | $(basename "$MODEL") ($SHA) | llama.cpp $COMMIT | $(hostname -s) | $(date '+%F %T')"
  printf "%s" "$RESULTS"
} | tee "$OUT/summary.txt"
