## Measured

Hindi plus English, 58,800 characters, best of three runs, token counts
identical (14,400 both):

| Machine | `RegexTokenizer` | `FastTokenizer` | Speedup |
| --- | --- | --- | --- |
| Windows 11, Python 3.11 | 78.3 ms | 24.5 ms | **3.20x** |
| Linux, Python 3.12 | 385 ms | 95 ms | **4.05x** |

Both are the pure-Python path. The speedup varies with the machine; the token
output does not.

A Rust core is included in this repository (`src/lib.rs`); once built it
replaces the Python scanner and the speedup grows well beyond this. The Python
path stays as the fallback, so results never depend on which one is active.
