"""Fast, drop-in replacement for LangExtract's default ``RegexTokenizer``.

The public API is a ``Tokenizer`` subclass, so it can be passed anywhere
LangExtract accepts one::

    from langextract_fast_tokenizer import FastTokenizer

    tokens = FastTokenizer().tokenize("à¤Ÿà¥ˆà¤¬ à¤®à¥‡à¤Ÿà¤«à¥‰à¤°à¥à¤®à¤¿à¤¨ 500mg à¤¦à¤¿à¤¨ à¤®à¥‡à¤‚ à¤¦à¥‹ à¤¬à¤¾à¤°à¥¤")

The scanning core is Rust. When the extension is not built â€” a source checkout
without a toolchain, or a platform with no wheel â€” the same algorithm runs in
pure Python, so results never change, only speed does.
"""

from __future__ import annotations

from langextract.core.tokenizer import (
    CharInterval,
    Token,
    TokenizedText,
    Tokenizer,
    TokenType,
)

try:  # pragma: no cover - depends on how the package was built
    from . import _core as _native

    NATIVE = True
except ImportError:  # pragma: no cover
    from . import _scan as _native

    NATIVE = False

__all__ = ["FastTokenizer", "NATIVE"]
__version__ = "0.1.1"


class FastTokenizer(Tokenizer):
    """Regex-compatible tokenizer with a native scanning core.

    Produces exactly the tokens ``langextract.core.tokenizer.RegexTokenizer``
    produces: runs of letters, runs of decimal digits, and runs of the same
    punctuation character, each with its character interval and a flag marking
    the first token after a line break.

    The parity test in ``tests/test_parity.py`` holds this to that promise over
    a corpus of English, Indic and mixed text.
    """

    @property
    def is_native(self) -> bool:
        """True when the Rust extension is loaded."""
        return NATIVE

    def tokenize(self, text: str) -> TokenizedText:
        """Splits text into tokens.

        Args:
            text: The text to tokenize.

        Returns:
            A ``TokenizedText`` holding the same tokens as ``RegexTokenizer``.
        """
        rows = _native.scan(text) if not NATIVE else _native.tokenize(text)
        tokens = [
            Token(
                index=index,
                token_type=TokenType(token_type),
                char_interval=CharInterval(start_pos=start, end_pos=end),
                first_token_after_newline=after_newline,
            )
            for index, (token_type, start, end, after_newline) in enumerate(rows)
        ]
        return TokenizedText(text=text, tokens=tokens)

