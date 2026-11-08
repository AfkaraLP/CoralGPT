CHAT_STREAM_DESCRIPTION = """Stream chat responses as pre-rendered HTML via SSE.

Takes an array of pre-formatted message strings. The backend applies a
20-message sliding window and generates the next chat line.

**Request:**
```json
{
  "messages": [
    "[Alex]: hello",
    "[Bea]: hi there",
    "[Alex]: what's up"
  ],
  "seed": 42
}
```

**SSE response:**
```
event: message
data: <div class="chat-message" data-msg>...</div>

event: done
data:
```

The last message in the array is used as the trigger — its content is
stripped to just `[username]:` so the model generates the next line.
"""
