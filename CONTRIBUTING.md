# Contributing to Clarity

Thanks for your interest! Clarity is a young language and contributions are welcome.

## Ways to Contribute

### Language Design
- Open an issue to propose syntax changes or new features
- Include rationale: how does this make the language better for LLMs? For humans?

### Interpreter
- Bug fixes and performance improvements
- Add missing standard library functions
- Write more test programs in `examples/`

### Tooling
- Syntax highlighting (VS Code, Vim, Neovim, Emacs)
- Tree-sitter grammar
- LSP implementation

### Documentation
- Improve the spec
- Write tutorials
- Add more examples

## Development Setup

```bash
git clone https://github.com/theeteeshrimp/clarity.git
cd clarity
python3 interpreter.py examples/fibonacci.cl
```

## Code Style

- Python interpreter: PEP 8, type hints where practical
- Clarity code: 4-space indentation, no trailing whitespace

## Submitting Changes

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-change`)
3. Commit with clear messages
4. Open a Pull Request

## Code of Conduct

Be respectful. Disagreement over syntax is fine, personal attacks are not.
