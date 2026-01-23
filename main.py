from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer
import torch
import threading
import sys
import json
import random
import html
import re
from typing import Generator, List, Union

REPO_ID = "AfkaraLP/gemma-3-270M-coralmc-8500it-v09"

model = None
tokenizer = None


def load_model():
    """Load the model globally on startup"""
    global model, tokenizer
    print("Loading model...", file=sys.stderr)
    try:
        print(f"Loading model from repo '{REPO_ID}'...", file=sys.stderr)
        model = AutoModelForCausalLM.from_pretrained(
            REPO_ID, dtype=torch.float32, trust_remote_code=True
        )
        tokenizer = AutoTokenizer.from_pretrained(REPO_ID)
        print("Model loaded successfully.", file=sys.stderr)
    except Exception as e:
        print(f"ERROR loading model: {e}", file=sys.stderr)
        sys.exit(1)


app = FastAPI()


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
    """Preload model when FastAPI starts"""
    print("Starting FastAPI + Llama service...", file=sys.stderr)
    load_model()


print("FastAPI app initialized, middleware configured.", file=sys.stderr)


MAX_TOKENS = 240
TEMPERATURE = 0.8
TOP_P = 0.90
TOP_K = 40


class ChatMessage(BaseModel):
    """Individual chat message with username and content"""

    username: str = Field(..., description="Username of the message sender")
    message: str = Field(..., description="Message content")


class ContinueRequest(BaseModel):
    """Request model for chat continuation endpoint"""

    history: List[ChatMessage] = Field(
        default=[],
        description="List of username/message pairs (excluding last_message)",
    )
    last_message: Union[ChatMessage, None] = Field(
        default=None,
        description="The most recent message (optional for initial generation)",
    )
    seed: Union[int, None] = Field(
        default=None,
        description="Random seed for reproducible generation (optional)",
    )


class RespondRequest(BaseModel):
    """Request model for chat response endpoint"""

    history: List[ChatMessage] = Field(
        default=[],
        description="List of username/message pairs (excluding last_message)",
    )
    last_message: ChatMessage = Field(..., description="The most recent message")
    responder_username: str = Field(..., description="Username of who should respond")
    seed: Union[int, None] = Field(
        default=None,
        description="Random seed for reproducible generation (optional)",
    )


class StreamingToken(BaseModel):
    """Response model for individual streaming tokens"""

    token: str = Field(..., description="Generated text token")
    done: bool = Field(default=False, description="Whether streaming is complete")


def format_history_from_messages(messages: List[ChatMessage]) -> str:
    """Convert list of ChatMessage objects to string format"""
    return "\n".join(f"[{msg.username}]: {msg.message}" for msg in messages)


def check_special_char_repetition(text: str, threshold: int = 4) -> bool:
    """
    Check if there are consecutive repetitions of special characters

    Args:
        text: Text to check for character repetition
        threshold: Number of consecutive characters to trigger stop (default 4)

    Returns:
        bool: True if repetition threshold is exceeded
    """

    if "(" * threshold in text or ")" * threshold in text:
        return True

    patterns_to_check = [
        "::::",
        ";;;;",
        "////",
        "[][]",
        "()()",
        "?????????",
        "!!!!!!!!",
        "><------",
    ]

    for pattern in patterns_to_check:
        if pattern in text:
            return True

    return False


def validate_chat_request(
    history: List[ChatMessage], last_message: Union[ChatMessage, None]
) -> List[ChatMessage]:
    """Remove duplicates of last_message from history and return cleaned history"""
    if last_message is None:
        return history

    cleaned_history = []
    for msg in history:
        if (
            msg.username == last_message.username
            and msg.message == last_message.message
        ):
            continue
        cleaned_history.append(msg)

    return cleaned_history


