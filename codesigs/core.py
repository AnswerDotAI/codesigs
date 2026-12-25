r"""Extract class, function, and method signatures from source code across over a dozen languages using `ast` (Python) and `ast-grep-py`.

Use `file_sigs` to extract signatures from a file path, `ext_sigs` to dispatch on a file extension, or call a language-specific extractor directly (`py_sigs`, `js_sigs`, `rust_sigs`, `go_sigs`, `java_sigs`, `csharp_sigs`, `kotlin_sigs`, `swift_sigs`, `ruby_sigs`, `php_sigs`, `lua_sigs`, `css_selectors`).

```{python}
assert py_sigs("def greet(name: str):\n    return name") == ["def greet(name: str): ..."]
assert ext_sigs("fn add(a: i32, b: i32) -> i32 { a + b }", ".rs") == ["fn add(a: i32, b: i32) {...}"]
```
"""
# - order: 1
# - title: Core API

import ast
from ast_grep_py import SgRoot
from fastcore.pyparse import PySource, parse_py
from fastcore.utils import *

__all__ = [
    'file_sigs', 'ext_sigs',
    'py_sigs', 'ipy_parse', 'js_sigs', 'rust_sigs', 'go_sigs', 'java_sigs',
    'csharp_sigs', 'kotlin_sigs', 'swift_sigs', 'ruby_sigs', 'php_sigs', 'lua_sigs', 'css_selectors',
]


"""## Entry points"""


def file_sigs(
    fname:str|Path, # Source file path (expands `~`)
) -> list[str]:     # Extracted signature strings, or `[]` for unknown extensions or non-UTF-8 files
    "Read `fname` and extract signatures for its file extension."
    fname = Path(fname).expanduser()
    try: s = fname.read_text()
    except UnicodeDecodeError: return []
    return ext_sigs(s, fname.suffix)


def ext_sigs(
    src:str, # Source code text
    ext:str, # File extension with or without leading dot (e.g. `'.py'`, `'rs'`)
) -> list[str]: # Extracted signature strings, or `[]` if `ext` is unsupported
    "Extract signatures from `src` using the language extractor for `ext`."
    if not ext.startswith('.'): ext = '.' + ext
    fn = _sigs_fns.get(ext)
    return [] if fn is None else fn(src)


"""## Language extractors"""


def py_sigs(
    src:str,    # Python or IPython source code
) -> list[str]: # Class, function, and method signatures (with docstrings) ending in `...`
    "Extract class, function, and method signatures from Python source (tolerating IPython magics and `?`)."
    source = PySource(src)
    return [_node_sig(s, source) for s in parse_py(ipy_parse(src)).all_defs]


def ipy_parse(
    src:str,    # Python or IPython source code
) -> ast.Module: # Parsed AST with IPython magic/shell/`?` lines blanked out
    "Parse Python source into an AST, blanking out IPython magics (`%`), shell escapes (`!`), and `?` help lines."
    lines = None
    while True:
        try: return ast.parse(src)
        except SyntaxError as e:
            if not e.lineno: raise
            if lines is None: lines = PySource(src).lines
            i = e.lineno-1
            ln = lines[i].strip()
            if not (ln.endswith('?') or ln.startswith(('%', '!', '?'))): raise
            lines[i] = '\n'
            src = ''.join(lines)


def js_sigs(
    src:str,               # JavaScript or TypeScript source code
    lang:str="javascript", # Tree-sitter grammar (`"javascript"` or `"typescript"`)
) -> list[str]:            # Extracted function and method signatures
    "Extract function and method signatures from JS/TS source."
    nodes = _sigs(src, lang, 'function_declaration', 'method_definition')
    return [f"{'function ' if n.kind()=='function_declaration' else ''}{sig} {{...}}" for n,sig in nodes]


def rust_sigs(src:str) -> list[str]:
    "Extract function signatures from Rust source."
    return [f'fn {sig} {{...}}' for _,sig in _sigs(src, 'rust', 'function_item')]


def go_sigs(src:str) -> list[str]:
    "Extract function and method signatures from Go source."
    def receiver(n): return r.text()+' ' if (r:=n.field('receiver')) else ''
    return [f'func {receiver(n)}{sig} {{...}}' for n,sig in _sigs(src, 'go', 'function_declaration', 'method_declaration')]


def java_sigs(src:str) -> list[str]:
    "Extract method signatures from Java source."
    return [f"{n.field('type').text()} {sig};" for n,sig in _sigs(src, 'java', 'method_declaration')]


def csharp_sigs(src:str) -> list[str]:
    "Extract method signatures from C# source."
    return [f"{n.field('returns').text()} {sig};" for n,sig in _sigs(src, 'csharp', 'method_declaration')]


def kotlin_sigs(src:str) -> list[str]:
    "Extract function signatures from Kotlin source."
    def signature(n):
        parts = (c.text() for c in n.children() if c.kind() in ('simple_identifier', 'function_value_parameters'))
        return 'fun ' + ''.join(parts) + ' {...}'
    return [signature(n) for n in _declarations(src, 'kotlin', 'function_declaration')]


def swift_sigs(src:str) -> list[str]:
    "Extract function signatures from Swift source."
    def signature(n):
        end = next(c for c in n.children() if c.kind()==')')
        return 'func ' + src[n.field('name').range().start.index:end.range().end.index] + ' {...}'
    return [signature(n) for n in _declarations(src, 'swift', 'function_declaration')]


def ruby_sigs(src:str) -> list[str]:
    "Extract method signatures from Ruby source."
    return [f'def {sig} ... end' for _,sig in _sigs(src, 'ruby', 'method')]


def php_sigs(src:str) -> list[str]:
    "Extract function and method signatures from PHP source."
    return [f'function {sig} {{...}}' for _,sig in _sigs(src, 'php', 'function_definition', 'method_declaration')]


def lua_sigs(src:str) -> list[str]:
    "Extract function signatures from Lua source."
    return [f'function {sig} ... end' for _,sig in _sigs(src, 'lua', 'function_declaration')]


def css_selectors(src:str) -> list[str]:
    "Extract CSS selectors from source."
    return [f"{n.text()} {{...}}" for n in _declarations(src, 'css', 'selectors')]


def _node_sig(s, src):
    start = src.offsets[s.lineno-1]
    first = s.node.body[0]
    if s.defs and s.defs[0].node is first: stop = src.offsets[s.defs[0].start_lineno-1]
    else:
        body,end = src.span(first)
        stop = end if s.doc_node else body
    return src.text[start:stop].rstrip() + ' ...'


def _declarations(src, lang, *kinds):
    root = SgRoot(src, lang).root()
    return (n for kind in kinds for n in root.find_all(kind=kind))


def _sigs(src, lang, *kinds):
    for n in _declarations(src, lang, *kinds):
        name,params = n.field('name'),n.field('parameters')
        if name: yield n, name.text() + (params.text() if params else '')


_ts_sigs = partial(js_sigs, lang="typescript")
_sigs_fns = {'.py': py_sigs, '.js': js_sigs, '.ts': _ts_sigs, '.jsx': js_sigs, '.tsx': _ts_sigs, '.java': java_sigs,
    '.rs': rust_sigs, '.cs': csharp_sigs, '.css': css_selectors, '.go': go_sigs, '.rb': ruby_sigs,
    '.php': php_sigs, '.kt': kotlin_sigs, '.kts': kotlin_sigs, '.swift': swift_sigs, '.lua': lua_sigs}
