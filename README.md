# langextract-fast-tokenizer

A drop-in replacement for LangExtract's default tokenizer. It returns the
identical token stream — same token types, same character intervals, same
newline flags — and runs three to four times faster.

The scanning core is Rust. When the extension is not built, the same algorithm
runs in pure Python, so results never depend on which path is active, only the
speed does.

## Install

```bash
pip install langextract-fast-tokenizer
