"""
SAAR External University System Adapter (JSON Mock Source of Truth).
Reads from `saar_students_db.json` (116 students: 73 real CS Level 4 + 43 multi-college students).
Can be swapped with live SAAR HTTP API without touching any view or model.
"""
import json
from functools import lru_cache
from django.conf import settings


@lru_cache(maxsize=1)
def load_saar_registry() -> dict:
    path = settings.SAAR_MOCK_JSON_PATH
    if path.is_file():
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {'meta': {}, 'students': {}}


def fetch_saar_student(university_id: str) -> dict | None:
    uid = (university_id or '').strip()
    reg = load_saar_registry()
    rec = reg.get('students', {}).get(uid)
    if not rec:
        return None
    out = dict(rec)
    out.setdefault('transcript_status', 'ناجح ومنقول')
    out.setdefault('passed_academic_year', True)
    out.setdefault('failed_courses_count', 0)
    return out


def list_saar_directory_samples(limit_per_group: int = 12) -> dict:
    reg = load_saar_registry()
    students = list(reg.get('students', {}).values())
    cs_batch = [s for s in students if s.get('source') == 'excel_cs_level4'][:limit_per_group]
    other_colleges = [s for s in students if s.get('source') != 'excel_cs_level4'][:limit_per_group]
    return {
        'total_count': len(students),
        'cs_batch': cs_batch,
        'other_colleges': other_colleges,
    }