def build_continuation_prompt_structured(
    history: List[ChatMessage], last_message: Union[ChatMessage, None]
) -> str:
    """Build continuation prompt using structured data"""
    if not history and not last_message:
        return (
            "<start_of_turn>system\n"
            "generate a realistic coralmc chat snippet without"
            "create a natural conversation between multiple users in the style of a coralmc chat. IMPORTANT: Always format messages as [user]: message.\n"
            "<end_of_turn>\n"
            "<start_of_turn>user\n<end_of_turn>\n"
            "<start_of_turn>model\n"
        )

    if not history and last_message:
        return (
            "<start_of_turn>system\n"
            "above is the history of coralmc chat"
            f"you will now see a message by {last_message.username}\n"
            "based on that write how the chat might continue\n"
            "<end_of_turn>\n"
            f"<start_of_turn>user\n{last_message.message}<end_of_turn>\n"
            "<start_of_turn>model\n"
        )

    if not last_message:
        if not history:
            return (
                "<start_of_turn>system\n"
                "generate a realistic coralmc chat snippet"
                "create a natural conversation between multiple users in the style of a coralmc chat. IMPORTANT: Always format messages as [user]: message.\n"
                "<end_of_turn>\n"
                "<start_of_turn>user\n<end_of_turn>\n"
                "<start_of_turn>model\n"
            )

        last_message = history[-1]
        history_without_last = history[:-1]
        history_str = format_history_from_messages(history_without_last)

        return (
            "<start_of_turn>system\n"
            f"{history_str}\n\nabove is the history of coralmc chat\n"
            f"you will now see a message by {last_message.username}\n"
            "based on that write how the chat might continue\n"
            "<end_of_turn>\n"
            f"<start_of_turn>user\n{last_message.message}<end_of_turn>\n"
            "<start_of_turn>model\n"
        )

    history_str = format_history_from_messages(history)
    system_content = f"{history_str}\n\nabove is the history of coralmc chat\nyou will now see a message by {last_message.username}\nbased on that write how the chat might continue"
    messages = [
        {"role": "system", "content": system_content},
        {"role": "user", "content": last_message.message},
    ]
    text = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    ).removeprefix("<bos>")
    return text


def build_respond_prompt_structured(
    history: List[ChatMessage], last_message: ChatMessage, responder_username: str
) -> str:
    """Build respond prompt using structured data"""
    if not history:
        return (
            "<start_of_turn>system\n"
            f"you will now see a message by {last_message.username}\n"
            f"respond to it as {responder_username}\n"
            "<end_of_turn>\n"
            f"<start_of_turn>user\n{last_message.message}<end_of_turn>\n"
            "<start_of_turn>model\n"
        )

    history_str = format_history_from_messages(history)
    return (
        "<start_of_turn>system\n"
        f"{history_str}\n\nabove is the history of coralmc chat\n"
        f"you will now see a message by {last_message.username}\n"
        f"respond to it as {responder_username}\n"
        "<end_of_turn>\n"
        f"<start_of_turn>user\n{last_message.message}<end_of_turn>\n"
        "<start_of_turn>model\n"
    )


def stream_model(prompt: str, seed: int) -> Generator[str, None, None]:
    """
    Generator function that yields tokens as they're generated using Server-Sent Events (SSE)

    Args:
        prompt: The formatted prompt for the language model
        seed: Random seed for reproducible generation

    Yields:
        str: Server-Sent Events formatted data with JSON payloads
    """
    print("Starting streaming generation...", file=sys.stderr)

    torch.manual_seed(seed)
    inputs = tokenizer(prompt, return_tensors="pt")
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
        if "<end_of_turn>" in text or check_special_char_repetition(text):
            text = text.replace("<end_of_turn>", "")
            yield f"data: {json.dumps({'token': text})}\n\n"
            break
        yield f"data: {json.dumps({'token': text})}\n\n"
    yield f"data: {json.dumps({'done': True})}\n\n"
    print("Streaming generation completed.", file=sys.stderr)


MC_COLORS = ["red", "gold", "yellow", "green", "aqua", "blue", "purple", "gray"]


def get_color_class(username: str) -> str:
    """Hash username to a Tailwind color class"""
    h = 0
    for ch in username:
        h = ord(ch) + ((h << 5) - h)
    return f"text-mc-{MC_COLORS[abs(h) % len(MC_COLORS)]}"


def render_message_html(username: str, text: str) -> str:
    """Build an HTML div for a single chat message"""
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
    """Parse a [username]: message line, returns (username, text) or None"""
    match = re.match(r"^\[([^\]]+)\][;:]\s*(.*)$", line)
    if not match:
        return None
    username = match.group(1).strip()
    text = match.group(2).strip()
    if not username or not text:
        return None
    # Filter non-ASCII
    username = "".join(c for c in username if ord(c) < 128)
    text = "".join(c for c in text if ord(c) < 128)
    if not username or len(username) > 50:
        return None
    return (username, text)


