# Apple `container` on macOS

The image scripts can use Apple's open-source `container` runtime on macOS 26+
with Apple silicon. This document describes the supported runtime selection and
the one-time host DNS setup.

## Runtime Selection

| Host | Default runtime |
|---|---|
| macOS, Apple silicon, `container` installed | `container` |
| Everything else, or `container` not installed | Docker |

Override the choice explicitly:

```sh
WS_CONTAINER_RUNTIME=container ./run_container.sh --language java --component server
WS_CONTAINER_RUNTIME=docker ./run_container.sh --language java --component server
```

The selection is implemented in [`container_runtime.sh`](container_runtime.sh) and is
used by `build_image.sh`, `run_container.sh`, `push_image.sh`, and
`smoke_test_all.sh`.

## Host Access Domain

A server container publishes port `9898` on the macOS host. Client containers
run in a lightweight VM, so they cannot use `localhost` to reach the published
port. Create the host-access DNS entry once:

```sh
sudo container system dns create host.container.internal --localhost 203.0.113.113
```

The run and smoke scripts check for this entry and use `host.container.internal`.
Docker hosts continue to use `host.docker.internal` and need no host DNS setup.

## Build and Run

```sh
# Terminal 1: server
./run_container.sh --language java --component server

# Terminal 2: client
./run_container.sh --language go --component client
```

`build_image.sh` starts the Apple `container` builder automatically when needed.
For build failures, private registries, or complex BuildKit configurations, use
Docker explicitly.

## Limitations

- `docker-compose.yml` and the per-language compose files are Docker-only because
  Apple `container` has no Compose-compatible interface.
- `integration-tests/test-interop.sh` currently runs through Docker. The
  `smoke_test_all.sh --interop` matrix therefore also requires Docker.
- Linux/arm64 image manifests must be available for the images being used.
  Otherwise fall back to Docker.
