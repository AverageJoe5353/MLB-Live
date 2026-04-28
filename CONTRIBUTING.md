# Contributing

Thanks for taking a look at MLB Live TUI.

## Development Setup

This project currently uses only the Python standard library.

```bash
python3 mlblive.py
```

## Checks

Run these before opening a pull request:

```bash
python3 -m compileall mlblive.py mlblive_app
python3 -m unittest
```

The tests avoid live network calls. If you change MLB Stats API parsing, add or
update fixture-style payloads in the tests instead of calling the public API.

## Pull Requests

- Keep changes focused on one feature or fix.
- Include a short explanation of user-visible behavior changes.
- Add tests for parser, formatter, or navigation logic when practical.
- Mention terminal size assumptions for UI changes.
