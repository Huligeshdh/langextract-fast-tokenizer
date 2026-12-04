# langextract-fast-tokenizer

[![PyPI](https://img.shields.io/pypi/v/langextract-fast-tokenizer)](https://pypi.org/project/langextract-fast-tokenizer/)
[![Python](https://img.shields.io/pypi/pyversions/langextract-fast-tokenizer)](https://pypi.org/project/langextract-fast-tokenizer/)
[![Tests](https://github.com/Huligeshdh/langextract-fast-tokenizer/actions/workflows/tests.yml/badge.svg)](https://github.com/Huligeshdh/langextract-fast-tokenizer/actions)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

A drop-in replacement for LangExtract's default tokenizer. It returns the identical token stream — same token types, same character intervals, same newline flags — and runs three to four times faster.

The scanning core is Rust. When the extension is not built, the same algorithm runs in pure Python, so results never depend on which path is active, only the speed does.

## Install

```bash
pip install langextract-fast-tokenizer
```

## Quick start

```python
from langextract.core.tokenizer import RegexTokenizer
from langextract_fast_tokenizer import FastTokenizer

text = "टैब मेटफॉर्मिन 500mg दिन में दो बार भोजन के बाद लें।"

RegexTokenizer().tokenize(text).tokens   # 9 tokens
FastTokenizer().tokenize(text).tokens    # the same 9 tokens, faster
```

`FastTokenizer` implements LangExtract's `Tokenizer` interface, so it can be passed anywhere a tokenizer is accepted:

```python
from langextract import chunking
from langextract_fast_tokenizer import FastTokenizer

tokenized = FastTokenizer().tokenize(document_text)
chunks = list(chunking.chunk_document(tokenized, max_char_buffer=1000))
```

## API

| Member | Type | Description |
| --- | --- | --- |
| `FastTokenizer()` | class | Implements `langextract.core.tokenizer.Tokenizer` |
| `.tokenize(text)` | method | Returns a `TokenizedText` with the same tokens as `RegexTokenizer` |
| `.is_native` | property | `True` when the Rust extension is loaded |

## Why it is faster

LangExtract tokenizes every document before chunking it and aligning extractions. The default tokenizer does three regex operations per token: a match, a `fullmatch` to classify it, and a `text.find` to detect a preceding newline. This package does the same work in a single pass.

## Speed

Hindi plus English, 58,800 characters, best of three runs, token counts identical (14,400 both):

| Machine | `RegexTokenizer` | `FastTokenizer` | Speedup |
| --- | --- | --- | --- |
| Windows 11, Python 3.11 | 77.2 ms | 24.8 ms | **3.12x** |
| Linux, Python 3.12 | 385 ms | 95 ms | **4.05x** |

Both rows are the pure-Python path. The Rust core goes further.

```bash
python bench/bench.py
```

## How it works

1. **One pass instead of three.** A single `finditer` finds runs of letters and digits; the gaps between them are scanned once for punctuation.
2. **Punctuation runs by hand.** The reference groups identical symbols with a regex backreference (`([^\w\s]|_)\1*`), which Rust's regex engine does not support. `!!!` is one token, `!?` is two — implemented directly.
3. **Offsets converted at the boundary.** Rust counts bytes, Python counts code points; a lookup table maps one to the other so `char_interval` is always correct.

## Parity is the contract

`tests/test_parity.py` compares both tokenizers on token type, character interval and newline flag across a corpus of:

- English, punctuation runs, underscores, abbreviations, tabs
- Devanagari, Tamil, Telugu, Bengali, Gujarati, Kannada, Malayalam, Punjabi, Odia
- Devanagari and Arabic-Indic digits
- emoji, mixed-script sentences, conjuncts, a lone virama
- `\n`, `\r\n`, repeated newlines, empty strings

```bash
pytest tests -q
# 43 passed
```

One deliberate difference: this matches `RegexTokenizer`, not `UnicodeTokenizer`. The latter clusters graphemes and splits Tamil words into pieces (`தமிழ்` becomes `த`, `மி`, `ழ்`). Matching it would change LangExtract's default output, which is not the goal here.

## Building the Rust core

Needs a Rust toolchain and a C linker:

1. Install Rust from https://rustup.rs
2. On Windows, install **Visual Studio Build Tools** with "Desktop development with C++" — rustup alone has no linker
3. Then:

```bash
pip install maturin
maturin develop --release
pytest tests -q
python bench/bench.py
```

If `cargo build` fails on the `pyo3` version, bump it in `Cargo.toml` to the latest release that supports your Python.

## Development

```bash
git clone https://github.com/Huligeshdh/langextract-fast-tokenizer
cd langextract-fast-tokenizer
pip install -e ".[test]"
pytest tests -q
```

## Roadmap

- **0.1.0** — pure-Python scanner, 3–4x faster, published
- **0.2.0** — Rust core compiled for Linux, macOS and Windows, with wheels built in CI

## License

Apache-2.0. Not affiliated with Google.
