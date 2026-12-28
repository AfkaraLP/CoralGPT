# CoralGPT Blood port

Port of `~/CoralGPT/inference` (FastAPI + HF transformers) to Blood.
This is a Blood package (`package.blood` + `.blood` files). Run `blood guide` for
syntax/laws, `blood guide std` for typed stdlib signatures. Run `blood check` and
`blood test` after edits (both auto-sync disk).

Model: `AfkaraLP/CoralGPT-Supra-50M-merge-70` — tiny Llama, f32 safetensors.
Local snapshot:
`~/.cache/huggingface/hub/models--AfkaraLP--CoralGPT-Supra-50M-merge-70/snapshots/3c3c1178bbad3cfeb610fd7fa9dd330ae767f9fe/`

Config constants (from config.json):
- layers=12, hidden=512, heads=8, kv_heads=4, head_dim=64, intermediate=1408
- vocab=32000, rope_theta=10000.0, rms_norm_eps=1e-6, tied embeddings
- eos=2, bos=0, pad=1, unk=3

Tokenizer: ByteLevel BPE (tokenizer.json), NO BOS added, no normalizer.
Ground truth: `"[Kai]: hi there"` -> `[63, 47, 2321, 65, 30, 300, 77, 639]`.

File ownership (do not edit files you don't own):
- tokenizer.blood / tokenizer_tests.blood
- model.blood / model_tests.blood
- chat.blood / chat_tests.blood — prompt build, chat-line parse, repetition check, HTML render
- server.blood / main.blood — http.Handler server, SSE, static files, wiring

Python ground-truth venv: `~/CoralGPT/inference/.venv/bin/python` (torch + transformers installed).

## Math spec (model.blood)

- Weights stored PyTorch-style [out, in]; `y[o] = sum_i W[o*in + i] * x[i]`.
- Tensor names: `model.embed_tokens.weight`, `model.norm.weight`,
  `model.layers.N.{input_layernorm,post_attention_layernorm}.weight`,
  `self_attn.{q,k,v,o}_proj.weight`, `mlp.{gate,up,down}_proj.weight`.
- q_proj [512,512], k/v_proj [128,512], o_proj [512,512], gate/up [1408,512], down [512,1408].
- Forward per token (KV cache, pos = index): embed -> per layer: rmsnorm ->
  qkv -> RoPE(q,k, theta=10000) -> GQA attention (8 q heads over 4 kv heads,
  kv head = q/2, softmax over 0..pos) -> o_proj -> residual -> rmsnorm ->
  SwiGLU (silu(gate)*up) -> down_proj -> residual; final rmsnorm -> logits = x @ E^T.
- Sampler: temperature 0.8, top_k 40, top_p 0.90, seeded RNG (xorshift64*/PCG ok;
  exact torch RNG parity NOT required).
- Greedy argmax must match torch fp32 reference exactly for >= 8 steps.

## Server

Low-level `http.Handler` API (NOT buffered http.App) for progressive SSE:
`ResponseWriter.sse(tx)` -> `SseWriter.event(...)` -> `finish()`.
Routes: `GET /` (frontend/index.html), static `/css/*`, `/js/*`, `/assets/*`
(loaded from ./frontend + ./assets at startup), `GET /Monocraft.ttf`,
`GET /favicon.ico`, `POST /chat-stream` (SSE).
SSE frame format mirrors Python `stream_html_messages` exactly:
per parsed chat line `event: message\ndata: <msg html>\n\n`, then `event: done\ndata: \n\n`.
CORS: `Access-Control-Allow-Origin: *` on chat-stream, font, favicon.
