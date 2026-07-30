# Security Policy

## Scope

TriDossier is a **local** desktop tool. It indexes files on your machine and optionally calls a local Ollama endpoint.

## Reporting

If you discover a security issue, please open a private GitHub security advisory (or contact the maintainer) before public disclosure.

## Notes

- Do not point `watch_roots` at sensitive system directories unless you intend to index them.
- Keep Ollama bound to localhost (`127.0.0.1`) unless you knowingly expose it.
- Config and SQLite DB may contain file paths and extracted text; treat them as private data.
