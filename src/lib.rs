//! Native scanning core for langextract-fast-tokenizer.
//!
//! Mirrors `langextract.core.tokenizer.RegexTokenizer`, which tokenizes with
//!
//! ```text
//! [^\W\d_]+   |   \d+   |   ([^\w\s]|_)\1*
//! ```
//!
//! The third branch uses a backreference, which the `regex` crate does not
//! support. It is handled here instead: letters and digits are found by the
//! regex, and the gaps between those matches contain only whitespace,
//! underscores and symbols, so punctuation runs are grouped by scanning the
//! gaps character by character.

use pyo3::prelude::*;
use regex::Regex;
use std::sync::OnceLock;

/// Matches langextract's TokenType values.
const WORD: u8 = 0;
const NUMBER: u8 = 1;
const PUNCTUATION: u8 = 2;

/// `[^\W\d_]+` (letters and marks) or `\d+` (decimal digits).
///
/// Both classes are Unicode-aware in the `regex` crate, matching Python's
/// `regex` module: `\w` includes combining marks, so Indic vowel signs and
/// viramas stay inside a word rather than splitting it.
fn word_or_number() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r"(?P<word>[^\W\d_]+)|(?P<num>\d+)").expect("valid pattern")
    })
}

/// Maps byte offsets to character offsets.
///
/// Python string indices count code points; Rust slicing counts bytes. Every
/// position reported to Python is converted through this table.
fn char_offsets(text: &str) -> Vec<usize> {
    let mut offsets = vec![0usize; text.len() + 1];
    let mut char_index = 0usize;
    for (byte_index, ch) in text.char_indices() {
        for offset in 0..ch.len_utf8() {
            offsets[byte_index + offset] = char_index;
        }
        char_index += 1;
    }
    offsets[text.len()] = char_index;
    offsets
}

fn has_newline(slice: &str) -> bool {
    slice.contains('\n') || slice.contains('\r')
}

struct Scanner<'a> {
    text: &'a str,
    offsets: Vec<usize>,
    out: Vec<(u8, usize, usize, bool)>,
    /// Byte offset where the previous token ended.
    prev_end: usize,
}

impl<'a> Scanner<'a> {
    fn new(text: &'a str) -> Self {
        Self {
            text,
            offsets: char_offsets(text),
            out: Vec::new(),
            prev_end: 0,
        }
    }

    /// Records a token spanning `[start_byte, end_byte)`.
    ///
    /// `first_token_after_newline` is true when the text between the previous
    /// token and this one contains a line break — the same rule the reference
    /// implementation applies to every token, punctuation included.
    fn push(&mut self, token_type: u8, start_byte: usize, end_byte: usize) {
        let after_newline = if self.out.is_empty() {
            false
        } else {
            has_newline(&self.text[self.prev_end..start_byte])
        };
        self.out.push((
            token_type,
            self.offsets[start_byte],
            self.offsets[end_byte],
            after_newline,
        ));
        self.prev_end = end_byte;
    }

    /// Emits punctuation tokens for a gap that the word/number regex skipped.
    ///
    /// A run of the *same* punctuation character is one token (`!!!`), while a
    /// change of character starts a new one (`!?`). Whitespace ends a run and
    /// is never a token.
    fn push_gap_punctuation(&mut self, start_byte: usize, end_byte: usize) {
        let mut run_start: Option<(usize, char)> = None;
        let mut byte = start_byte;

        for ch in self.text[start_byte..end_byte].chars() {
            let width = ch.len_utf8();
            if ch.is_whitespace() {
                if let Some((run_byte, _)) = run_start.take() {
                    self.push(PUNCTUATION, run_byte, byte);
                }
                byte += width;
                continue;
            }
            match run_start {
                Some((run_byte, run_char)) if run_char == ch => {
                    let _ = run_byte;
                }
                Some((run_byte, _)) => {
                    self.push(PUNCTUATION, run_byte, byte);
                    run_start = Some((byte, ch));
                }
                None => run_start = Some((byte, ch)),
            }
            byte += width;
        }

        if let Some((run_byte, _)) = run_start {
            self.push(PUNCTUATION, run_byte, end_byte);
        }
    }

    fn run(mut self) -> Vec<(u8, usize, usize, bool)> {
        let re = word_or_number();
        let mut cursor = 0usize;

        for caps in re.captures_iter(self.text) {
            let matched = caps.get(0).expect("group 0 always present");
            let start = matched.start();
            let end = matched.end();

            if start > cursor {
                self.push_gap_punctuation(cursor, start);
            }

            let token_type = if caps.name("num").is_some() { NUMBER } else { WORD };
            self.push(token_type, start, end);
            cursor = end;
        }

        if cursor < self.text.len() {
            self.push_gap_punctuation(cursor, self.text.len());
        }

        self.out
    }
}

/// Tokenizes text into `(token_type, start, end, first_after_newline)` rows.
///
/// `start` and `end` are character offsets, so they can be used directly to
/// slice the original Python string.
#[pyfunction]
fn tokenize(text: &str) -> PyResult<Vec<(u8, usize, usize, bool)>> {
    Ok(Scanner::new(text).run())
}

#[pymodule]
fn _core(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(tokenize, m)?)?;
    Ok(())
}
