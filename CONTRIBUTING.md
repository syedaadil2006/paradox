# Contributing

1. Keep the core standard-library only; optional tools must degrade gracefully.
2. Every new rule or capability needs a positive test on `examples/buggy_shop` and a false-positive check on `examples/clean_lib`.
3. Label findings honestly: `verified` only when reproduced or certain.
4. Run `python -m pytest tests` before opening a PR.
