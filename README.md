# Clarity Programming Language

A programming language designed to be **easy for LLMs to parse and generate** while remaining **readable for humans**.

## Quick Start

```bash
# Run a program
python3 interpreter.py examples/fibonacci.cl

# Start the REPL
python3 interpreter.py
```

## Example

```clarity
fn fibonacci(n: Int) -> Int:
    if n <= 1:
        return n
    end
    return fibonacci(n - 1) + fibonacci(n - 2)
end

fn main():
    for i in 0..15:
        print("fib(" ++ to_string(i) ++ ") = " ++ to_string(fibonacci(i)))
    end
end
```

## Language Features

- **Strong static typing** with inference — `Int`, `Float`, `Bool`, `String`, `List<T>`, `Map<K,V>`, `Option<T>`, `Result<T,E>`
- **No null** — use `Option<T>` (`Some(v)` / `None`)
- **No exceptions** — use `Result<T,E>` with `?` propagation operator
- **Pattern matching** — `match`/`case`/`end` with destructuring
- **Structs and Enums** — algebraic data types
- **Traits** — interface-like polymorphism
- **Pipe operator** — `value |> transform`
- **String interpolation** — `"Hello, {name}!"`

## Design Principles

1. **Explicit over implicit** — no hidden behaviour
2. **Consistent patterns** — same shape for every block (`:` + indent + `end`)
3. **Minimal punctuation** — no curly braces, no semicolons
4. **LLM-friendly** — English keywords, no sigils, no ambiguity
5. **Human-readable** — feels like a cleaner Python

## Project Structure

```
clarity/
├── README.md            # This file
├── SPEC.md              # Full language specification
├── LICENSE              # MIT License
├── CONTRIBUTING.md      # How to contribute
├── interpreter.py       # Reference interpreter (Python 3.12+)
└── examples/
    ├── fibonacci.cl     # Recursive fibonacci
    ├── shapes.cl        # Structs, enums, pattern matching
    └── error_handling.cl # Result, Option, ? operator
```

## Documentation

- **[SPEC.md](SPEC.md)** — Complete language specification with all syntax, types, and semantics
- **[CONTRIBUTING.md](CONTRIBUTING.md)** — How to contribute to the language

## Roadmap

- [ ] Standard library (I/O, file system, networking)
- [ ] VS Code syntax highlighting extension
- [ ] Tree-sitter grammar
- [ ] Self-hosted compiler (Clarity → Clarity)
- [ ] WASM compilation target
- [ ] LSP (Language Server Protocol) support
- [ ] Package manager

## License

MIT — see [LICENSE](LICENSE)
