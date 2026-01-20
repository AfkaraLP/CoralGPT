from transformers import AutoModelForCausalLM, AutoTokenizer, TextStreamer
import torch
import sys

# Model configuration
REPO_ID = "AfkaraLP/gemma-3-270M-coralmc-9500it-v06_F16"

print("Loading model...", file=sys.stderr)
model = AutoModelForCausalLM.from_pretrained(
    REPO_ID,
    torch_dtype=torch.float32,  # Use float32 for CPU
    trust_remote_code=True,
)
tokenizer = AutoTokenizer.from_pretrained(REPO_ID)
print("Model loaded.", file=sys.stderr)

from pydantic import BaseModel


class ChatMessage(BaseModel):
    username: str
    message: str


def format_history_from_messages(messages):
    return "\n".join(f"[{msg.username}]: {msg.message}" for msg in messages)


def build_prompt(history, user_input):
    history_str = format_history_from_messages(history)
    messages = [
        {"role": "system", "content": history_str},
        {"role": "user", "content": user_input},
    ]
    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,  # Must add for generation
    ).removeprefix("<bos>")
    return text


# Define history
history = [
    ChatMessage(username="dxnovan", message="why not me"),
    ChatMessage(username="SMXLC", message="you added me on coral"),
    ChatMessage(username="Itz_Summer", message="don't remember"),
    ChatMessage(username="dxnovan", message="Itz_Summer !"),
    ChatMessage(username="dxnovan", message="Itz_Summer !!!"),
    ChatMessage(username="SMXLC", message="why did you accept Zewyh and not me ?"),
    ChatMessage(username="Itz_Summer", message="he's chill"),
    ChatMessage(username="Itz_Summer", message="i should text yat"),
    ChatMessage(username="Itz_Summer", message="ahaha jk"),
    ChatMessage(
        username="Th1Alchemyst", message="guys you location italy server speak italy"
    ),
    ChatMessage(username="hotdudelet", message="a"),
    ChatMessage(username="GineZad01", message="ILY"),
    ChatMessage(username="GineZad01", message="Schiavizzami"),
    ChatMessage(username="ur_princess", message="manette"),
    ChatMessage(username="8hi", message="wowowo fermi"),
    ChatMessage(username="8hi", message="cosa sta succedendo"),
    ChatMessage(username="ILY24", message=".."),
    ChatMessage(username="GineZad01", message="Eccolo E' tornato MIO marito"),
    ChatMessage(username="hotdudelet", message="ciaoo"),
]

user_input = "Itz_Summer plsss"

text = build_prompt(history, user_input)
print(f"Prompt: {text}")

_ = model.generate(
    **tokenizer(text, return_tensors="pt").to(model.device),
    max_new_tokens=125,
    temperature=1,
    top_p=0.95,
    top_k=64,
    streamer=TextStreamer(tokenizer, skip_prompt=True),
)
