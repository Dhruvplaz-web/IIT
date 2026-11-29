# Evaluation Results

## Summary by Version (`dev.jsonl`, 300 requests)

| Version | Score | Accuracy | Wrong Commits | Earliness | Searches/Req | Latency (ms/word) | Notes |
|---|---:|---:|---:|---:|---:|---:|---|
| baseline | 20.0 | 0.527 | 0 | 0.0% | ~1.0+ | — | Starter `BaselineAgent` (`evaluate.py`) |
| v0.1-safe | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.08 | Base parser + cached `finish()` search; early commit disabled |
