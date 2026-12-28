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


def list_saar_directory_samples(registered_usernames: set[str] | None = None) -> dict:
    reg = load_saar_registry()
    reg_set = registered_usernames or set()
    students = []
    for raw in reg.get('students', {}).values():
        item = dict(raw)
        item['is_registered'] = str(item.get('university_id', '')) in reg_set
        students.append(item)

    cs4_batch = [s for s in students if s.get('source') in {'CS4_BATCH_1448', 'excel_cs_level4'}]
    multi_male = [s for s in students if s not in cs4_batch and not s.get('is_female')]
    multi_female = [s for s in students if s not in cs4_batch and s.get('is_female')]
    return {
        'total_count': len(students),
        'cs4_batch': cs4_batch,
        'multi_college_male': multi_male,
        'multi_college_female': multi_female,
        'cs_batch': cs4_batch[:20],
        'other_colleges': (multi_male + multi_female)[:20],
    }
