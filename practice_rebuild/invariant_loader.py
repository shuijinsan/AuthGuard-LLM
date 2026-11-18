import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
INVARIANT_FILE = BASE_DIR / "invariants.json"


def load_invariants():
    with open(INVARIANT_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data


def format_invariants(invariants):
    lines = []

    for invariant_id, item in invariants.items():
        name = item["name"]
        description = item["description"]

        lines.append(
            f"{invariant_id} - {name}: {description}"
        )

    return "\n".join(lines)


if __name__ == "__main__":
    invariants = load_invariants()

    print("Loaded invariants:", len(invariants))
    print()
    print(format_invariants(invariants))
