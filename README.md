# CoralGPT — Blood inference server

The CoralGPT chat/inference server, rewritten in [Blood](https://github.com/anomalyco/blood). Serves the Minecraft-chat-style model (`AfkaraLP/CoralGPT-Supra-50M-merge-70`) over an SSE chat-stream endpoint and ships the web frontend directly from the binary.

The old Python/uvicorn implementation (`main.py`) has been removed; this Blood server replaces it (see `inference/main.py` history for the original).

## Layout

- `package.blood` — Blood package manifest (deps: `http`, `regex`)
- `server.blood` — HTTP server, routes (`GET /`, `POST /chat-stream`)
- `model.blood` — safetensors loading + forward pass
- `tokenizer.blood` — tokenizer
- `chat.blood` — prompt building / message rendering
- `stream.blood` — SSE streaming
- `bench.blood` — standalone throughput benchmark (`coralgpt.bench.main`)
- `frontend/`, `assets/` — web UI served by the binary

## Build & run

```sh
blood pkg lock
blood build coralgpt.main --release   # produces ./coralgpt
./coralgpt                            # listens on 127.0.0.1:8111
```

Deployed on protogen as `coralgpt.service` (drop-in `90-blood.conf` points ExecStart at the built binary); public via Caddy at `coralgpt.afkara.dev`.

Model weights (`model.f16.safetensors`, ~99MB) are not in the repo — they live in the HF cache and on the server.

## Bench

```sh
blood build coralgpt.bench.main --release -o ./bench
./bench
```

Reference numbers (protogen, release, 64 tokens, temp 0.8): prefill ~293ms, decode ~46.5 tok/s (blood 0.0.26; unchanged vs 0.0.24, model load ~30% faster warm).
