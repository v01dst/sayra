# Sayra

A small programming language implemented in pure Python (lexer, recursive-descent
parser, tree-walking interpreter). Zero dependencies.

```sayra
fn fib(n) {
    if n < 2 { return n }
    return fib(n - 1) + fib(n - 2)
}
print fib(10)   # 55
```

## Run

```bash
python -m sayra examples/fib.sy    # or: pip install .
python -m sayra                    # REPL
```

As a library: `from sayra import run; run("print 1 + 2")` returns `["3"]`.

## Language tour

| Feature | Syntax |
|---|---|
| Variables | `let x = 5`, reassign `x = x + 1` |
| Output | `print expr` |
| Conditionals | `if cond { ... } else { ... }` |
| Loops | `while cond { ... }`, `for x in xs { ... }` |
| Functions | `fn name(a, b) { return expr }` (closures, recursion) |
| Types | numbers (`3`, `3.5`), strings `"..."`, booleans `true`/`false`, lists `[1, 2]` |
| Operators | `+ - * / %`, `== != < <= > >=`, `&& || !`, unary `-` |
| Indexing | `xs[0]`, `s[1]` (negative indices allowed) |
| Comments | `# to end of line` |
| Builtins | `len`, `str`, `int`, `type`, `push(list, v)`, `range(n)` / `range(a, b)`, `input(prompt)` |

Semantics notes:

- `+` on strings concatenates (numbers are stringified); on lists it concatenates.
- `&&` / `||` short-circuit and return operand values (Python-style).
- Blocks introduce a new scope; `let` inside a block shadows outer names.
- Errors carry line numbers: `SayraSyntaxError` while lexing/parsing,
  `SayraRuntimeError` while running.

## Examples

- `examples/fib.sy` — recursion + loops
- `examples/lists.sy` — lists, builtins, `type()`

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see `LICENSE`.
