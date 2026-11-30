import json
from assistant import run
from pathlib import Path


def main():
    fixture=json.loads(Path("fixtures/replay.json").read_text())
    replies=list(fixture["responses"])
    result=run(fixture["question"],lambda request:replies.pop(0),fixture["passages"])
    if result!=fixture["expected"] or replies:
        raise ValueError("replay outcome differs")
    print("Prompt replay verified")


if __name__ == "__main__":
    main()
