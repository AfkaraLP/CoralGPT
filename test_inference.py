"""Test script to demonstrate text generation using the Supra-based CoralGPT model.

This script loads a fine-tuned LlamaForCausalLM model and generates text based on
a predefined chat history using raw [username]: message formatted prompts.
"""

from transformers import AutoModelForCausalLM, PreTrainedTokenizerFast, TextStreamer
import torch
import sys

REPO_ID = "AfkaraLP/CoralGPT-Supra-50M-merge-70"

print("Loading model...", file=sys.stderr)
model = AutoModelForCausalLM.from_pretrained(
    REPO_ID,
    dtype=torch.float16,
    trust_remote_code=True,
)
tokenizer = PreTrainedTokenizerFast.from_pretrained(REPO_ID)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token
print("Model loaded.", file=sys.stderr)

TRAINING_WINDOW = 20


def build_prompt(messages):
    """Build raw text prompt from message list with 20-message sliding window.

    Args:
        messages: List of (username, message) tuples

    Returns:
        str: Formatted prompt like "[user]: msg\\n[user]: msg\\n[user]:"
    """
    window = messages[-TRAINING_WINDOW:]
    lines = [f"[{username}]: {msg}" for username, msg in window]
    return "\n".join(lines)


# Define chat history as (username, message) tuples
history = [
    ("dxnovan", "why not me"),
    ("SMXLC", "you added me on coral"),
    ("Itz_Summer", "don't remember"),
    ("dxnovan", "Itz_Summer !"),
    ("dxnovan", "Itz_Summer !!!"),
    ("SMXLC", "why did you accept Zewyh and not me ?"),
    ("Itz_Summer", "he's chill"),
    ("Itz_Summer", "i should text yat"),
    ("Itz_Summer", "ahaha jk"),
    ("Th1Alchemyst", "guys you location italy server speak italy"),
    ("hotdudelet", "a"),
    ("GineZad01", "ILY"),
    ("GineZad01", "Schiavizzami"),
    ("ur_princess", "manette"),
    ("8hi", "wowowo fermi"),
    ("8hi", "cosa sta succedendo"),
    ("ILY24", ".."),
    ("GineZad01", "Eccolo E' tornato MIO marito"),
    ("hotdudelet", "ciaoo"),
]

# Build prompt ending with [username]: to trigger generation
prompt = build_prompt(history) + "\n[Afkara]:"
print(f"Prompt:\n{prompt}\n")

# Generate text
generation_kwargs = {
    "max_new_tokens": 125,
    "temperature": 0.8,
    "top_p": 0.90,
    "top_k": 40,
    "do_sample": True,
    "streamer": TextStreamer(tokenizer, skip_prompt=True),
}

inputs = tokenizer(prompt, return_tensors="pt")
inputs.pop("token_type_ids", None)
_ = model.generate(
    **inputs,
    **generation_kwargs,
)
