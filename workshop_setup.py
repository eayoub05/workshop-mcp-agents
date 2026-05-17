#!/usr/bin/env python3
"""
workshop_setup.py — Run this BEFORE the workshop to verify your environment.

Usage:
    python workshop_setup.py

It will:
  1. Check Python version
  2. Install all dependencies
  3. Download TextBlob corpora
  4. Verify HF CLI login status
  5. Test that mcp and tiny-agents CLIs are available
  6. Run a quick smoke test of the sentiment server
"""

import sys
import subprocess
import importlib

REQUIRED_PYTHON = (3, 10)
GREEN = "\033[92m"
RED   = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"

def ok(msg):   print(f"{GREEN}  ✓ {msg}{RESET}")
def fail(msg): print(f"{RED}  ✗ {msg}{RESET}")
def info(msg): print(f"{YELLOW}  → {msg}{RESET}")

def check(label, condition, fix=""):
    if condition:
        ok(label)
        return True
    else:
        fail(label)
        if fix:
            info(f"Fix: {fix}")
        return False

def run(cmd, capture=True):
    r = subprocess.run(cmd, shell=True, capture_output=capture, text=True)
    return r.returncode == 0, r.stdout.strip(), r.stderr.strip()

print("\n" + "="*60)
print("  Workshop Environment Setup Check")
print("  AI Agents Anatomy & MCP Servers — May 2026")
print("="*60 + "\n")

errors = 0

# ── Python version ────────────────────────────────────────────────────────────
print("[ Python ]")
v = sys.version_info
passed = check(
    f"Python {v.major}.{v.minor} (need ≥ {REQUIRED_PYTHON[0]}.{REQUIRED_PYTHON[1]})",
    v >= REQUIRED_PYTHON,
    "Install Python 3.10+ from python.org"
)
if not passed: errors += 1

# ── Install packages ──────────────────────────────────────────────────────────
print("\n[ Installing packages ]")
packages = [
    ("mcp[cli]>=1.0.0",                "mcp"),
    ("gradio[mcp]>=4.44.0",           "gradio"),
    ("textblob>=0.18.0",              "textblob"),
    ("huggingface_hub[mcp]>=0.32.0",  "huggingface_hub"),
    ("smolagents[mcp]>=1.0.0",        "smolagents"),
]

for pkg, mod in packages:
    ok_install, _, err = run(f"pip install '{pkg}' -q")
    try:
        importlib.import_module(mod)
        ok(f"{pkg.split('>=')[0]} installed")
    except ImportError:
        fail(f"{mod} not importable after install")
        errors += 1

# ── TextBlob corpora ──────────────────────────────────────────────────────────
print("\n[ TextBlob Corpora ]")
try:
    import nltk
    nltk.download("punkt", quiet=True)
    nltk.download("averaged_perceptron_tagger", quiet=True)
    nltk.download("punkt_tab", quiet=True)
    from textblob import TextBlob
    result = TextBlob("I love this workshop!").sentiment
    passed = check(
        f"TextBlob working (test polarity: {round(result.polarity, 2)})",
        result.polarity > 0
    )
    if not passed: errors += 1
except Exception as e:
    fail(f"TextBlob test failed: {e}")
    errors += 1

# ── CLI tools ─────────────────────────────────────────────────────────────────
print("\n[ CLI Tools ]")
for cli, install_hint in [
    ("mcp --version",           "pip install 'mcp[cli]'"),
    ("tiny-agents --help",      "pip install 'huggingface_hub[mcp]>=0.32.0'"),
    ("npx --version",           "npm install -g npx  (requires Node.js)"),
]:
    ok_run, out, _ = run(cli)
    passed = check(
        f"`{cli.split()[0]}` available",
        ok_run,
        install_hint
    )
    if not passed: errors += 1

# ── HF Login ─────────────────────────────────────────────────────────────────
print("\n[ Hugging Face ]")
ok_run, out, _ = run("huggingface-cli whoami")
passed = check(
    f"HF CLI logged in" + (f" as: {out.split()[0]}" if ok_run else ""),
    ok_run,
    "Run: huggingface-cli login  (get token from https://huggingface.co/settings/tokens)"
)
if not passed: errors += 1

# ── Quick sentiment smoke test ────────────────────────────────────────────────
print("\n[ Smoke Test — Sentiment Analysis ]")
try:
    import json
    from textblob import TextBlob

    def sentiment_analysis(text: str) -> str:
        blob = TextBlob(text)
        return json.dumps({
            "polarity": round(blob.sentiment.polarity, 2),
            "assessment": "positive" if blob.sentiment.polarity > 0 else "negative" if blob.sentiment.polarity < 0 else "neutral"
        })

    test_cases = [
        ("I love this amazing workshop!", "positive"),
        ("This is terrible.", "negative"),
        ("The file was saved.", "neutral"),
    ]

    all_passed = True
    for text, expected in test_cases:
        result = json.loads(sentiment_analysis(text))
        got = result["assessment"]
        if got == expected:
            ok(f'"{text[:35]}..." → {got} ✓')
        else:
            fail(f'"{text[:35]}..." → expected {expected}, got {got}')
            all_passed = False
            errors += 1

except Exception as e:
    fail(f"Smoke test failed: {e}")
    errors += 1

# ── Summary ───────────────────────────────────────────────────────────────────
print("\n" + "="*60)
if errors == 0:
    print(f"{GREEN}  ✓ All checks passed! You're ready for the workshop.{RESET}")
    print(f"\n  Run order:")
    print(f"  1. cd step2-sentiment-server && python app.py")
    print(f"  2. cd step3-tiny-agent       && tiny-agents run agent.json")
else:
    print(f"{RED}  ✗ {errors} issue(s) found. Fix them before the workshop.{RESET}")
print("="*60 + "\n")

sys.exit(0 if errors == 0 else 1)
