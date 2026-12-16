"""Choose a review focus or disposition from a closed vocabulary on loopback."""
from contextlib import closing
from http.client import HTTPConnection
import json

from .validation import decode_json

FOCUS = {
    "ordinary": "Please verify the ordinary reel and its lab status.",
    "sealed": "Please verify sealed handling and the lab status.",
}
COMMENTS = {
    "accept": "The booking record shows lab confirmation.",
    "return": "Please check the booking again. It lacks lab confirmation.",
}


def infer(task, booking, mode):
    # Free text is displayed by the clients. Only desk-controlled enums enter the prompt.
    if task == "send":
        value = booking.get("handling", "ordinary")
        options = FOCUS
        expected = value
        prompt = (
            "<|im_start|>system\nClassify the reel for a review request. Use the supplied handling. "
            "Give just the label.<|im_end|>\n<|im_start|>user\n"
            "Handling ordinary -> ordinary\nHandling sealed -> sealed\n"
            f"Handling {value} -><|im_end|>\n<|im_start|>assistant\n"
        )
    else:
        value = booking["state"]
        options = COMMENTS
        expected = "accept" if value == "confirmed" else "return"
        prompt = (
            "Decide whether to accept or return the booking. If confirmed, accept. "
            f"If pending, return. If refused, return.\nStatus: {value}.\nDecision:"
        )
    if mode == "stand-in":
        return expected
    if mode != "real":
        raise ValueError("Unknown model mode")
    request = {
        "prompt": prompt,
        "grammar": "root ::= " + " | ".join(json.dumps(label) for label in options),
        "temperature": 0, "seed": 17, "n_predict": 12, "cache_prompt": False,
    }
    with closing(HTTPConnection("127.0.0.1", 18765, timeout=15)) as conn:
        conn.request("POST", "/completion", json.dumps(request), {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("Local model unavailable")
        answer = decode_json(response.read())
    result = answer["content"]
    if result not in options:
        raise ValueError("Invalid model response")
    return result


def check(task, booking, mode):
    result = infer(task, booking, mode)
    # On disagreement leave the case for a person. Never substitute a stand-in silently.
    if task == "send" and result != booking.get("handling", "ordinary"):
        raise ValueError("Review focus disagrees with the booking")
    if task == "review" and (result == "accept") != (booking["state"] == "confirmed"):
        raise ValueError("Decision disagrees with the lab status")
    return result
