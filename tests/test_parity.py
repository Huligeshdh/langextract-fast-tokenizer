"""The package must produce exactly what LangExtract's default tokenizer does."""

from __future__ import annotations

import pytest
from langextract.core.tokenizer import RegexTokenizer, UnicodeTokenizer

from langextract_fast_tokenizer import FastTokenizer

REFERENCE = RegexTokenizer()
FAST = FastTokenizer()

CORPUS = [
    # English and punctuation
    "Hello world. This is a test!",
    "a!!b?? c... d",
    "foo_bar baz_qux",
    "trailing punctuation!!!",
    "!!!leading",
    "no-space-at-all",
    "Mr. Smith went to Washington.",
    # Line breaks matter for first_token_after_newline
    "line one\nline two",
    "line one\r\nline two",
    "a\n\n\nb",
    "  \n  leading spaces after newline",
    # Numbers
    "Order 12345 shipped on 2026-12-02",
    "3.14 and 2,718",
    "५०० and ١٢٣",  # Devanagari and Arabic-Indic digits
    # Hindi / Devanagari
    "टैब मेटफॉर्मिन 500mg दिन में दो बार भोजन के बाद लें।",
    "किताब में क्या लिखा है?",
    "श्रीमान जी, नमस्ते।",
    # Tamil, Telugu, Bengali, Gujarati, Kannada, Malayalam, Punjabi, Odia
    "தமிழ் மொழி மிகவும் பழமையானது.",
    "తెలుగు భాష చాలా మధురమైనది.",
    "বাংলা ভাষা সুন্দর।",
    "ગુજરાતી ભાષા.",
    "ಕನ್ನಡ ಭಾಷೆ.",
    "മലയാളം ഭാഷ.",
    "ਪੰਜਾਬੀ ਭਾਸ਼ਾ.",
    "ଓଡ଼ିଆ ଭାଷା.",
    # Mixed script and emoji
    "Patient: राम कुमार, BP 120/80, weight 68kg 👋",
    "emoji 😀😀 run and 😀😃 mixed",
    "mixed हिन्दी and English in one sentence.",
    # Edge cases
    "",
    " ",
    "\n",
    "___",
    "a",
    "1",
    "।",
    "“quoted” (bracketed) [square]",
    "tab\tseparated\tvalues",
    "क्",  # virama alone
    "क्ष त्र ज्ञ",  # conjuncts
]


def _shape(text: str, tokenizer) -> list[tuple[int, int, int, bool]]:
    return [
        (
            int(t.token_type),
            t.char_interval.start_pos,
            t.char_interval.end_pos,
            t.first_token_after_newline,
        )
        for t in tokenizer.tokenize(text).tokens
    ]


@pytest.mark.parametrize("text", CORPUS, ids=lambda t: repr(t)[:40])
def test_matches_reference_tokenizer(text):
    assert _shape(text, FAST) == _shape(text, REFERENCE)


def test_offsets_slice_back_to_the_original_tokens():
    text = "टैब मेटफॉर्मिन 500mg दिन में दो बार।"
    for token in FAST.tokenize(text).tokens:
        piece = text[token.char_interval.start_pos : token.char_interval.end_pos]
        assert piece.strip() == piece
        assert piece != ""


def test_token_indices_are_sequential():
    result = FAST.tokenize("one two three")
    assert [t.index for t in result.tokens] == [0, 1, 2]


def test_text_is_preserved_untouched():
    text = "किताब 500"
    assert FAST.tokenize(text).text == text


def test_differs_from_unicode_tokenizer_on_tamil():
    """Documents why the port targets RegexTokenizer, not UnicodeTokenizer.

    UnicodeTokenizer clusters graphemes, splitting Tamil words into pieces.
    Matching it would change LangExtract's default output, which is not the
    goal here.
    """
    text = "தமிழ் மொழி"
    assert _shape(text, FAST) != _shape(text, UnicodeTokenizer())
