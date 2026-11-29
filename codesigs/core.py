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
from fastcore.pyparse import parse_py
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
    lines = src.splitlines()
    return [_node_sig(s, lines) for s in parse_py(ipy_parse(src)).all_defs]


def ipy_parse(
    src:str,    # Python or IPython source code
) -> ast.Module: # Parsed AST with IPython magic/shell/`?` lines blanked out
    "Parse Python source into an AST, blanking out IPython magics (`%`), shell escapes (`!`), and `?` help lines."
    lines = src.splitlines()
    while True:
        try: return ast.parse('\n'.join(lines))
        except SyntaxError as e:
            if not e.lineno: raise
            ln = lines[e.lineno - 1].strip()
            if ln.endswith('?') or ln.startswith(('%', '!', '?')): lines[e.lineno - 1] = ''
            else: raise


def js_sigs(
    src:str,               # JavaScript or TypeScript source code
    lang:str="javascript", # Tree-sitter grammar (`"javascript"` or `"typescript"`)
) -> list[str]:            # Extracted function and method signatures
    "Extract function and method signatures from JS/TS source."
    sigs = _get_sigs(src, lang, ["function_declaration"], "identifier", "formal_parameters",
        lambda n, nm, ps: f"function {nm}{ps} {{...}}")
    sigs += _get_sigs(src, lang, ["method_definition"], "property_identifier", "formal_parameters",
        lambda n, nm, ps: f"{nm}{ps} {{...}}")
    return sigs


def rust_sigs(src:str) -> list[str]:
    "Extract function signatures from Rust source."
    return _get_sigs(src, "rust", ["function_item"], "identifier", "parameters", lambda n, nm, ps: f"fn {nm}{ps} {{...}}")


def go_sigs(src:str) -> list[str]:
    "Extract function and method signatures from Go source."
    root = SgRoot(src, "go").root()
    sigs = []
    for n in root.find_all(kind="function_declaration"):
        name, params = n.find(kind="identifier"), n.find(kind="parameter_list")
        if name and params: sigs.append(f"func {name.text()}{params.text()} {{...}}")
    for n in root.find_all(kind="method_declaration"):
        recv, name = n.find(kind="parameter_list"), n.find(kind="field_identifier")
        params = n.find_all(kind="parameter_list")
        if name and len(params) > 1: sigs.append(f"func {recv.text()} {name.text()}{params[1].text()} {{...}}")
    return sigs


def java_sigs(src:str) -> list[str]:
    "Extract method signatures from Java source."
    def fmt(n, nm, ps):
        typ = n.find(kind="type_identifier") or n.find(kind="void_type") or n.find(kind="integral_type")
        return f"{typ.text() if typ else 'void'} {nm}{ps};"
    return _get_sigs(src, "java", ["method_declaration"], "identifier", "formal_parameters", fmt)


def csharp_sigs(src:str) -> list[str]:
    "Extract method signatures from C# source."
    def fmt(n, nm, ps):
        typ = n.find(kind="predefined_type") or n.find(kind="identifier")
        return f"{typ.text() if typ else 'void'} {nm}{ps};"
    return _get_sigs(src, "csharp", ["method_declaration"], "identifier", "parameter_list", fmt)


def kotlin_sigs(src:str) -> list[str]:
    "Extract function signatures from Kotlin source."
    return _get_sigs(src, "kotlin", ["function_declaration"], "simple_identifier", "function_value_parameters",
        lambda n, nm, ps: f"fun {nm}{ps} {{...}}")


def swift_sigs(src:str) -> list[str]:
    "Extract function signatures from Swift source."
    return _get_sigs(src, "swift", ["function_declaration"], "simple_identifier", "parameter",
        lambda n, nm, ps: f"func {nm}({ps}) {{...}}")


def ruby_sigs(src:str) -> list[str]:
    "Extract method signatures from Ruby source."
    return _get_sigs(src, "ruby", ["method"], "identifier", "method_parameters", lambda n, nm, ps: f"def {nm}{ps} ... end")


def php_sigs(src:str) -> list[str]:
    "Extract function and method signatures from PHP source."
    return _get_sigs(src, "php", ["function_definition", "method_declaration"], "name", "formal_parameters",
        lambda n, nm, ps: f"function {nm}{ps} {{...}}")


def lua_sigs(src:str) -> list[str]:
    "Extract function signatures from Lua source."
    return _get_sigs(src, "lua", ["function_declaration"], "identifier", "parameters",
        lambda n, nm, ps: f"function {nm}{ps} ... end")


def css_selectors(src:str) -> list[str]:
    "Extract CSS selectors from source."
    root = SgRoot(src, "css").root()
    return [f"{n.text()} {{...}}" for n in root.find_all(kind="selectors")]


def _node_sig(s, lines):
    body_start = max(s.node.body[0].lineno - 1, s.lineno)
    sig = '\n'.join(lines[s.lineno - 1:body_start])
    doc = '\n'.join(lines[s.doc_node.lineno - 1:s.doc_node.end_lineno]) if s.doc_node else ''
    return (f"{sig}\n{doc}" if doc else sig).strip('\r\n') + ' ...'


def _get_sigs(src, lang, kinds, name_kind, params_kind, fmt):
    root = SgRoot(src, lang).root()
    sigs = []
    for kind in kinds:
        for n in root.find_all(kind=kind):
            name, params = n.find(kind=name_kind), n.find(kind=params_kind)
            if name and params: sigs.append(fmt(n, name.text(), params.text()))
    return sigs


_ts_sigs = partial(js_sigs, lang="typescript")
_sigs_fns = {'.py': py_sigs, '.js': js_sigs, '.ts': _ts_sigs, '.jsx': js_sigs, '.tsx': _ts_sigs, '.java': java_sigs,
    '.rs': rust_sigs, '.cs': csharp_sigs, '.css': css_selectors, '.go': go_sigs, '.rb': ruby_sigs,
    '.php': php_sigs, '.kt': kotlin_sigs, '.kts': kotlin_sigs, '.swift': swift_sigs, '.lua': lua_sigs}
