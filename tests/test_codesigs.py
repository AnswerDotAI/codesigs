from pathlib import Path
from codesigs import (
    css_selectors, csharp_sigs, ext_sigs, file_sigs, go_sigs,
    java_sigs, js_sigs, kotlin_sigs, lua_sigs, php_sigs, py_sigs, ruby_sigs, rust_sigs, swift_sigs,
)


def test_python_and_ipython_sigs():
    src = r'''def greet(name, age=10):
    "Say hello"
    return name
?greet
%timeit 1
class Foo:
    @staticmethod
    def bar(x): return x
'''
    sigs = py_sigs(src)
    assert any('def greet(name, age=10):' in s and 'Say hello' in s for s in sigs)
    assert sigs[1] == 'class Foo: ...'
    assert sigs[-1] == '    def bar(x): ...'
    assert py_sigs('def rôle(): "x\u2028y"; return 1') == ['def rôle(): "x\u2028y" ...']


def test_multi_language_extractors_and_dispatch():
    assert 'function greet(name, age) {...}' in js_sigs('function greet(name, age) { return name; }\nclass F { bar(y) {} }')
    assert 'bar(y) {...}' in js_sigs('class F { bar(y) {} }')
    assert rust_sigs('pub fn add(a: i32, b: i32) -> i32 { a + b }') == ['fn add(a: i32, b: i32) {...}']
    assert go_sigs('func add(a, b int) int { return a + b }\nfunc (s *Srv) Start(p int) {}') == [
        'func add(a, b int) {...}', 'func (s *Srv) Start(p int) {...}',
    ]
    assert java_sigs('class C { public int size(String s) { return s.length(); } }') == ['int size(String s);']
    assert csharp_sigs('class S { public User Get(int id) { return null; } }') == ['User Get(int id);']
    assert kotlin_sigs('fun greet(name: String): String = name') == ['fun greet(name: String) {...}']
    assert swift_sigs('func greet(name: String, n: Int = 1) -> String { return name }') == ['func greet(name: String, n: Int = 1) {...}']
    assert ruby_sigs('def greet(name, age = 10)\n  name\nend') == ['def greet(name, age = 10) ... end']
    assert php_sigs('<?php function greet($name) { return $name; }') == ['function greet($name) {...}']
    assert lua_sigs('function greet(name)\n  return name\nend') == ['function greet(name) ... end']
    assert css_selectors('#header, .nav { display: flex; }') == ['#header, .nav {...}']
    assert ext_sigs('def f(x)\n  x\nend', 'rb') == ['def f(x) ... end']
    assert ext_sigs('anything', '.unknown') == []
    assert any('def file_sigs' in s for s in file_sigs(Path(__file__).parent.parent / 'codesigs' / 'core.py'))
