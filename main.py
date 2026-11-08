from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from transformers import AutoModelForCausalLM, PreTrainedTokenizerFast, TextIteratorStreamer
import torch
import threading
import sys
import json
import random
import html
import re
from typing import Generator, List, Union

REPO_ID = "AfkaraLP/CoralGPT-Supra-50M-merge-70"
TRAINING_WINDOW = 20

model = None
tokenizer = None


def load_model():
    global model, tokenizer
    print("Loading model...", file=sys.stderr)
    try:
        print(f"Loading model from repo '{REPO_ID}'...", file=sys.stderr)
        model = AutoModelForCausalLM.from_pretrained(
            REPO_ID, dtype=torch.float16, trust_remote_code=True
        )
        tokenizer = PreTrainedTokenizerFast.from_pretrained(REPO_ID)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        print("Model loaded successfully.", file=sys.stderr)
    except Exception as e:
        print(f"ERROR loading model: {e}", file=sys.stderr)
        sys.exit(1)


app = FastAPI()


@app.middleware("http")
async def cache_control_middleware(request, call_next):
    """Cap edge caching for JS/CSS so deploys propagate quickly.

    Cloudflare otherwise applies its default 4h edge TTL to static assets,
    serving stale JS after every deploy.
    """
    response = await call_next(request)
    path = request.url.path
    if path.startswith(("/js/", "/css/")):
        response.headers["Cache-Control"] = "public, max-age=300, must-revalidate"
    return response


@app.get("/")
async def read_root():
    return FileResponse("frontend/index.html")


app.mount("/css", StaticFiles(directory="frontend/css"), name="css")
app.mount("/js", StaticFiles(directory="frontend/js"), name="js")
app.mount("/assets", StaticFiles(directory="frontend/assets"), name="assets")


@app.get("/Monocraft.ttf")
async def get_font():
    return FileResponse(
        "assets/Monocraft.ttf",
        media_type="font/ttf",
        headers={"Access-Control-Allow-Origin": "*"},
    )


@app.get("/favicon.ico")
async def get_favicon():
    return FileResponse(
        "assets/favicon.ico",
        media_type="image/x-icon",
        headers={"Access-Control-Allow-Origin": "*"},
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=["afkara.dev", "*.afkara.dev"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    print("Starting FastAPI + model service...", file=sys.stderr)
    load_model()


print("FastAPI app initialized, middleware configured.", file=sys.stderr)


MAX_TOKENS = 240
TEMPERATURE = 0.8
TOP_P = 0.90
TOP_K = 40


class ChatMessage(BaseModel):
    username: str
    message: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage] = Field(
        ..., description="Chat history as [{username, message}, ...]"
    )
    seed: Union[int, None] = Field(default=None)


def build_prompt(messages: List[ChatMessage]) -> str:
    if not messages:
        return "["

    window = messages[-TRAINING_WINDOW:]
    lines = [f"[{msg.username}]: {msg.message}" for msg in window]
    # Strip last message to just [username]: so model generates the next line
    lines[-1] = f"[{window[-1].username}]:"
    return "\n".join(lines)


def check_special_char_repetition(text: str, threshold: int = 4) -> bool:
    if "(" * threshold in text or ")" * threshold in text:
        return True
    for pattern in ["::::", ";;;;", "////", "[][]", "()()", "?????????", "!!!!!!!!", "><------"]:
        if pattern in text:
            return True
    return False


def stream_model(prompt: str, seed: int) -> Generator[str, None, None]:
    print("Starting streaming generation...", file=sys.stderr)

    torch.manual_seed(seed)
    inputs = tokenizer(prompt, return_tensors="pt")
    inputs.pop("token_type_ids", None)
    streamer = TextIteratorStreamer(tokenizer, skip_prompt=True)
    generation_kwargs = {
        **inputs,
        "max_new_tokens": MAX_TOKENS,
        "temperature": TEMPERATURE,
        "top_p": TOP_P,
        "top_k": TOP_K,
        "do_sample": True,
        "streamer": streamer,
    }
    thread = threading.Thread(target=model.generate, kwargs=generation_kwargs)
    thread.start()
    for text in streamer:
        if check_special_char_repetition(text):
            yield f"data: {json.dumps({'token': text})}\n\n"
            break
        yield f"data: {json.dumps({'token': text})}\n\n"
    yield f"data: {json.dumps({'done': True})}\n\n"
    print("Streaming generation completed.", file=sys.stderr)


MC_COLORS = ["red", "gold", "yellow", "green", "aqua", "blue", "purple", "gray"]


def get_color_class(username: str) -> str:
    h = 0
    for ch in username:
        h = ord(ch) + ((h << 5) - h)
    return f"text-mc-{MC_COLORS[abs(h) % len(MC_COLORS)]}"


def render_message_html(username: str, text: str) -> str:
    color_class = get_color_class(username)
    safe_user = html.escape(username)
    safe_text = html.escape(text)
    return (
        f'<div class="chat-message group relative bg-black/50 break-words text-white text-shadow-mc text-base" data-msg>'
        f'<span class="font-bold {color_class}">[{safe_user}]</span>: '
        f"<span>{safe_text}</span>"
        f'<button class="absolute right-0 top-0 bottom-0 text-[10px] bg-red-900/70 text-white px-2 opacity-0 group-hover:opacity-100 cursor-pointer font-minecraft h-full flex items-center" '
        f"onclick=\"this.closest('[data-msg]').remove()\">x</button>"
        f"</div>"
    )


def parse_chat_line(line: str):
    match = re.match(r"^\[([^\]]+)\][;:]\s*(.*)$", line)
    if not match:
        return None
    username = match.group(1).strip()
    text = match.group(2).strip()
    if not username or not text:
        return None
    username = "".join(c for c in username if ord(c) < 128)
    text = "".join(c for c in text if ord(c) < 128)
    if not username or len(username) > 50:
        return None
    return (username, text)


def stream_html_messages(prompt: str, seed: int) -> Generator[str, None, None]:
    buffer = ""
    emitted_lines = set()

    for sse_chunk in stream_model(prompt, seed):
        if not sse_chunk.startswith("data: "):
            continue
        try:
            data = json.loads(sse_chunk[6:].strip())
        except (json.JSONDecodeError, ValueError):
            continue

        if data.get("done"):
            break

        token = data.get("token", "")
        buffer += token

        while "\n" in buffer:
            line, buffer = buffer.split("\n", 1)
            line = line.strip()
            if not line:
                continue
            parsed = parse_chat_line(line)
            if parsed and line not in emitted_lines:
                emitted_lines.add(line)
                username, text = parsed
                msg_html = render_message_html(username, text)
                yield f"event: message\ndata: {msg_html}\n\n"

    remaining = buffer.strip()
    if remaining:
        parsed = parse_chat_line(remaining)
        if parsed and remaining not in emitted_lines:
            username, text = parsed
            msg_html = render_message_html(username, text)
            yield f"event: message\ndata: {msg_html}\n\n"

    yield "event: done\ndata: \n\n"


@app.post("/chat-stream")
def chat_stream(req: ChatRequest):
    seed = req.seed if req.seed is not None else random.randint(0, 2**32 - 1)
    prompt = build_prompt(req.messages)
    print(f"[CHAT-STREAM] prompt: {prompt}", file=sys.stderr)

    return StreamingResponse(
        stream_html_messages(prompt, seed),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    from fastapi.responses import JSONResponse

    print(f"Unhandled exception: {exc}", file=sys.stderr)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "*",
            "Access-Control-Allow-Headers": "*",
        },
    )


print("Service ready. Listening for requests...", file=sys.stderr)
