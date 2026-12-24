#!/usr/bin/env python3
"""Generate the two README SVG diagrams.

The visual language mirrors hello-grpc's architecture diagram: a light canvas,
colour-coded frames, the language/platform logo wall, and orange message-flow
panels. Logos live in ``diagram/logos`` and are embedded into the SVG as base64
PNG data so each SVG is self-contained.

Usage:
    python diagram/generate_diagrams.py
"""

from __future__ import annotations

import base64
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOGOS = ROOT / "logos"

INK = "#1a1a1a"
MUTED = "#5b6570"
BLUE = "#1f6fb2"
BLUE_FILL = "#eaf3fb"
ORANGE = "#b26a00"
ORANGE_FILL = "#fff4e2"
GREEN = "#2e7d32"
GREEN_FILL = "#edf7ee"
PURPLE = "#6a3fa0"
PURPLE_FILL = "#f3eefb"
CYAN = "#0e7c86"
CYAN_FILL = "#e8f7f8"
RED = "#b03a2e"
RED_FILL = "#fdecea"
GRAY = "#455a64"
GRAY_FILL = "#eef2f4"
GOLD = "#d79b00"

FONT = "Arial, Helvetica, sans-serif"
MONO = "'Courier New', Courier, monospace"

FLOW_COLORS = {
    "handshake": (BLUE, BLUE_FILL),
    "echo": (ORANGE, ORANGE_FILL),
    "kiss": (GREEN, GREEN_FILL),
    "heartbeat": (PURPLE, PURPLE_FILL),
    "time": (CYAN, CYAN_FILL),
    "random": (RED, RED_FILL),
    "disconnect": (GRAY, GRAY_FILL),
    "error": ("#37474f", "#eceff1"),
    "connect": (GRAY, GRAY_FILL),
}


def esc(value: object) -> str:
    return html.escape(str(value), quote=False)


def text(
    x: float,
    y: float,
    value: str,
    size: float = 13,
    fill: str = INK,
    weight: str = "normal",
    anchor: str = "start",
    mono: bool = False,
    opacity: float | None = None,
) -> str:
    family = MONO if mono else FONT
    extra = f' opacity="{opacity}"' if opacity is not None else ""
    return (
        f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
        f'fill="{fill}" font-weight="{weight}" text-anchor="{anchor}"{extra}>'
        f"{esc(value)}</text>"
    )


def rect(
    x: float,
    y: float,
    w: float,
    h: float,
    fill: str = "#ffffff",
    stroke: str = "none",
    sw: float = 1.2,
    rx: float = 0,
    dash: str | None = None,
    opacity: float | None = None,
) -> str:
    extra = ""
    if dash:
        extra += f' stroke-dasharray="{dash}"'
    if opacity is not None:
        extra += f' opacity="{opacity}"'
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{extra}/>'
    )


def line(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    stroke: str = INK,
    sw: float = 1.4,
    dash: str | None = None,
) -> str:
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{stroke}" stroke-width="{sw}"{extra}/>'
    )


def marker(mid: str, color: str) -> str:
    return (
        f'<marker id="{mid}" viewBox="0 0 8 8" refX="7.2" refY="4" '
        f'markerWidth="7" markerHeight="7" orient="auto">'
        f'<path d="M0,0 L8,4 L0,8 z" fill="{color}"/></marker>'
    )


def arrow(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: str = "#333333",
    mid: str = "arrow_dark",
    sw: float = 1.6,
    dash: str | None = None,
) -> str:
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
        f'stroke-width="{sw}" marker-end="url(#{mid})"{extra}/>'
    )


def chip(
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    stroke: str,
    fill: str,
    size: float = 12,
    mono: bool = False,
    rx: float = 4,
    text_fill: str = INK,
    weight: str = "600",
) -> str:
    baseline = y + h / 2 + size * 0.36
    return "\n".join(
        [
            rect(x, y, w, h, fill=fill, stroke=stroke, sw=1.15, rx=rx),
            text(
                x + w / 2,
                baseline,
                label,
                size=size,
                fill=text_fill,
                weight=weight,
                anchor="middle",
                mono=mono,
            ),
        ]
    )


_LOGO_CACHE: dict[str, str] = {}


