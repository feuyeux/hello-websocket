# Integration Tests

Cross-language interoperability checks run against the Docker images built from
[`docker/Dockerfile.<lang>`](../docker/Dockerfile.java).

## Interop Matrix

[`test-interop.sh`](test-interop.sh) runs every selected client image against
every selected server image. Each client must log both the HELLO/BONJOUR
handshake and a PING/PONG round-trip; a client that stays connected until the
imposed timeout is expected and is still classified from its logs.

```bash
cd docker
./build_image.sh --all
cd ../integration-tests
./test-interop.sh --servers java,go --clients python,nodejs
```

Defaults run all 12 servers × 12 clients (144 combinations) and write
`interop-results.json`. Useful options:

| Option | Purpose |
|---|---|
| `-s, --servers cpp,java,...` | Restrict the server matrix |
| `-c, --clients python,ts,...` | Restrict the client matrix |
| `-t, --timeout SECONDS` | Per-client timeout (default 10) |
| `-o, --output FILE` | JSON results destination |

The CI workflow
[`.github/workflows/ws-integration-tests.yml`](../.github/workflows/ws-integration-tests.yml)
builds all images, runs `docker/smoke_test_all.sh --interop`, and uploads the
logs and result JSON.

`IMAGE_TAG` overrides the image tag (default `1.0.0`). `WS_PORT` overrides the
server port (default `9898`).
