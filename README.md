# codesigs

## About `codesigs`

`codesigs` extracts function and method signatures from source code across over a dozen programming languages. It uses [ast-grep](https://ast-grep.github.io/) for most languages and Python’s built-in `ast` module for Python files, providing accurate syntax-aware parsing rather than brittle regex matching.

This is useful for:

- **Documentation generation** - quickly summarize the public API of a codebase
- **Code search and navigation** - find functions by signature pattern
- **LLM context preparation** - provide compact API summaries to language models without including full implementations
- **Codebase analysis** - understand the structure of unfamiliar projects

## Installation

Install latest from [pypi](https://pypi.org/project/codesigs/)

``` sh
$ pip install codesigs
```

## How to use

Pass source code to a language-specific function to get a list of signatures:

``` python
from codesigs import py_sigs, ext_sigs, file_sigs
sigs = py_sigs("""
def greet(name, age=10):
    "Say hello to someone"
    return f"Hello {name}, you are {age}"

class Calculator:
    def add(self, a, b):
        return a + b
""")
for o in sigs: print(o)
```

    def greet(name, age=10):
        "Say hello to someone" ...
    class Calculator: ...
        def add(self, a, b): ...

Use [`ext_sigs`](https://AnswerDotAI.github.io/codesigs/core.html#ext_sigs) when you have source code and know the file extension:

``` python
ext_sigs("function greet(name) { return `Hello ${name}`; }", ".js")
```

    ['function greet(name) {...}']

[`file_sigs`](https://AnswerDotAI.github.io/codesigs/core.html#file_sigs) infers the language from the filename. From the repository root, print the first two signatures in `codesigs` itself. Multiline signatures retain their parameter comments:

```python
for sig in file_sigs('codesigs/core.py')[:2]: print(sig)
```

    def file_sigs(
        fname:str|Path, # Source file path (expands `~`)
    ) -> list[str]:     # Extracted signature strings, or `[]` for unknown extensions or non-UTF-8 files
        "Read `fname` and extract signatures for its file extension." ...
    def ext_sigs(
        src:str, # Source code text
        ext:str, # File extension with or without leading dot (e.g. `'.py'`, `'rs'`)
    ) -> list[str]: # Extracted signature strings, or `[]` if `ext` is unsupported
        "Extract signatures from `src` using the language extractor for `ext`." ...

The package supports Python, JavaScript/TypeScript, Java, Rust, C#, CSS, Go, Ruby, PHP, Kotlin, Swift, and Lua. Each language has a dedicated function (e.g. [`js_sigs`](https://AnswerDotAI.github.io/codesigs/core.html#js_sigs), [`rust_sigs`](https://AnswerDotAI.github.io/codesigs/core.html#rust_sigs)), or use [`ext_sigs`](https://AnswerDotAI.github.io/codesigs/core.html#ext_sigs)/[`file_sigs`](https://AnswerDotAI.github.io/codesigs/core.html#file_sigs) which auto-detect from the extension.