def logo(key: str, x: float, y: float, size: float) -> str:
    if key not in _LOGO_CACHE:
        payload = base64.b64encode((LOGOS / f"{key}.png").read_bytes()).decode("ascii")
        _LOGO_CACHE[key] = f"data:image/png;base64,{payload}"
    return (
        f'<image x="{x}" y="{y}" width="{size}" height="{size}" '
        f'preserveAspectRatio="xMidYMid meet" xlink:href="{_LOGO_CACHE[key]}"/>'
    )


def wrap(page: str, width: float, height: float, title: str, desc: str) -> str:
    return "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            (
                f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            ),
            f"<title>{esc(title)}</title>",
            f"<desc>{esc(desc)}</desc>",
            page,
            "</svg>",
            "",
        ]
    )


def common_defs() -> str:
    colors = {
        "arrow_dark": "#333333",
        "arrow_blue": BLUE,
        "arrow_orange": GOLD,
        "arrow_green": GREEN,
        "arrow_purple": PURPLE,
        "arrow_cyan": CYAN,
        "arrow_red": RED,
        "arrow_gray": GRAY,
    }
    parts = ["<defs>"]
    parts += [marker(mid, color) for mid, color in colors.items()]
    parts.append(
        '<pattern id="hatch_orange" width="10" height="10" patternUnits="userSpaceOnUse" '
        'patternTransform="rotate(45)"><rect width="10" height="10" fill="#fffaf2"/>'
        '<line x1="0" y1="0" x2="0" y2="10" stroke="#f5e1c0" stroke-width="2"/></pattern>'
    )
    parts.append(
        '<pattern id="hatch_green" width="10" height="10" patternUnits="userSpaceOnUse" '
        'patternTransform="rotate(45)"><rect width="10" height="10" fill="#fbfefb"/>'
        '<line x1="0" y1="0" x2="0" y2="10" stroke="#d9ecd9" stroke-width="2"/></pattern>'
    )
    parts.append(
        '<filter id="soft_shadow" x="-10%" y="-10%" width="120%" height="130%">'
        '<feDropShadow dx="0" dy="2" stdDeviation="2.5" flood-color="#000000" '
        'flood-opacity="0.12"/></filter>'
    )
    parts.append("</defs>")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Architecture diagram (1993 x 1119, matching hello-grpc's aspect ratio)
# ---------------------------------------------------------------------------


def build_architecture() -> str:
    W, H = 1993, 1119
    out: list[str] = [common_defs()]
    out.append(rect(0, 0, W, H, fill="#ffffff"))
    out.append(rect(0.75, 0.75, W - 1.5, H - 1.5, fill="none", stroke="#222222", sw=1.5))

    # Header ---------------------------------------------------------------
    out.append(text(30, 56, "Hello WebSocket", size=34, fill="#c9302c", weight="bold", mono=True))
    out.append(
        text(
            520,
            43,
            "https://github.com/feuyeux/hello-websocket",
            size=19,
            fill="#d81b60",
            mono=True,
        )
    )
    out.append(
        text(
            522,
            67,
            "12 languages · one binary protocol · 12 × 12 interoperability",
            size=13.5,
            fill="#555555",
        )
    )
    out.append(rect(1606, 20, 176, 46, fill=ORANGE_FILL, stroke=GOLD, sw=1.4, rx=8))
    out.append(text(1694, 49, "ws://<host>:9898/ws", size=12, fill=ORANGE, anchor="middle", mono=True, weight="bold"))
    out.append(rect(1794, 20, 171, 46, fill="#0f172a", stroke="#0f172a", sw=1.2, rx=8))
    out.append(text(1879.5, 40, "RFC 6455", size=15, fill="#ffffff", anchor="middle", mono=True, weight="bold"))
    out.append(text(1879.5, 56, "WebSocket Protocol", size=10, fill="#cbd5e1", anchor="middle"))

    # Frame envelope panel -------------------------------------------------
    out.append(rect(24, 84, 416, 244, fill="#fbfdff", stroke="#6b9dc2", sw=1.3, rx=6))
    out.append(text(40, 110, "FRAME ENVELOPE", size=14.5, fill=BLUE, weight="bold"))
    out.append(text(40, 127, "one message per binary WebSocket frame", size=11.5, fill=MUTED))
    segs = [
        ("MAGIC", "0x48", 44, "#eaf3fb"),
        ("VER", "0x01", 50, "#eaf3fb"),
        ("TYPE", "u8", 56, "#fff4e2"),
        ("FLAGS", "0x00", 48, "#fff4e2"),
        ("LEN", "u32 BE", 92, "#eaf3fb"),
        ("PAYLOAD", "N bytes", 94, "#edf7ee"),
    ]
    sx = 40
    for name, value, w, fill in segs:
        out.append(rect(sx, 142, w, 62, fill=fill, stroke="#4f86b0", sw=1.1))
        out.append(text(sx + w / 2, 159, name, size=9.5, fill="#49606f", anchor="middle", weight="600"))
        out.append(text(sx + w / 2, 185, value, size=13, fill=INK, anchor="middle", mono=True, weight="bold"))
        sx += w
    out.append(rect(40, 142, 384, 62, fill="none", stroke="#4f86b0", sw=1.3, rx=3))
    out.append(line(40, 220, 424, 220, stroke="#dbe7f1", sw=1))
    out.append(
        text(
            40,
            241,
            "8-byte header + N-byte payload · big-endian · UTF-8 strings · max 1 MiB",
            size=11,
            fill="#333333",
        )
    )
    out.append(
        text(
            40,
            266,
            'Worked example · HELLO(client_language="Go") → 14 bytes',
            size=11.5,
            fill=BLUE,
            weight="bold",
        )
    )
    out.append(
        text(
            40,
            288,
            "48 01 01 00 00 00 00 06 | 00 00 00 02 47 6F",
            size=13.5,
            fill=INK,
            mono=True,
        )
    )

    # Message registry panel ----------------------------------------------
    out.append(rect(452, 84, 990, 244, fill="#ffffff", stroke="#9a9a9a", sw=1.2, rx=6))
    out.append(text(468, 110, "MESSAGE TYPE REGISTRY", size=14.5, fill=INK, weight="bold"))
    out.append(text(1424, 110, "PROTOCOL.md §2.4 · 13 types", size=11, fill="#777777", anchor="end"))
    types = [
        # code, name, direction, flow
        ("0x01", "HELLO", "C → S", "handshake"),
        ("0x02", "BONJOUR", "S → C", "handshake"),
        ("0x03", "ECHO_REQUEST", "C → S", "echo"),
        ("0x04", "ECHO_RESPONSE", "S → C", "echo"),
        ("0x05", "KISS_REQUEST", "S → C", "kiss"),
        ("0x06", "KISS_RESPONSE", "C → S", "kiss"),
        ("0x07", "PING", "S → C", "heartbeat"),
        ("0x08", "PONG", "C → S", "heartbeat"),
        ("0x09", "TIME_NOTIFICATION", "S → C", "time"),
        ("0x0A", "RANDOM_NUMBER", "C → S", "random"),
        ("0x0B", "HASH_RESPONSE", "S → C", "random"),
        ("0x0C", "DISCONNECT", "C → S", "disconnect"),
        ("0x7F", "ERROR", "both", "error"),
    ]
    for i, (code, name, direction, flow) in enumerate(types):
        col = 0 if i < 7 else 1
        row = i if i < 7 else i - 7
        x = 466 if col == 0 else 946
        y = 122 + row * 26
        color, fill = FLOW_COLORS[flow]
        out.append(rect(x, y, 474, 22, fill=fill, stroke=color, sw=0.9, rx=4))
        out.append(text(x + 10, y + 15, code, size=11.5, fill=color, weight="bold", mono=True))
        out.append(text(x + 64, y + 15, name, size=12, fill=INK, weight="bold", mono=True))
        out.append(text(x + 464, y + 15, direction, size=11, fill="#4a5560", anchor="end", mono=True))
    out.append(
        text(
            946,
            313,
            "C → S: client to server   ·   S → C: server to client",
            size=10.5,
            fill="#777777",
        )
    )

    # At a glance panel ----------------------------------------------------
    out.append(rect(1452, 84, 517, 244, fill="#ffffff", stroke="#9a9a9a", sw=1.2, rx=6))
    out.append(text(1468, 110, "AT A GLANCE", size=14.5, fill=INK, weight="bold"))
    tiles = [
        (1466, 122, BLUE, BLUE_FILL, "12", "languages", "server + client each"),
        (1714, 122, ORANGE, ORANGE_FILL, "13", "message types", "typed · directional"),
        (1466, 200, GREEN, GREEN_FILL, "144", "interop pairs", "12 servers × 12 clients"),
        (1714, 200, PURPLE, PURPLE_FILL, "1 MiB", "frame limit", "8-byte header"),
    ]
    for x, y, color, fill, big, label, sub in tiles:
        label_x = x + (114 if big == "1 MiB" else 100)
        out.append(rect(x, y, 236, 70, fill=fill, stroke=color, sw=1.1, rx=6))
        out.append(text(x + 14, y + 46, big, size=28, fill=color, weight="bold", mono=True))
        out.append(text(label_x, y + 33, label, size=13, fill=INK, weight="bold"))
        out.append(text(label_x, y + 52, sub, size=10.2, fill=MUTED))
    out.append(text(1470, 293, "ws://<host>:9898/ws", size=12.5, fill=BLUE, weight="bold", mono=True))
    out.append(text(1950, 293, "default endpoint", size=10.5, fill="#777777", anchor="end"))
    out.append(text(1470, 313, "TLS / authentication intentionally out of scope", size=10.5, fill="#777777"))

    # Client / transport / server band ------------------------------------
    out.append(rect(20, 350, 352, 192, fill="url(#hatch_orange)", stroke=GOLD, sw=1.5, rx=2))
    out.append(text(36, 378, "Client", size=19, fill=INK, weight="bold"))
    out.append(text(36, 394, "any of 12 languages", size=10.5, fill=MUTED))
    client_chips = ["Handshake", "Echo", "Locale", "Heartbeat", "Random → Hash", "Time / Logs"]
    for i, label in enumerate(client_chips):
        cx = 32 + (i % 2) * 160
        cy = 408 + (i // 2) * 38
        out.append(chip(cx, cy, 156, 30, label, GOLD, "#ffffff", size=12.5, mono=False))
    out.append(arrow(374, 450, 405, 450, color="#333333", mid="arrow_dark", sw=1.8))

    out.append(rect(408, 380, 318, 128, fill="#eef7fd", stroke=BLUE, sw=1.4, rx=6))
    out.append(text(567, 404, "WebSocket transport", size=14, fill=BLUE, weight="bold", anchor="middle"))
    out.append(text(567, 428, "RFC 6455 · HTTP Upgrade → 101", size=11.5, fill=INK, anchor="middle", mono=True))
    out.append(text(567, 450, "ws://<host>:9898/ws", size=12.5, fill="#1f4f82", weight="bold", anchor="middle", mono=True))
    out.append(text(567, 470, "WS_SERVER · WS_PORT · WS_PATH", size=10.5, fill=MUTED, anchor="middle", mono=True))
    out.append(text(567, 490, "binary: one protocol frame per message", size=10.5, fill="#333333", anchor="middle"))

    out.append(arrow(730, 450, 784, 450, color="#333333", mid="arrow_dark", sw=1.8))
    out.append(text(758, 441, "frames", size=10.5, fill=MUTED, anchor="middle"))

    out.append(rect(788, 350, 800, 192, fill="url(#hatch_green)", stroke=GREEN, sw=1.5, rx=2))
    out.append(text(804, 378, "Server", size=19, fill=INK, weight="bold"))
    out.append(text(804, 394, "sessions · dispatch · background broadcasts", size=10.5, fill=MUTED))
    server_chips = [
        "HELLO → BONJOUR",
        "ECHO_REQUEST → RESPONSE",
        "KISS_REQUEST → client",
        "PING every 1 s",
        "TIME every 5 s",
        "RANDOM → HASH_RESPONSE",
        "DISCONNECT",
        "ERROR 0x7F",
    ]
    for i, label in enumerate(server_chips):
        cx = 800 + (i % 4) * 195
        cy = 408 + (i // 4) * 40
        out.append(chip(cx, cy, 183, 32, label, "#5a9a60", "#ffffff", size=10.8, mono=True))
    out.append(
        text(
            804,
            514,
            "60 s session timeout without PONG · unknown type → ERROR(0x02), continue · malformed frame → close",
            size=10.8,
            fill="#4a5560",
        )
    )

    # Engineering / scale panel -------------------------------------------
    out.append(rect(1598, 350, 371, 192, fill="#fbfbfb", stroke="#9e9e9e", sw=1.2, rx=2))
    out.append(text(1614, 378, "Engineering", size=17, fill=INK, weight="bold"))
    out.append(text(1614, 394, "same playbook as hello-grpc", size=10.5, fill=MUTED))
    eng = [
        (1612, 406, "Build", GREEN, GREEN_FILL),
        (1788, 406, "Docker", BLUE, BLUE_FILL),
        (1612, 442, "Codec tests", GREEN, GREEN_FILL),
        (1788, 442, "Compose", BLUE, BLUE_FILL),
        (1612, 478, "Docker / CI", GREEN, GREEN_FILL),
        (1788, 478, "12 × 12 interop", BLUE, BLUE_FILL),
    ]
    for x, y, label, color, fill in eng:
        out.append(chip(x, y, 162, 28, label, color, fill, size=10.5, mono=False, text_fill=color))
    out.append(text(1612, 528, "formatters · OSV · auto-rebase · auto-merge", size=10.2, fill=MUTED))

    # PROTOCOL.md contract panel ------------------------------------------
    out.append(rect(20, 558, 846, 322, fill="#ffffff", stroke="#6b9dc2", sw=1.3, rx=2))
    out.append(text(36, 584, "PROTOCOL.md — the shared contract", size=16.5, fill=BLUE, weight="bold"))
    out.append(text(850, 584, "one wire format · 12 codecs", size=10.5, fill="#777777", anchor="end"))

    details = [
        ("Frame", ["8-byte header + payload", "MAGIC 0x48 · VERSION 0x01", "max frame 1 MiB"]),
        ("Primitives", ["big-endian u/i, length-prefixed", "UTF-8 strings, kv maps, arrays", "bounds checked before allocation"]),
        ("Dispatch", ["13 message types", "ERROR 0x7F both directions", "unknown type → ERROR, continue"]),
        ("Vectors", ["tests/protocol-vectors.json", "worked example · integer limits", "malformed-frame coverage"]),
    ]
    for i, (title, lines) in enumerate(details):
        y = 594 + i * 62
        out.append(rect(34, y, 178, 56, fill="#f7fbfe", stroke="#a9c6dd", sw=1.0, rx=4))
        out.append(text(44, y + 16, title, size=12, fill=BLUE, weight="bold"))
        out.append(text(44, y + 31, lines[0], size=9.8, fill="#333333"))
        out.append(text(44, y + 42, lines[1], size=9.8, fill="#333333"))
        out.append(text(44, y + 53, lines[2], size=9.8, fill="#333333"))

    out.append(text(236, 598, "CROSS-LANGUAGES", size=11.5, fill="#4a5560", weight="bold"))
    lang_grid = [
        ("cpp", "C++"), ("csharp", "C#"), ("dart", "Dart"),
        ("go", "Go"), ("java", "Java"), ("kotlin", "Kotlin"),
        ("nodejs", "Node.js"), ("php", "PHP"), ("python", "Python"),
        ("rust", "Rust"), ("swift", "Swift"), ("ts", "TypeScript"),
    ]
    for i, (key, label) in enumerate(lang_grid):
        col = i % 6
        row = i // 6
        cx = 236 + col * 103 + 51
        top = 606 + row * 72
        out.append(logo(key, cx - 23, top, 46))
        out.append(text(cx, top + 60, label, size=11, fill=INK, weight="600", anchor="middle"))

    out.append(rect(236, 752, 606, 64, fill="#f3eefb", stroke="#b39ddb", sw=1.0, rx=4))
    out.append(text(248, 769, "COMMON CODEC", size=10.5, fill=PURPLE, weight="bold"))
    out.append(
        text(
            248,
            786,
            "common/ : frame header + all payload types + dispatch · one module per language",
            size=10.2,
            fill="#333333",
        )
    )
    out.append(
        text(
            248,
            802,
            "language-native tests use the same vectors: round-trips, malformed frames, multilingual UTF-8",
            size=10.2,
            fill="#333333",
        )
    )
    out.append(
        text(
            36,
            860,
            "Canonical contract: PROTOCOL.md · shared vectors: tests/protocol-vectors.json · reference peer: tests/reference_client.py",
            size=10.2,
            fill="#555555",
        )
    )

    # Cross-platforms strip ------------------------------------------------
    out.append(rect(20, 888, 846, 80, fill="#fafafa", stroke="#b0b0b0", sw=1.1, rx=2))
    out.append(text(36, 912, "Cross-Platforms", size=12.5, fill=INK, weight="bold"))
    out.append(text(36, 928, "same behaviours on every OS", size=10.2, fill=MUTED))
    out.append(logo("apple", 250, 902, 44))
    out.append(text(300, 931, "macOS", size=12, fill=INK, weight="600"))
    out.append(logo("windows", 398, 902, 44))
    out.append(text(448, 931, "Windows", size=12, fill=INK, weight="600"))
    out.append(logo("linux", 558, 902, 44))
    out.append(text(608, 931, "Linux", size=12, fill=INK, weight="600"))
    out.append(text(850, 931, "plain ws:// · no TLS/auth by design", size=10.2, fill="#777777", anchor="end"))

    # Engineering strip ----------------------------------------------------
    out.append(rect(20, 976, 846, 128, fill="#fafafa", stroke="#b0b0b0", sw=1.1, rx=2))
    out.append(text(36, 1000, "ENGINEERING", size=12.5, fill=INK, weight="bold"))
    out.append(text(850, 1000, "one protocol · 12 codecs · 24 Docker images · 1 CI pipeline", size=9.8, fill="#777777", anchor="end"))
    eng_chips = [
        ("12 language CI", GREEN, GREEN_FILL),
        ("Code quality", BLUE, BLUE_FILL),
        ("Docker + Compose", ORANGE, ORANGE_FILL),
        ("12 × 12 interop", PURPLE, PURPLE_FILL),
        ("Auto-rebase", GREEN, GREEN_FILL),
        ("Auto-merge", BLUE, BLUE_FILL),
        ("Version pin check", ORANGE, ORANGE_FILL),
        ("Scheduled builds", PURPLE, PURPLE_FILL),
    ]
    for i, (label, color, fill) in enumerate(eng_chips):
        cx = 34 + (i % 4) * 200
        cy = 1012 + (i // 4) * 38
        out.append(chip(cx, cy, 188, 30, label, color, fill, size=11.5, mono=False, text_fill=color))

    # Six flow panels ------------------------------------------------------
    panels = [
        {
            "title": "Handshake — HELLO / BONJOUR",
            "messages": [
                ("C", "HELLO(client_language)", BLUE),
                ("S", "BONJOUR(server_language)", BLUE),
            ],
            "note": "HTTP Upgrade → 101 · session+ [userId]",
        },
        {
            "title": "Echo — ECHO_REQUEST / ECHO_RESPONSE",
            "messages": [
                ("C", "ECHO_REQUEST(id, meta, data)", ORANGE),
                ("S", "ECHO_RESPONSE(status, results[])", ORANGE),
            ],
            "note": "status 200 · results[].kv",
        },
        {
            "title": "Heartbeat — 1 s PING / PONG",
            "messages": [
                ("S", "PING(timestamp_ms)", PURPLE),
                ("C", "PONG(timestamp_ms)", PURPLE),
            ],
            "note": "60 s without PONG → session removed",
        },
        {
            "title": "Kiss — OS / locale exchange",
            "messages": [
                ("S", "KISS_REQUEST(os info)", GREEN),
                ("C", "KISS_RESPONSE(locale)", GREEN),
            ],
            "note": "language · encoding · time_zone",
        },
        {
            "title": "Time notification — every 5 s",
            "messages": [
                ("S", "TIME_NOTIFICATION(timestamp_ms, iso8601)", CYAN),
            ],
            "note": "server push · client logs",
        },
        {
            "title": "Random → Hash — every 5 s",
            "messages": [
                ("C", "RANDOM_NUMBER(id, number)", RED),
                ("S", "HASH_RESPONSE(id, hash_hex)", RED),
            ],
            "note": "sha256(decimal number) → first 10 hex chars",
        },
    ]
    panel_positions = [(878, 558), (1431, 558), (878, 743), (1431, 743), (878, 928), (1431, 928)]
    for (px, py), panel in zip(panel_positions, panels):
        pw, ph = 542, 176
        out.append(rect(px, py, pw, ph, fill="#ffffff", stroke=GOLD, sw=1.5))
        out.append(text(px + pw / 2, py + 24, panel["title"], size=15.5, fill=ORANGE, weight="bold", anchor="middle"))
        left_box_x = px + 22
        right_box_x = px + pw - 74
        out.append(rect(left_box_x, py + 44, 52, 102, fill="#ffffff", stroke=GOLD, sw=1.2))
        out.append(rect(right_box_x, py + 44, 52, 102, fill="#ffffff", stroke=GOLD, sw=1.2))
        out.append(text(left_box_x + 26, py + 99, "Client", size=11.2, fill=INK, weight="bold", anchor="middle"))
        out.append(text(right_box_x + 26, py + 99, "Server", size=11.2, fill=INK, weight="bold", anchor="middle"))

        x_left = left_box_x + 55
        x_right = right_box_x - 3
        msgs = panel["messages"]
        if len(msgs) == 2:
            ys = [py + 76, py + 118]
            for (from_side, label, color), yy in zip(msgs, ys):
                if from_side == "C":
                    out.append(arrow(x_left, yy, x_right, yy, color=GOLD, mid="arrow_orange"))
                else:
                    out.append(arrow(x_right, yy, x_left, yy, color=GOLD, mid="arrow_orange"))
                out.append(text(px + pw / 2, yy - 7, label, size=11.2, fill="#333333", anchor="middle", mono=True))
        else:
            yy = py + 96
            from_side, label, color = msgs[0]
            if from_side == "C":
                out.append(arrow(x_left, yy, x_right, yy, color=GOLD, mid="arrow_orange"))
            else:
                out.append(arrow(x_right, yy, x_left, yy, color=GOLD, mid="arrow_orange"))
            out.append(text(px + pw / 2, yy - 8, label, size=11.2, fill="#333333", anchor="middle", mono=True))
        out.append(text(px + pw - 14, py + ph - 9, panel["note"], size=9.8, fill="#6b6b6b", anchor="end"))

    return wrap(
        "\n".join(out),
        W,
        H,
        "Hello WebSocket — Architecture",
        "Architecture of the 12-language hello-websocket repository: frame envelope, "
        "message type registry, client/transport/server architecture, shared PROTOCOL.md "
        "contract, language and platform logos, six message flows, and engineering automation.",
    )


# ---------------------------------------------------------------------------
# Protocol sequence diagram
# ---------------------------------------------------------------------------


def build_sequence() -> str:
    W, H = 1400, 950
    out: list[str] = [common_defs()]
    out.append(rect(0, 0, W, H, fill="#ffffff"))
    out.append(rect(0.75, 0.75, W - 1.5, H - 1.5, fill="none", stroke="#222222", sw=1.5))

    out.append(
        text(40, 58, "Hello WebSocket — Protocol Sequence", size=29, fill="#c9302c", weight="bold", mono=True)
    )
    out.append(
        text(
            40,
            82,
            "Canonical endpoint ws://<host>:9898/ws · one protocol frame per binary WebSocket message · max 1 MiB",
            size=12.5,
            fill=MUTED,
        )
    )

    # Legend ---------------------------------------------------------------
    legend = [
        ("Handshake", BLUE),
        ("Echo", ORANGE),
        ("Heartbeat", PURPLE),
        ("Time", CYAN),
        ("Random/Hash", RED),
        ("Kiss", GREEN),
    ]
    for i, (label, color) in enumerate(legend):
        lx = 960 + (i % 3) * 140
        ly = 40 + (i // 3) * 24
        out.append(rect(lx, ly - 10, 14, 10, fill=color, stroke=color, sw=0.5, rx=2))
        out.append(text(lx + 20, ly, label, size=10.5, fill="#333333"))

    # Lifelines ------------------------------------------------------------
    cx, sx = 250, 1140
    out.append(line(cx, 152, cx, 854, stroke="#a0a7ad", sw=1.3, dash="4 5"))
    out.append(line(sx, 152, sx, 854, stroke="#a0a7ad", sw=1.3, dash="4 5"))
    out.append(rect(cx - 70, 112, 140, 40, fill=BLUE_FILL, stroke=BLUE, sw=1.3, rx=6))
    out.append(text(cx, 138, "Client", size=15, fill=INK, weight="bold", anchor="middle"))
    out.append(rect(sx - 70, 112, 140, 40, fill=BLUE_FILL, stroke=BLUE, sw=1.3, rx=6))
    out.append(text(sx, 138, "Server", size=15, fill=INK, weight="bold", anchor="middle"))

    # Group pills in the left gutter --------------------------------------
    groups = [
        (182, "Connect", "connect"),
        (238, "Handshake", "handshake"),
        (318, "Echo", "echo"),
        (402, "Heartbeat", "heartbeat"),
        (468, "Time push", "time"),
        (534, "Random / Hash", "random"),
        (618, "Kiss", "kiss"),
        (684, "Disconnect", "disconnect"),
    ]
    for y, label, flow in groups:
        color, fill = FLOW_COLORS[flow]
        out.append(chip(30, y, 132, 28, label, color, fill, size=11.2, mono=False, text_fill=color))

    # Messages -------------------------------------------------------------
    # (y, direction, label, flow, timing, note)
    messages = [
        (198, "C", "connect (HTTP Upgrade, userId header)", "connect", None, "101 Switching Protocols · session+[userId]"),
        (240, "C", "HELLO (client_language)", "handshake", None, None),
        (278, "S", "BONJOUR (server_language)", "handshake", None, None),
        (320, "C", "ECHO_REQUEST (id, meta, data)", "echo", None, None),
        (356, "S", "ECHO_RESPONSE (status, results[])", "echo", None, None),
        (404, "S", "PING (timestamp_ms)", "heartbeat", "every 1 s", None),
        (440, "C", "PONG (timestamp_ms)", "heartbeat", "echoes timestamp", None),
        (486, "S", "TIME_NOTIFICATION (timestamp_ms, iso8601)", "time", "every 5 s", None),
        (536, "C", "RANDOM_NUMBER (id, number)", "random", "every 5 s", None),
        (572, "S", "HASH_RESPONSE (id, hash_hex)", "random", None, None),
        (620, "S", "KISS_REQUEST (OS info)", "kiss", "every 5 s", None),
        (656, "C", "KISS_RESPONSE (locale)", "kiss", None, None),
        (704, "C", "DISCONNECT (reason)", "disconnect", None, "session- [userId]"),
    ]
    marker_by_flow = {
        "connect": "arrow_gray",
        "handshake": "arrow_blue",
        "echo": "arrow_orange",
        "heartbeat": "arrow_purple",
        "time": "arrow_cyan",
        "random": "arrow_red",
        "kiss": "arrow_green",
        "disconnect": "arrow_gray",
    }
    for y, direction, label, flow, timing, note in messages:
        color, _ = FLOW_COLORS[flow]
        mid = marker_by_flow[flow]
        if direction == "C":
            out.append(arrow(cx + 4, y, sx - 4, y, color=color, mid=mid, sw=1.8))
        else:
            out.append(arrow(sx - 4, y, cx + 4, y, color=color, mid=mid, sw=1.8))
        # Label above the line, centered between the two lifelines.
        base = text(700, y - 8, label, size=13, fill=INK, weight="bold", anchor="middle", mono=True)
        if timing:
            base = base.removesuffix("</text>") + (
                f'<tspan fill="{MUTED}" font-weight="normal" font-size="11">   ·   {esc(timing)}</tspan></text>'
            )
        out.append(base)
        if note:
            out.append(text(sx + 14, y - 8, note, size=10.2, fill="#6b6b6b"))

    # Timeout callout ------------------------------------------------------
    out.append(rect(380, 748, 680, 66, fill=ORANGE_FILL, stroke=GOLD, sw=1.3, rx=8))
    out.append(text(720, 770, "SESSION TIMEOUT", size=12, fill=ORANGE, weight="bold", anchor="middle"))
    out.append(
        text(
            720,
            792,
            "60 s without PONG → server removes the session and closes the connection",
            size=11.5,
            fill="#333333",
            anchor="middle",
        )
    )

    out.append(
        text(
            700,
            904,
            "Every payload is length-prefixed and big-endian · unsupported type → ERROR(0x02), session continues · "
            "bad magic/version → close",
            size=10.8,
            fill="#555555",
            anchor="middle",
        )
    )

    return wrap(
        "\n".join(out),
        W,
        H,
        "Hello WebSocket — Protocol Sequence",
        "Sequence of one hello-websocket session: connect, HELLO/BONJOUR, echo, heartbeat, "
        "time notification, random number hashing, kiss/locale exchange, disconnect, and timeout.",
    )


def main() -> None:
    (ROOT / "hello-websocket.svg").write_text(build_architecture(), encoding="utf-8", newline="\n")
    (ROOT / "protocol-sequence.svg").write_text(build_sequence(), encoding="utf-8", newline="\n")
    print(f"wrote {ROOT / 'hello-websocket.svg'}")
    print(f"wrote {ROOT / 'protocol-sequence.svg'}")


if __name__ == "__main__":
    main()