def stream_html_messages(prompt: str, seed: int) -> Generator[str, None, None]:
    """
    Wraps stream_model, accumulates tokens, parses complete chat lines,
    and yields SSE events containing rendered HTML divs.
    """
    buffer = ""
    emitted_lines = set()

    for sse_chunk in stream_model(prompt, seed):
        # Parse the SSE data line from stream_model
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

        # Check for complete lines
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

    # Handle any remaining content in buffer
    remaining = buffer.strip()
    if remaining:
        parsed = parse_chat_line(remaining)
        if parsed and remaining not in emitted_lines:
            username, text = parsed
            msg_html = render_message_html(username, text)
            yield f"event: message\ndata: {msg_html}\n\n"

    yield "event: done\ndata: \n\n"


@app.post("/chat-stream")
def chat_stream(req: ContinueRequest):
    """Stream HTML message divs as SSE events"""
    cleaned_history = validate_chat_request(req.history, req.last_message)

    if req.last_message:
        print(
            f"[CHAT-STREAM] Message from {req.last_message.username}: {req.last_message.message}",
            file=sys.stderr,
        )
    else:
        print("[CHAT-STREAM] Initial generation", file=sys.stderr)

    seed = req.seed if req.seed is not None else random.randint(0, 2**32 - 1)
    prompt = build_continuation_prompt_structured(cleaned_history, req.last_message)

    return StreamingResponse(
        stream_html_messages(prompt, seed),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
        },
    )


@app.post(
    "/continue",
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "Server-Sent Events stream of generated tokens",
            "content": {
                "text/event-stream": {
                    "schema": {
                        "type": "string",
                        "description": "SSE format with JSON payloads",
                    },
                    "example": """data: {"token": "Hello"}
data: {"token": " there"}
data: {"done": true}""",
                }
            },
        }
    },
    summary="Continue chat conversation",
    description="""Generate a continuation of the chat conversation based on structured message data.
    
    This endpoint uses Server-Sent Events (SSE) to stream generated tokens in real-time.
    Each token is sent as a separate JSON object in the SSE format.
    
    **Request Format:**
    - `history`: Array of {username, message} objects (excluding last_message)
    - `last_message`: Single {username, message} object for the most recent message (optional)
    
    **Empty History Handling:**
    - If history is empty and last_message is provided: continues from that message
    - If both history and last_message are empty/null: generates standalone chat snippet
    - If history is provided but last_message is null: continues from the history
    
    **How to consume the stream:**
    
    1. **JavaScript/Fetch API:**
    ```javascript
    const response = await fetch('/continue', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            history: [
                {username: 'Alex', message: 'anyone online?'},
                {username: 'Bea', message: 'yeah what's up'}
            ],
            last_message: {username: 'Kai', message: 'I can help if you have materials'}
        })
    });
    
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    
    while (true) {
        const {done, value} = await reader.read();
        if (done) break;
        
        const chunk = decoder.decode(value);
        const lines = chunk.split('\\n');
        
        for (const line of lines) {
            if (line.startsWith('data: ')) {
                const data = JSON.parse(line.slice(6));
                if (data.done) return;
                console.log('Token:', data.token);
            }
        }
    }
    ```
    
    2. **Python/requests:**
    ```python
    import requests
    import json
    
    response = requests.post('/continue', json={
        'history': [
            {'username': 'Alex', 'message': 'anyone online?'},
            {'username': 'Bea', 'message': 'yeah what's up'}
        ],
        'last_message': {'username': 'Kai', 'message': 'I can help if you have materials'}
    }, stream=True)
    
    for line in response.iter_lines():
        if line:
            decoded = line.decode('utf-8')
            if decoded.startswith('data: '):
                data = json.loads(decoded[6:])
                if data.get('done'):
                    break
                print('Token:', data['token'])
    ```
    
    3. **cURL:**
    ```bash
    curl -X POST "http://localhost:8000/continue" \\
         -H "Content-Type: application/json" \\
         -d '{
           "history": [
             {"username": "Alex", "message": "anyone online?"},
             {"username": "Bea", "message": "yeah what'"'"'s up"}
           ],
           "last_message": {"username": "Kai", "message": "I can help if you have materials"}
         }' \\
         --no-buffer
    ```
    """,
)
def continue_chat(req: ContinueRequest):
    cleaned_history = validate_chat_request(req.history, req.last_message)

    if req.last_message:
        print(
            f"[CONTINUE] Message from {req.last_message.username}: {req.last_message.message}",
            file=sys.stderr,
        )
    else:
        print("[CONTINUE] Initial generation with empty history", file=sys.stderr)

    seed = req.seed if req.seed is not None else random.randint(0, 2**32 - 1)
    print(f"[CONTINUE] Using seed: {seed}", file=sys.stderr)

    prompt = build_continuation_prompt_structured(cleaned_history, req.last_message)
    print(f"continuing, prompt: {prompt}")

    return StreamingResponse(
        stream_model(prompt, seed),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
        },
    )


