"""Compares FastTokenizer with LangExtract's default RegexTokenizer."""

import time

from langextract.core.tokenizer import RegexTokenizer
from langextract_fast_tokenizer import NATIVE, FastTokenizer

HINDI = "टैब मेटफॉर्मिन 500mg दिन में दो बार भोजन के बाद लें। मरीज़ को आराम की सलाह दी गई। "
ENGLISH = "The patient was advised rest and a follow-up visit in two weeks. "
TEXT = (HINDI + ENGLISH) * 400  # ~0.2 MB


def measure(tokenizer, text, repeats=3):
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        result = tokenizer.tokenize(text)
        best = min(best, time.perf_counter() - start)
    return best, len(result.tokens)


def main():
    chars = len(TEXT)
    mb = chars / 1_000_000

    ref_time, ref_tokens = measure(RegexTokenizer(), TEXT)
    fast_time, fast_tokens = measure(FastTokenizer(), TEXT)

    print(f"text: {chars:,} chars ({mb:.2f} MB), backend: {'rust' if NATIVE else 'python'}")
    print(f"tokens: reference={ref_tokens} fast={fast_tokens} equal={ref_tokens == fast_tokens}")
    print(f"RegexTokenizer   {ref_time * 1000:8.1f} ms   {mb / ref_time:6.2f} MB/s")
    print(f"FastTokenizer    {fast_time * 1000:8.1f} ms   {mb / fast_time:6.2f} MB/s")
    print(f"speedup          {ref_time / fast_time:8.2f}x")


if __name__ == "__main__":
    main()
