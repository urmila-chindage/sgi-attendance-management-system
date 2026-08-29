from database import db
from models.schemas import UserRole
import re


def _norm_batch(v):
    """Normalize batch labels: 'b1'/'B1'/'BATCH 1'/'1' -> 'A', 'BA' -> 'A', ' a ' -> 'A'"""
    if v is None:
        return ""
    v = str(v).strip().upper()
    m = re.fullmatch(r"(?:BATCH)?\s*-?\s*B?\s*-?\s*([0-9])", v)
    if m:
        return chr(64 + int(m.group(1)))
    if len(v) == 2 and v[0] == "B" and v[1] in "ABCD":
        return v[1]
    return v


def _batch_matches(a, b):
    return _norm_batch(a) == _norm_batch(b)


def _roll_sort_key(item, field="roll_number"):
    """Sort helper: parse roll_number as int for correct numerical ordering."""
    val = item.get(field, "") or ""
    try:
        return (0, int(val))
    except (ValueError, TypeError):
        return (1, val)


async def _get_lecturer_ids(user):
    """Get all timetable lecturer IDs for a user. Handles HOD acting as lecturer
    by also finding linked lecturer accounts in the same department."""
    ids = [user["id"]]
    actual = await db.users.find_one({"id": user["id"]}, {"_id": 0, "role": 1, "name": 1, "department": 1})
    if actual and actual.get("role") == UserRole.HOD:
        name_parts = (actual.get("name") or "").strip().split()
        if name_parts:
            last_name = name_parts[-1].lower()
            dept_lecturers = await db.users.find(
                {"role": UserRole.LECTURER, "department": actual.get("department")},
                {"_id": 0, "id": 1, "name": 1}
            ).to_list(100)
            for lec in dept_lecturers:
                if last_name in (lec.get("name") or "").lower():
                    ids.append(lec["id"])
    return ids


def get_lecture_timing(slot_number: int):
    timings = {
        1: ("10:15", "11:15"),
        2: ("11:15", "12:15"),
        3: ("13:00", "14:00"),
        4: ("14:00", "15:00"),
        5: ("15:15", "16:15"),
        6: ("16:15", "17:15")
    }
    return timings.get(slot_number, ("", ""))