@app.post(
    "/respond",
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "Server-Sent Events stream of generated response tokens",
            "content": {
                "text/event-stream": {
                    "schema": {
                        "type": "string",
                        "description": "SSE format with JSON payloads",
                    },
                    "example": """data: {"token": "I"}
data: {"token": " agree"}
data: {"done": true}""",
                }
            },
        }
    },
    summary="Generate targeted response",
    description="""Generate a response from a specific user to another user's message using structured data.
    
    This endpoint also uses Server-Sent Events (SSE) for real-time token streaming.
    See the /continue endpoint documentation for detailed examples of how to consume SSE streams.
    
    **Request Format:**
    - `history`: Array of {username, message} objects (excluding last_message)
    - `last_message`: Single {username, message} object for the message to respond to
    - `responder_username`: Username of who should respond
    
    **Empty History Handling:**
    - If history is empty: responds directly to the last_message without context
    
    The key difference from /continue is that this endpoint generates a single response 
    as if written by the responder_username in response to the last_message.
    
    **Example Request:**
    ```javascript
    fetch('/respond', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            history: [
                {username: 'Alex', 'message': 'anyone online?'},
                {username: 'Bea', 'message': 'yeah what'"'"'s up'}
            ],
            last_message: {username: 'Kai', 'message': 'server lagging again'},
            responder_username: 'Alex'
        })
    })
    ```
    """,
)
def respond_chat(req: RespondRequest):
    cleaned_history = validate_chat_request(req.history, req.last_message)

    seed = req.seed if req.seed is not None else random.randint(0, 2**32 - 1)
    print(f"[RESPOND] Using seed: {seed}", file=sys.stderr)

    print(
        f"[RESPOND] {req.last_message.username} -> {req.responder_username}: {req.last_message.message}",
        file=sys.stderr,
    )
    prompt = build_respond_prompt_structured(
        cleaned_history, req.last_message, req.responder_username
    )
    print(f"responding, prompt: {prompt}")

    return StreamingResponse(
        stream_model(prompt, seed),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
        },
    )


@app.get(
    "/streaming-docs",
    summary="Streaming API Documentation",
    description="""Complete documentation for consuming Server-Sent Events (SSE) streams from this API.
    
    
    This API uses Server-Sent Events (SSE) to stream generated text tokens in real-time.
    Both /continue and /respond endpoints return SSE streams with JSON payloads.
    
    
    Each message in the stream follows this format:
    ```
    data: {"token": "generated_text", "done": false}
    data: {"token": "more_text", "done": false}
    data: {"done": true}
    ```
    
    
    
    
    ```javascript
    // Using Fetch API
    async function consumeStream(endpoint, requestData) {
        const response = await fetch(endpoint, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(requestData)
        });
        
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let fullText = '';
        
        while (true) {
            const {done, value} = await reader.read();
            if (done) break;
            
            const chunk = decoder.decode(value);
            const lines = chunk.split('\\n');
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const data = JSON.parse(line.slice(6));
                    if (data.done) {
                        console.log('Complete text:', fullText);
                        return fullText;
                    }
                    fullText += data.token;
                    console.log('Token:', data.token);
                }
            }
        }
    }
    ```
    
    
    ```python
    import requests
    import json
    
    def consume_stream(endpoint, request_data):
        response = requests.post(endpoint, json=request_data, stream=True)
        full_text = ''
        
        for line in response.iter_lines():
            if line:
                decoded = line.decode('utf-8')
                if decoded.startswith('data: '):
                    data = json.loads(decoded[6:])
                    if data.get('done'):
                        break
                    full_text += data['token']
                    print('Token:', data['token'])
        
        return full_text
    ```
    
    
    ```bash
    curl -X POST "http://localhost:8000/continue" \\
         -H "Content-Type: application/json" \\
         -d '{"history": "chat history", "last_user": "user1", "message": "hello"}' \\
         --no-buffer
    ```
    """,
)
def streaming_docs():
    """Return comprehensive streaming documentation"""
    return {"message": "See endpoint description for full documentation"}


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Handle all exceptions to ensure CORS headers are sent"""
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
