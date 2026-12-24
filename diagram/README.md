# Diagrams

| File | Purpose |
|---|---|
| [`hello-websocket.svg`](hello-websocket.svg) | Architecture overview: frame envelope, message registry, client/transport/server, shared contract, language logos, six message flows, and engineering automation |
| [`protocol-sequence.svg`](protocol-sequence.svg) | One complete session timeline with timing, notes, and the 60 s timeout |

Both diagrams use the same visual language as
[`hello-grpc`'s architecture diagram](https://github.com/feuyeux/hello-grpc/blob/main/doc/diagram/hello-grpc.svg):
white canvas, colour-coded modules, language/platform logo wall, and orange
message-flow panels.

## Regenerate

```bash
python diagram/generate_diagrams.py
```

The generator is deterministic and embeds the PNG logos from `diagram/logos/`
as base64 images, so each SVG is self-contained. The logo files were extracted
from `hello-grpc/doc/diagram/program_language_logo.zip` and
`operation_system_logo.zip`; they remain the trademarks of their respective
owners.

When the protocol changes, update both the generator and the generated SVGs.
