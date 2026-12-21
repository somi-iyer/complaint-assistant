"""Simple CLI chat with the v2 agent; the conversation is kept in data/sessions/<id>.json."""
import argparse
import sys

from src.agent.v2 import run_agent
from src.memory.session import new_session_id


def main(argv=None, input_fn=input, print_fn=print):
    parser = argparse.ArgumentParser(description="Consumer Complaint Assistant (India, online shopping)")
    parser.add_argument("--session", help="resume a saved session by its id")
    sid = parser.parse_args(argv).session or new_session_id()
    print_fn(f"Session {sid}. Describe your online-shopping complaint. Type 'quit' to exit.")
    while True:
        try:
            message = input_fn("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if message.lower() in ("quit", "exit"):
            break
        if not message:
            continue
        try:
            print_fn("\n" + run_agent(message, session_id=sid)["answer"])
        except Exception as e:  # e.g. daily budget reached or provider error: report it and keep the session
            print_fn(f"\n[error] {type(e).__name__}: {e}")
    print_fn(f"\nSession saved. Resume with: python -m src.cli --session {sid}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # answers contain characters the Windows code page may lack
    main()
