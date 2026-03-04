import json
from typing import Any

DATA_PATH = "data/state.json"


def save_state(student, termine, todos, wahlpflicht, avatar_b64):
    # Wichtig: KEIN studium_plan in JSON speichern!
    student_data = {
        "matrikelnummer": student.matrikelnummer,
        "name": student.name,
        "email": student.email,
        "studiengang": student.studiengang,
        "zeitmodell": student.zeitmodell,
        "start_semester": student.start_semester,
    }

    data: dict[str, Any] = {
        "student": student_data,
        "termine": termine,
        "todos": todos,
        "wahlpflicht": wahlpflicht,
        "avatar_b64": avatar_b64,
    }

    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_state():
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None