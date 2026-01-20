# CoralMC Chat Model API

This API serves the **CoralMC chat model**, trained on real multiplayer server chat logs. It can **simulate chat continuation** or **respond as a specific user**.

The model is available on Hugging Face: [AfkaraLP/gemma-3-4b-coralmc-7000it-v05](https://huggingface.co/AfkaraLP/gemma-3-4b-coralmc-7000it-v05). Newer versions of the model will be trained as more data is collected. A blog post with insights on the model's creation will be published soon.

---

## Quick Start

1. **Install dependencies**:

```bash
pip install fastapi uvicorn pydantic llama-cpp-python
```

2. **Run the API**:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

3. The API will load the model on startup. Watch the console for:

```
Loading model from repo 'AfkaraLP/gemma-3-4b-coralmc-7000it-v05'...
Model loaded successfully.
Service ready. Listening for requests...
```

4. You can now send POST requests to `/continue` or `/respond` with structured JSON data.

---

## Endpoints

### 1. **Chat Continuation**

**POST** `/continue`

Simulates how the chat might naturally continue after a message.

**Request Body**:

```json
{
  "history": [
    {"username": "Alex", "message": "anyone online?"},
    {"username": "Bea", "message": "yeah what's up"}
  ],
  "last_message": {"username": "Kai", "message": "I can help if you have materials"},
  "seed": 12345
}
```

**Response**: Streamed JSON tokens via **Server-Sent Events (SSE)**:

```json
{"token": "[Alex]: nice meet at spawn"}
{"token": "[Bea]: I’ll grab wood"}
{"token": "[Kai]: cool coming now"}
{"done": true}
```

---

### 2. **Respond as Specific User**

**POST** `/respond`

Model writes a single reply **as a specific target user**.

**Request Body**:

```json
{
  "history": [
    {"username": "Alex", "message": "anyone online?"},
    {"username": "Bea", "message": "yeah what's up"}
  ],
  "last_message": {"username": "Kai", "message": "server lagging again"},
  "responder_username": "Alex",
  "seed": 12345
}
```

**Response**: Streamed SSE tokens:

```json
{"token": "ugh yeah TPS is dying"}
{"done": true}
```

---

## Prompting Guide

The model works best with **structured chat history**. Incorrect formatting reduces output quality.

### Message Format

```
[username]: message text
```

Multiple messages form the **chat history** joined by newlines.

---

### Task 1: Chat Continuation

**System Prompt Structure**:

```
[UserA]: message
[UserB]: message
...
[UserN]: message

above is the history of coralmc chat
you will now see a message by NextUser
based on that write how the chat might continue
```

**User Prompt**:

```
Message from NextUser
```

**Model Output**: Several following chat lines.

**Use Case**: When simulating **natural chat flow**.

---

### Task 2: Respond as Specific User

**System Prompt Structure**:

```
[UserA]: message
[UserB]: message
...
[UserN]: message

above is the history of coralmc chat
you will now see a message by NextUser
respond to it as TargetUser
```

**User Prompt**:

```
Message from NextUser
```

**Model Output**: Single reply as TargetUser.

**Use Case**: When you want a **specific user response in-character**.

---

### Style Expectations

* Short, informal chat lines
* Multiplayer server tone
* No narration
* No emojis unless already present in history
* Preserve usernames in brackets

---

### Example: Continuation

**System**:

```
[Alex]: anyone online?
[Bea]: yeah what's up
[Alex]: need help building spawn

above is the history of coralmc chat
you will now see a message by Kai
based on that write how the chat might continue
```

**User**:

```
I can help if you have materials
```

**Assistant**:

```
[Alex]: nice meet at spawn
[Bea]: I’ll grab wood
[Kai]: cool coming now
```

---

### Example: Respond as Specific User

**System**:

```
[Alex]: anyone online?
[Bea]: yeah what's up

above is the history of coralmc chat
you will now see a message by Kai
respond to it as Alex
```

**User**:

```
server lagging again
```

**Assistant**:

```
ugh yeah TPS is dying
```
