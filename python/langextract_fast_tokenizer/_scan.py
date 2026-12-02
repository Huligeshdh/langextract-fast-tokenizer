"""Pure-Python mirror of the Rust scanner.

This exists for two reasons: the package must work when the native extension
is not built, and the parity test can then check the *algorithm* against
LangExtract's reference tokenizer on any machine, with the Rust extension held
to the same standard.

Keep this file and `src/lib.rs` in step: they implement the same algorithm.
"""

from __future__ import annotations

import regex

WORD = 0
NUMBER = 1
PUNCTUATION = 2

# Same alternation the reference uses for its first two branches, compiled with
# the same `regex` module: its \w includes combining marks, so Indic vowel signs
# and viramas stay inside a word instead of splitting it. The third branch
# relies on a backreference, which is handled by push_gap below.
_WORD_OR_NUMBER = regex.compile(r"[^\W\d_]+|\d+")
_DIGITS = regex.compile(r"\d+")


def scan(text: str) -> list[tuple[int, int, int, bool]]:
    """Tokenizes text into ``(token_type, start, end, after_newline)`` rows.

    Offsets are character offsets, matching Python string indexing.
    """
    rows: list[tuple[int, int, int, bool]] = []
    prev_end = 0
    cursor = 0

    def push(token_type: int, start: int, end: int) -> None:
        nonlocal prev_end
        after_newline = False
        if rows:
            gap = text[prev_end:start]
            after_newline = "\n" in gap or "\r" in gap
        rows.append((token_type, start, end, after_newline))
        prev_end = end

    def push_gap(start: int, end: int) -> None:
        run_start: int | None = None
        run_char: str | None = None
        index = start
        while index < end:
            ch = text[index]
            if ch.isspace():
                if run_start is not None:
                    push(PUNCTUATION, run_start, index)
                    run_start = None
                    run_char = None
            elif run_char is not None and ch == run_char:
                pass  # same symbol extends the run
            else:
                if run_start is not None:
                    push(PUNCTUATION, run_start, index)
                run_start = index
                run_char = ch
            index += 1
        if run_start is not None:
            push(PUNCTUATION, run_start, end)

    for match in _WORD_OR_NUMBER.finditer(text):
        start, end = match.span()
        if start > cursor:
            push_gap(cursor, start)
        token_type = NUMBER if _DIGITS.fullmatch(match.group()) else WORD
        push(token_type, start, end)
        cursor = end

    if cursor < len(text):
        push_gap(cursor, len(text))

    return rows
