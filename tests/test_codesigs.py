from pathlib import Path
from codesigs import (
    css_selectors, csharp_sigs, ext_sigs, file_sigs, go_sigs,
    java_sigs, js_sigs, kotlin_sigs, lua_sigs, php_sigs, py_sigs, ruby_sigs, rust_sigs, swift_sigs,
)


def test_python_and_ipython_sigs():
    src = 'def greet(name, age=10):\n    "Say hello"\n    return name\n?greet\n%timeit 1\nclass Foo:\n    def bar(self, x): return x\n'
    sigs = py_sigs(src)
    assert any('def greet(name, age=10):' in s and 'Say hello' in s for s in sigs)
    assert any('class Foo:' in s for s in sigs)
    assert any('def bar(self, x):' in s for s in sigs)


def test_multi_language_extractors_and_dispatch():
    assert 'function greet(name, age) {...}' in js_sigs('function greet(name, age) { return name; }\nclass F { bar(y) {} }')
    assert 'bar(y) {...}' in js_sigs('class F { bar(y) {} }')
    assert rust_sigs('pub fn add(a: i32, b: i32) -> i32 { a + b }') == ['fn add(a: i32, b: i32) {...}']
    assert go_sigs('func add(a, b int) int { return a + b }\nfunc (s *Srv) Start(p int) {}') == [
        'func add(a, b int) {...}', 'func (s *Srv) Start(p int) {...}',
    ]
    assert 'int add(int a, int b);' in java_sigs('class C { public int add(int a, int b) { return a+b; } }')
    assert 'string Get(int id);' in csharp_sigs('class S { public string Get(int id) { return ""; } }')
    assert kotlin_sigs('fun greet(name: String): String = name') == ['fun greet(name: String) {...}']
    assert swift_sigs('func greet(name: String) -> String { return name }') == ['func greet(name: String) {...}']
    assert ruby_sigs('def greet(name, age = 10)\n  name\nend') == ['def greet(name, age = 10) ... end']
    assert php_sigs('<?php function greet($name) { return $name; }') == ['function greet($name) {...}']
    assert lua_sigs('function greet(name)\n  return name\nend') == ['function greet(name) ... end']
    assert css_selectors('#header, .nav { display: flex; }') == ['#header, .nav {...}']
    assert ext_sigs('def f(x)\n  x\nend', 'rb') == ['def f(x) ... end']
    assert ext_sigs('anything', '.unknown') == []
    assert any('def file_sigs' in s for s in file_sigs(Path(__file__).parent.parent / 'codesigs' / 'core.py'))
