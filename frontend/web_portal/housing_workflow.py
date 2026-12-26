"""
Sequential Housing Workflow & SAAR JSON Integration Engine for Sana'a University Student Housing.
Connects the Housing Portal to `saar_mock/saar_students_db.json` (no separate SAAR UI) and enforces
strictly sequential 8-stage admissions, identity verification (ID front, ID back, selfie with ID),
additional document requests, merit scoring, hospital medical check, university security clearance,
SAAR fee voucher sync, final admission approval, atomic bed allocation, and room check-in.
"""

import copy
import datetime
import json
import mimetypes
import pathlib
import re
import secrets

HERE = pathlib.Path(__file__).resolve().parent
SAAR_DB_PATH = HERE / 'saar_mock' / 'saar_students_db.json'
RUNTIME_DIR = HERE / 'standalone_data'
RUNTIME_STATE_PATH = RUNTIME_DIR / 'housing_runtime_state.json'
UPLOADS_DIR = RUNTIME_DIR / 'uploads'
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def today_iso() -> str:
    return datetime.date.today().isoformat()


# ---------------------------------------------------------------------------
# Load SAAR JSON Database
# ---------------------------------------------------------------------------
def load_saar_db() -> dict:
    if SAAR_DB_PATH.exists():
        return json.loads(SAAR_DB_PATH.read_text(encoding='utf-8'))
    return {'meta': {}, 'students': {}}


SAAR_DB = load_saar_db()

# Geographic distance score table (out of 100 raw points before policy weight)
GOV_DISTANCE_RAW = {
    'حضرموت': 100.0, 'المهرة': 100.0, 'سقطرى': 100.0, 'شبوة': 96.0, 'عدن': 95.0,
    'أبين': 94.0, 'لحج': 93.0, 'تعز': 90.0, 'الحديدة': 88.0, 'الضالع': 86.0,
    'مأرب': 84.0, 'الجوف': 83.0, 'صعدة': 82.0, 'إب': 80.0, 'البيضاء': 78.0,
    'ريمة': 76.0, 'حجة': 75.0, 'ذمار': 68.0, 'المحويت': 65.0, 'عمران': 58.0,
    'صنعاء': 45.0, 'أمانة العاصمة': 15.0,
}

COLLEGE_PRIORITY_RAW = {
    'كلية الطب والعلوم الصحية': 100.0,
    'كلية طب الأسنان': 98.0,
    'كلية الصيدلة': 96.0,
    'كلية الحاسوب وتكنولوجيا المعلومات': 94.0,
    'كلية الهندسة': 94.0,
    'كلية البترول والموارد الطبيعية': 92.0,
    'كلية العلوم': 88.0,
    'كلية اللغات': 84.0,
    'كلية التجارة والاقتصاد': 82.0,
    'كلية الشريعة والقانون': 80.0,
}

STATUS_LABELS = {
    'SUBMITTED': 'مقدم — قيد تدقيق الهوية والوثائق',
    'DOCS_RETURNED': 'معاد للطالب — مطلوب استكمال/توضيح وثائق',
    'DOCS_VERIFIED': 'مكتمل تدقيق الهوية — بانتظار المفاضلة والأهلية',
    'MERIT_APPROVED': 'مقبول مبدئياً بالمفاضلة — محال للفحص الطبي',
    'WAITLISTED': 'مدرج في قائمة الانتظار التنافسية',
    'MEDICAL_REVIEW_REQUIRED': 'بانتظار استكمال فحوصات طبية إضافية',
    'SECURITY_PENDING': 'اجتاز الفحص الطبي — محال للموافقة الأمنية',
    'PAYMENT_PENDING': 'صدرت الموافقة الأمنية — بانتظار سداد حافظة سار',
    'PAYMENT_VERIFIED': 'مكتمل الشروط والسداد — بانتظار القبول النهائي',
    'FINAL_APPROVED': 'مقبول نهائياً — جاهز لتخصيص السرير',
    'BED_ALLOCATED': 'مسكّن ومكتمل (تم تخصيص السرير والبطاقة)',
    'REJECTED': 'مرفوض (قرار مسبب)',
}

DOC_STATUS_LABELS = {
    'PENDING': 'قيد المراجعة والتدقيق',
    'APPROVED': 'معتمدة ومطابقة',
    'REJECTED': 'مرفوضة — مطلوب صورة أوضح / استبدال',
    'REQUIRED_EXTRA': 'مستند إضافي مطلوب إرفاقه من الطالب',
}


def get_student_perms(base_accounts: dict) -> dict:
    sample_student = base_accounts.get('202610001', {})
    if sample_student and 'perms' in sample_student:
        return copy.deepcopy(sample_student['perms'])
    return {'can_student_portal': True}


# ---------------------------------------------------------------------------
# Persistent Runtime State
# ---------------------------------------------------------------------------
DEFAULT_STATE = {
    'next_app_id': 500,
    'next_doc_id': 2000,
    'next_ver_id': 5000,
    'next_med_id': 300,
    'next_sec_id': 300,
    'next_hafitha_id': 400,
    'next_res_id': 200,
    'next_card_id': 200,
    'next_notif_id': 1000,
    'registered_accounts': {},   # username -> account dict
    'applications': {},          # str(app_id) -> rich application dict
    'versions': {},              # str(ver_id) -> {'id', 'disk_name', 'original_filename', 'mime_type', 'uploaded_at'}
    'proposals': {},             # str(app_id) -> bed proposal dict
    'allocated_bed_ids': [],     # list of bed IDs allocated in runtime
    'residencies': [],           # list of runtime residency dicts
    'student_notifications': {}, # username -> list of notif dicts
    'student_ops': {},           # username -> {'leaves':[], 'late_permits':[], 'card_loss_reports':[], 'hosting_requests':[], 'transfer_requests':[], 'appeals':[]}
    'staff_notifications': [],   # list of staff notif dicts
    'audit_entries': [],         # list of audit log entries
}


def load_runtime_state() -> dict:
    if RUNTIME_STATE_PATH.exists():
        try:
            loaded = json.loads(RUNTIME_STATE_PATH.read_text(encoding='utf-8'))
            for k, v in DEFAULT_STATE.items():
                if k not in loaded:
                    loaded[k] = copy.deepcopy(v)
            return loaded
        except Exception:
            pass
    return copy.deepcopy(DEFAULT_STATE)


STATE = load_runtime_state()


def save_runtime_state():
    RUNTIME_STATE_PATH.write_text(json.dumps(STATE, ensure_ascii=False, indent=2), encoding='utf-8')


def _alloc_id(counter_key: str) -> int:
    val = int(STATE[counter_key])
    STATE[counter_key] = val + 1
    return val


def add_student_notif(uid: str, title: str, message: str, ntype: str = 'APPLICATION_STATUS'):
    nid = _alloc_id('next_notif_id')
    STATE['student_notifications'].setdefault(uid, []).insert(0, {
        'id': nid,
        'type': ntype,
        'type_display': 'تحديث طلب التسكين',
        'title': title,
        'message': message,
        'is_read': False,
        'created_at': now_iso(),
    })


def add_staff_notif(title: str, message: str, target_role: str = 'ADMISSIONS'):
    nid = _alloc_id('next_notif_id')
    STATE['staff_notifications'].insert(0, {
        'id': nid,
        'title': title,
        'message': message,
        'target_role': target_role,
        'is_read': False,
        'created_at': {'__dt__': now_iso()},
    })


def add_audit_entry(actor_name: str, actor_role: str, action_label: str, target_label: str, details: str):
    nid = _alloc_id('next_notif_id')
    STATE['audit_entries'].insert(0, {
        'id': nid,
        'actor_name': actor_name,
        'actor_role': actor_role,
        'action_display': action_label,
        'target_display': target_label,
        'details': details,
        'created_at': {'__dt__': now_iso()},
        'ip_address': '127.0.0.1',
    })


# ---------------------------------------------------------------------------
# SAAR Lookup Service
# ---------------------------------------------------------------------------
def lookup_saar_student(university_id: str, existing_accounts: dict) -> dict:
    uid = re.sub(r'\s+', '', str(university_id or ''))
    if not uid:
        return {'ok': False, 'error': 'يرجى إدخال رقم القيد الجامعي أولاً.'}

    rec = SAAR_DB.get('students', {}).get(uid)
    if not rec:
        return {
            'ok': False,
            'error': f'رقم القيد ({uid}) غير مقيد في قاعدة بيانات نظام سار المركزي لجامعة صنعاء. تأكد من صحة الرقم الجامعي.',
        }

    already_registered = (uid in existing_accounts) or (uid in STATE['registered_accounts'])
    has_app = any(a['student_university_id'] == uid for a in STATE['applications'].values())
    return {
        'ok': True,
        'already_registered': already_registered,
        'has_application': has_app,
        'data': copy.deepcopy(rec),
    }


def list_saar_directory_samples() -> dict:
    students = list(SAAR_DB.get('students', {}).values())
    registered_ids = set(STATE['registered_accounts'].keys()) | {
        a['student_university_id'] for a in STATE['applications'].values()
    }
    cs4 = []
    other_male = []
    female = []
    for s in students:
        item = {
            'university_id': s['university_id'],
            'full_name': s['full_name'],
            'college': s['college'],
            'department': s['department'],
            'major': s['major'],
            'level': s['level'],
            'gpa': s['gpa'],
            'study_system_display': s['study_system_display'],
            'governorate': s['governorate'],
            'gender': s['gender'],
            'is_registered': s['university_id'] in registered_ids,
        }
        if s.get('source') == 'CS4_BATCH_1448':
            cs4.append(item)
        elif s.get('is_female'):
            female.append(item)
        else:
            other_male.append(item)
    return {
        'cs4_batch': cs4,
        'multi_college_male': other_male,
        'multi_college_female': female,
        'meta': SAAR_DB.get('meta', {}),
    }


# ---------------------------------------------------------------------------
# File Upload Persistence
# ---------------------------------------------------------------------------
def save_uploaded_file(uploaded_file, prefix: str = 'doc') -> dict:
    ver_id = _alloc_id('next_ver_id')
    orig_name = getattr(uploaded_file, 'name', f'{prefix}.png') or f'{prefix}.png'
    safe_ext = pathlib.Path(orig_name).suffix.lower()
    if safe_ext not in {'.png', '.jpg', '.jpeg', '.webp', '.pdf', '.svg'}:
        safe_ext = '.png'
    disk_name = f"ver_{ver_id}_{secrets.token_hex(4)}{safe_ext}"
    disk_path = UPLOADS_DIR / disk_name
    content = uploaded_file.read()
    disk_path.write_bytes(content)
    mime_type, _ = mimetypes.guess_type(orig_name)
    if not mime_type:
        mime_type = 'application/pdf' if safe_ext == '.pdf' else 'image/png'

    ver_meta = {
        'id': ver_id,
        'pk': ver_id,
        'version_number': 1,
        'disk_name': disk_name,
        'file_path': f"uploads/{disk_name}",
        'original_filename': orig_name,
        'mime_type': mime_type,
        'file_size_bytes': len(content),
        'is_image': mime_type.startswith('image/'),
        'is_current': True,
        'uploaded_at': now_iso(),
    }
    STATE['versions'][str(ver_id)] = ver_meta
    return ver_meta


def get_version_file_path(version_id: int) -> tuple[pathlib.Path | None, str, str]:
    meta = STATE['versions'].get(str(version_id))
    if not meta:
        return None, '', ''
    fpath = UPLOADS_DIR / meta['disk_name']
    if not fpath.is_file():
        return None, '', ''
    return fpath, meta.get('mime_type', 'application/octet-stream'), meta.get('original_filename', fpath.name)


# ---------------------------------------------------------------------------
# Gate Status & Step Calculator (Enforces Strict Sequential Progression!)
# ---------------------------------------------------------------------------
def recompute_application_derived(app: dict):
    docs = app.get('doc_items', [])
    docs_ok = bool(docs) and all(d['status'] == 'APPROVED' for d in docs)
    has_returned_docs = any(d['status'] in {'REJECTED', 'REQUIRED_EXTRA'} for d in docs)

    med = app.get('medical_record')
    med_ok = bool(med and med.get('status') in {'FIT', 'FIT_CONDITIONAL'})

    sec = app.get('security_record')
    sec_ok = bool(sec and sec.get('status') == 'APPROVED')

    haf = app.get('hafitha_record')
    payment_ok = bool(haf and haf.get('status') == 'PAID')

    merit_ok = app.get('merit_approved', False)

    missing = []
    if not docs_ok:
        missing.append('اعتماد جميع وثائق إثبات الهوية والمرفقات (المرحلة 2)')
    if not merit_ok:
        missing.append('اجتياز المفاضلة والأهلية المبدئية (المرحلة 3)')
    if not med_ok:
        missing.append('اجتياز الفحص الطبي من مستشفى الجامعة (المرحلة 4)')
    if not sec_ok:
        missing.append('صدور الموافقة الأمنية من الحرس الجامعي (المرحلة 5)')
    if not payment_ok:
        missing.append('سداد ومزامنة حافظة رسوم سار المالية (المرحلة 6)')

    status = app['status']
    if status != 'REJECTED':
        if status == 'BED_ALLOCATED':
            step = 8
        elif status == 'FINAL_APPROVED':
            step = 7
        elif payment_ok and sec_ok and med_ok and merit_ok and docs_ok:
            status = 'PAYMENT_VERIFIED'
            step = 7
        elif sec_ok and med_ok and merit_ok and docs_ok:
            status = 'PAYMENT_PENDING'
            step = 6
        elif med_ok and merit_ok and docs_ok:
            status = 'SECURITY_PENDING'
            step = 5
        elif merit_ok and docs_ok:
            if med and med.get('status') == 'NEEDS_REVIEW':
                status = 'MEDICAL_REVIEW_REQUIRED'
            else:
                status = 'MERIT_APPROVED'
            step = 4
        elif docs_ok:
            if status != 'WAITLISTED':
                status = 'DOCS_VERIFIED'
            step = 3
        else:
            status = 'DOCS_RETURNED' if has_returned_docs else 'SUBMITTED'
            step = 2
        app['status'] = status
        app['current_step'] = step

    app['get_status_display'] = STATUS_LABELS.get(app['status'], app['status'])
    app['status_display'] = app['get_status_display']
    app['are_all_mandatory_documents_approved'] = docs_ok
    app['gate_status'] = {
        'ready': (docs_ok and merit_ok and med_ok and sec_ok and payment_ok),
        'missing': missing,
        'docs_ok': docs_ok,
        'merit_ok': merit_ok,
        'med_ok': med_ok,
        'sec_ok': sec_ok,
        'payment_ok': payment_ok,
    }


def _append_history(app: dict, from_st: str, to_st: str, actor_role: str, reason: str):
    app.setdefault('status_history', []).insert(0, {
        'id': _alloc_id('next_notif_id'),
        'from_status': from_st,
        'to_status': to_st,
        'to_status_display': STATUS_LABELS.get(to_st, to_st),
        'actor_role': actor_role,
        'reason': reason,
        'changed_at': now_iso(),
    })


# ---------------------------------------------------------------------------
# Stage 1: New Student Registration + Anti-Impersonation Identity Docs + Application
# ---------------------------------------------------------------------------
def register_student_and_create_application(
    uid: str,
    password: str,
    form_data: dict,
    files_dict: dict,
    base_accounts: dict,
) -> tuple[bool, str, dict | None]:
    lookup = lookup_saar_student(uid, base_accounts)
    if not lookup['ok']:
        return False, lookup['error'], None
    if lookup['already_registered']:
        return False, f'رقم القيد ({uid}) مسجل مسبقاً في منصة السكن؛ يمكنك تسجيل الدخول بكلمة مرورك.', None

    if len(password or '') < 6:
        return False, 'يجب ألا تقل كلمة المرور عن 6 خانات.', None

    f_id_front = files_dict.get('doc_id_front')
    f_id_back = files_dict.get('doc_id_back')
    f_selfie = files_dict.get('doc_selfie_with_id')
    if not (f_id_front and f_id_back and f_selfie):
        return (
            False,
            'يرجى إرفاق وثائق إثبات الهوية الإلزامية الثلاث: (صورة البطاقة الأمامية + الخلفية + صورة سيلفي واضحة مع البطاقة).',
            None,
        )

    saar = lookup['data']
    phone = (form_data.get('phone') or saar['phone']).strip()
    governorate = (form_data.get('governorate') or saar['governorate']).strip()
    address = (form_data.get('address') or saar['address']).strip()
    blood_type = (form_data.get('blood_type') or saar['blood_type']).strip()
    guardian_name = (form_data.get('guardian_name') or saar['guardian_name']).strip()
    guardian_rel = (form_data.get('guardian_relationship') or 'أب').strip()
    guardian_phone = (form_data.get('guardian_phone') or saar['guardian_phone']).strip()
    guardian_nid = (form_data.get('guardian_national_id') or saar['guardian_national_id']).strip()
    proxy_same = bool(form_data.get('proxy_is_guardian', True))
    proxy_name = guardian_name if proxy_same else (form_data.get('proxy_name') or guardian_name).strip()
    proxy_rel = guardian_rel if proxy_same else (form_data.get('proxy_relationship') or 'وكيل').strip()
    proxy_phone = guardian_phone if proxy_same else (form_data.get('proxy_phone') or guardian_phone).strip()
    proxy_nid = guardian_nid if proxy_same else (form_data.get('proxy_national_id') or guardian_nid).strip()

    # 1. Create student account
    name_parts = saar['full_name'].split()
    acc = {
        'id': 1000 + len(STATE['registered_accounts']) + 1,
        'username': uid,
        'password': password,
        'full_name': saar['full_name'],
        'first_name': name_parts[0] if name_parts else saar['full_name'],
        'last_name': name_parts[-1] if len(name_parts) > 1 else '',
        'get_full_name': saar['full_name'],
        'email': f"{uid}@su.edu.ye",
        'phone_number': phone,
        'national_id': saar['national_id'],
        'role': 'STUDENT',
        'roles': ['STUDENT'],
        'get_role_display': 'طالب مقيد (سار)',
        'get_roles_display': f"طالب — {saar['college']}",
        'branch_scope_display': saar['eligible_branch_name'],
        'building_scope_display': '',
        'must_change_password': False,
        'is_active': True,
        'is_superuser': False,
        'home_url': '/student/',
        'perms': get_student_perms(base_accounts),
    }
    STATE['registered_accounts'][uid] = acc

    # 2. Save uploaded verification documents
    app_id = _alloc_id('next_app_id')
    app_number = f"APP-2026-{app_id:05d}"

    doc_specs = [
        ('NATIONAL_ID', 'البطاقة الشخصية — الوجه الأمامي', f_id_front),
        ('NATIONAL_ID_BACK', 'البطاقة الشخصية — الوجه الخلفي', f_id_back),
        ('SELFIE_WITH_ID', 'صورة سيلفي حية للطالب مع البطاقة الشخصية (إثبات عدم انتحال الشخصية)', f_selfie),
    ]
    if files_dict.get('doc_uni_card'):
        doc_specs.append(('UNI_CARD', 'البطاقة الجامعية / إشعار القبول', files_dict['doc_uni_card']))

    doc_items = []
    for dtype, dtitle, fobj in doc_specs:
        ver_meta = save_uploaded_file(fobj, prefix=dtype.lower())
        doc_id = _alloc_id('next_doc_id')
        doc_items.append({
            'id': doc_id,
            'pk': doc_id,
            'application_id': app_id,
            'doc_type': dtype,
            'title': dtitle,
            'status': 'PENDING',
            'current_status': 'PENDING',
            'get_status_display': DOC_STATUS_LABELS['PENDING'],
            'status_display': DOC_STATUS_LABELS['PENDING'],
            'version': 1,
            'active_version': ver_meta,
            'has_file': True,
            'reject_reason': '',
            'uploaded_at': ver_meta['uploaded_at'],
        })

    branch_obj = {
        'id': saar['eligible_branch_id'],
        'pk': saar['eligible_branch_id'],
        'code': 'FEMALE_MAIN' if saar['is_female'] else 'MALE_MAIN',
        'name': saar['eligible_branch_name'],
        'branch_type': 'FEMALE' if saar['is_female'] else 'MALE',
    }

    app = {
        'id': app_id,
        'pk': app_id,
        'application_number': app_number,
        'application_type': 'FRESHMEN',
        'get_application_type_display': 'تسكين طالب مقيد عبر سار',
        'application_type_display': 'تسكين طالب مقيد عبر سار',
        'submission_channel': 'STUDENT_PORTAL',
        'get_submission_channel_display': 'التسجيل الإلكتروني المباشر المرتبط بنظام سار',
        'academic_year_id': 3,
        'academic_year': {'id': 3, 'name': '2026/2027م', 'freshmen_fee_amount': 45000.0},
        'academic_year_name': '2026/2027م',
        'branch_id': branch_obj['id'],
        'branch': branch_obj,
        'branch_name': branch_obj['name'],
        'student_university_id': uid,
        'university_id': uid,
        'student_national_id': saar['national_id'],
        'student_name': saar['full_name'],
        'gender': saar['gender'],
        'is_female': saar['is_female'],
        'birth_date': saar['birth_date'],
        'phone': phone,
        'governorate': governorate,
        'address': address,
        'blood_type': blood_type,
        'college_code': saar['college_code'],
        'enrollment_academic_year': saar['enrollment_academic_year'],
        'college': saar['college'],
        'department': saar['department'],
        'major': saar['major'],
        'level': saar['level'],
        'study_system': saar['study_system'],
        'study_system_display': saar['study_system_display'],
        'get_study_system_display': saar['study_system_display'],
        'gpa': saar['gpa'],
        'high_school_gpa': saar['high_school_gpa'],
        'enrollment_status': saar['enrollment_status'],
        'academic_snapshot': {
            'is_verified_from_saar': True,
            'synced_at': now_iso(),
            'department': saar['department'],
            'enrollment_academic_year': saar['enrollment_academic_year'],
        },
        'guardian_name': guardian_name,
        'guardian_relationship': guardian_rel,
        'guardian_phone': guardian_phone,
        'guardian_national_id': guardian_nid,
        'proxy_is_guardian': proxy_same,
        'proxy_name': proxy_name,
        'proxy_relationship': proxy_rel,
        'proxy_phone': proxy_phone,
        'proxy_national_id': proxy_nid,
        'status': 'SUBMITTED',
        'current_step': 2,
        'merit_approved': False,
        'merit_score': 0.0,
        'score_distance': 0.0,
        'score_gpa': 0.0,
        'score_college': 0.0,
        'score_system': 0.0,
        'saar_review_notes': 'تمت المطابقة الأكاديمية الفورية بنجاح من قاعدة بيانات نظام سار المركزي.',
        'rejection_reason': '',
        'submitted_at': now_iso(),
        'updated_at': now_iso(),
        'doc_items': doc_items,
        'medical_record': None,
        'medical_case': None,
        'security_record': None,
        'hafitha_record': None,
        'residency_id': None,
        'status_history': [],
    }

    _append_history(
        app,
        '',
        'SUBMITTED',
        'بوابة التسجيل الذاتي المرتبطة بسار',
        f'جلب السجل الأكاديمي من سار ({saar["college"]} - {saar["department"]} - {saar["level"]}) وإرفاق البطاقة الشخصية (أمام/خلف) وصورة السيلفي مع البطاقة.',
    )
    recompute_application_derived(app)
    STATE['applications'][str(app_id)] = app

    add_student_notif(
        uid,
        f'تم استلام طلب التسكين #{app_number} بنجاح',
        'تم التحقق من قيدك الأكاديمي عبر نظام سار واستلام صور البطاقة الشخصية والسيلفي. طلبك الآن في المرحلة (2 من 8): تدقيق الهوية والوثائق لدى لجنة القبول.',
    )
    add_staff_notif(
        f'طلب تسكين جديد #{app_number} — {saar["full_name"]} ({uid})',
        f'{saar["college"]} ({saar["department"]} — {saar["level"]}) بانتظار تدقيق صور البطاقة الشخصية والسيلفي.',
    )
    add_audit_entry(
        saar['full_name'],
        'طالب مستجد (بوابة سار)',
        'إنشاء حساب وتقديم طلب تسكين موثق بسار',
        f'{app_number} ({uid})',
        f'مطابقة آلية مع سار + رفع 3 وثائق إثبات هوية ومنع انتحال الشخصية.',
    )
    save_runtime_state()
    return True, app_number, acc


# ---------------------------------------------------------------------------
# Stage 2 Actions: Verify Docs / Reject for Clearer Image / Request Extra Proof / Student Re-upload
# ---------------------------------------------------------------------------
def find_doc_and_app(doc_id: int) -> tuple[dict | None, dict | None]:
    for app in STATE['applications'].values():
        for doc in app.get('doc_items', []):
            if int(doc['id']) == int(doc_id):
                return app, doc
    return None, None


def staff_verify_document(doc_id: int, action: str, reject_reason: str, actor_name: str, actor_role: str) -> tuple[bool, str, int | None]:
    app, doc = find_doc_and_app(doc_id)
    if not app or not doc:
        return False, 'لم يتم العثور على الوثيقة المطلوبة.', None

    prev_status = app['status']
    uid = app['student_university_id']

    if action == 'approve':
        if not doc.get('has_file') or not doc.get('active_version'):
            return False, 'لا يمكن اعتماد مستند لم يقم الطالب برفع ملفه بعد.', app['id']
        doc['status'] = 'APPROVED'
        doc['current_status'] = 'APPROVED'
        doc['get_status_display'] = DOC_STATUS_LABELS['APPROVED']
        doc['status_display'] = DOC_STATUS_LABELS['APPROVED']
        doc['reject_reason'] = ''
        recompute_application_derived(app)
        if app['status'] == 'DOCS_VERIFIED' and prev_status != 'DOCS_VERIFIED':
            _append_history(
                app,
                prev_status,
                'DOCS_VERIFIED',
                actor_role,
                f'اكتمال تدقيق واعتماد كافة وثائق الهوية والمرفقات بواسطة ({actor_name})؛ الطلب جاهز الآن للمرحلة 3 (المفاضلة والأهلية).',
            )
            add_student_notif(
                uid,
                'تم اعتماد كافة وثائق الهوية الخاصة بك ✓',
                f'اعتمدت لجنة القبول كافة وثائق طلبك #{app["application_number"]} وانتقل الطلب للمرحلة (3 من 8): المفاضلة والأهلية.',
            )
        add_audit_entry(actor_name, actor_role, 'اعتماد وثيقة هوية/تسكين', f'{app["application_number"]} - {doc["title"]}', 'وثيقة مطابقة ومعتمدة.')
        save_runtime_state()
        return True, f'تم اعتماد الوثيقة «{doc["title"]}» بنجاح ✓', app['id']

    elif action == 'reject':
        reason = (reject_reason or 'الصورة المرفقة غير واضحة؛ يرجى رفع صورة عالية الوضوح تظهر فيها كافة البيانات.').strip()
        doc['status'] = 'REJECTED'
        doc['current_status'] = 'REJECTED'
        doc['get_status_display'] = DOC_STATUS_LABELS['REJECTED']
        doc['status_display'] = DOC_STATUS_LABELS['REJECTED']
        doc['reject_reason'] = reason
        # Reset downstream merit if not finalized
        recompute_application_derived(app)
        _append_history(
            app,
            prev_status,
            'DOCS_RETURNED',
            actor_role,
            f'إعادة الوثيقة «{doc["title"]}» للطالب لاستبدالها بصورة أوضح — السبب: {reason}',
        )
        add_student_notif(
            uid,
            f'مطلوب تحديث وثيقة في طلبك #{app["application_number"]}',
            f'طلبت لجنة القبول إعادة رفع «{doc["title"]}». الملاحظة: ({reason}). يرجى الدخول لصفحة الوثائق ورفع الصورة الأوضح للمتابعة.',
        )
        add_audit_entry(actor_name, actor_role, 'رفض وثيقة وطلب صورة أوضح', f'{app["application_number"]} - {doc["title"]}', reason)
        save_runtime_state()
        return True, f'تم إرجاع الوثيقة «{doc["title"]}» إلى الطالب مع إرسال إشعار فوري بطلب صورة أوضح.', app['id']

    return False, 'إجراء غير معروف على الوثيقة.', app['id']


def staff_request_extra_document(app_id: int, doc_title: str, instructions: str, actor_name: str, actor_role: str) -> tuple[bool, str]:
    app = STATE['applications'].get(str(app_id))
    if not app:
        return False, 'الطلب غير موجود ضمن الطلبات التفاعلية.'
    if app['status'] in {'FINAL_APPROVED', 'BED_ALLOCATED', 'REJECTED'}:
        return False, 'لا يمكن طلب وثائق إضافية بعد إغلاق مسار القبول النهائي.'

    title = (doc_title or '').strip()
    note = (instructions or 'يرجى إرفاق هذا المستند الإضافي لاستكمال التحقق من الطلب.').strip()
    if not title:
        return False, 'يرجى تحديد اسم الإثبات أو المستند الإضافي المطلوب.'

    prev_status = app['status']
    doc_id = _alloc_id('next_doc_id')
    app['doc_items'].append({
        'id': doc_id,
        'pk': doc_id,
        'application_id': app['id'],
        'doc_type': 'EXTRA_PROOF',
        'title': f'طلب إضافي: {title}',
        'status': 'REQUIRED_EXTRA',
        'current_status': 'REQUIRED_EXTRA',
        'get_status_display': DOC_STATUS_LABELS['REQUIRED_EXTRA'],
        'status_display': DOC_STATUS_LABELS['REQUIRED_EXTRA'],
        'version': 0,
        'active_version': None,
        'has_file': False,
        'reject_reason': note,
        'uploaded_at': now_iso(),
    })
    recompute_application_derived(app)
    _append_history(
        app,
        prev_status,
        'DOCS_RETURNED',
        actor_role,
        f'طلب مستند/إثبات إضافي من الطالب: «{title}» — التوجيه: {note}',
    )
    add_student_notif(
        app['student_university_id'],
        f'طلب مستند إضافي لاستكمال طلب التسكين #{app["application_number"]}',
        f'طلبت الإدارة إرفاق المستند الإضافي التالي: «{title}» — الملاحظة: ({note}). لن ينتقل طلبك للمرحلة التالية حتى رفعه واعتماده.',
    )
    add_audit_entry(actor_name, actor_role, 'طلب إثبات/مستند إضافي من الطالب', f'{app["application_number"]} - {title}', note)
    save_runtime_state()
    return True, f'تم إرسال طلب المستند الإضافي «{title}» إلى الطالب وتعليق الانتقال للمرحلة التالية حتى استيفائه ✓'


def upload_document_replacement(doc_id: int, uploaded_file, actor_name: str, is_student: bool = True) -> tuple[bool, str, int | None]:
    app, doc = find_doc_and_app(doc_id)
    if not app or not doc:
        return False, 'لم يتم العثور على سجل الوثيقة.', None
    if not uploaded_file:
        return False, 'يرجى اختيار ملف الصورة أو الـ PDF أولاً.', app['id']

    prev_status = app['status']
    ver_meta = save_uploaded_file(uploaded_file, prefix=doc['doc_type'].lower())
    new_ver_num = int(doc.get('version', 0)) + 1
    ver_meta['version_number'] = new_ver_num

    doc['version'] = new_ver_num
    doc['active_version'] = ver_meta
    doc['has_file'] = True
    doc['status'] = 'PENDING'
    doc['current_status'] = 'PENDING'
    doc['get_status_display'] = f"{DOC_STATUS_LABELS['PENDING']} (إصدار محدث v{new_ver_num})"
    doc['status_display'] = doc['get_status_display']
    doc['reject_reason'] = ''
    doc['uploaded_at'] = ver_meta['uploaded_at']

    recompute_application_derived(app)
    _append_history(
        app,
        prev_status,
        app['status'],
        'الطالب المتقدم' if is_student else 'موظف القبول والتدقيق',
        f'رفع الإصدار (v{new_ver_num}) من الوثيقة «{doc["title"]}» وإعادتها للتدقيق.',
    )
    if is_student:
        add_staff_notif(
            f'استيفاء وثيقة محدثة في الطلب #{app["application_number"]}',
            f'قام الطالب {app["student_name"]} ({app["student_university_id"]}) برفع الإصدار v{new_ver_num} من «{doc["title"]}».',
        )
    save_runtime_state()
    return True, f'تم رفع الملف المحدث للوثيقة «{doc["title"]}» (الإصدار v{new_ver_num}) بنجاح وهو الآن قيد مراجعة لجنة القبول ✓', app['id']


# ---------------------------------------------------------------------------
# Stage 3 Action: Merit Calculation & Initial Eligibility Approval
# ---------------------------------------------------------------------------
def compute_merit_for_app(app: dict) -> dict:
    # Weights: Distance 40%, GPA 35%, College 15%, Study System 10%
    dist_raw = GOV_DISTANCE_RAW.get(app.get('governorate', ''), 70.0)
    gpa_raw = float(app.get('gpa') or 80.0)
    col_raw = COLLEGE_PRIORITY_RAW.get(app.get('college', ''), 82.0)
    sys_raw = 100.0 if app.get('study_system') == 'GENERAL' else 60.0

    s_dist = round(dist_raw * 0.40, 2)
    s_gpa = round(gpa_raw * 0.35, 2)
    s_col = round(col_raw * 0.15, 2)
    s_sys = round(sys_raw * 0.10, 2)
    total = round(s_dist + s_gpa + s_col + s_sys, 2)
    app['score_distance'] = s_dist
    app['score_gpa'] = s_gpa
    app['score_college'] = s_col
    app['score_system'] = s_sys
    app['merit_score'] = total
    return {'total': total, 'distance': s_dist, 'gpa': s_gpa, 'college': s_col, 'system': s_sys}


def approve_merit_stage(app_id: int, actor_name: str, actor_role: str) -> tuple[bool, str]:
    app = STATE['applications'].get(str(app_id))
    if not app:
        return False, 'الطلب غير موجود.'
    recompute_application_derived(app)
    if not app['gate_status']['docs_ok']:
        return False, 'لا يمكن الانتقال للمرحلة 3 (المفاضلة والأهلية) قبل اعتماد كافة وثائق الهوية والمرفقات أولاً!'
    if app['merit_approved']:
        return True, 'تم اعتماد المفاضلة والأهلية لهذا الطلب مسبقاً.'

    prev_status = app['status']
    scores = compute_merit_for_app(app)
    app['merit_approved'] = True
    recompute_application_derived(app)
    _append_history(
        app,
        prev_status,
        'MERIT_APPROVED',
        actor_role,
        f'اعتماد الأهلية والمفاضلة بمجموع ({scores["total"]} نقطة) وإحالة الطالب آلياً للفحص الطبي بمستشفى الجامعة.',
    )
    add_student_notif(
        app['student_university_id'],
        f'تم قبولك مبدئياً بالمفاضلة ({scores["total"]} نقطة) — المرحلة 4: الفحص الطبي',
        f'اجتاز طلبك #{app["application_number"]} مرحلة المفاضلة بنجاح وتمت إحالتك إلكترونياً إلى مستشفى الكويت الجامعي لإجراء الفحص الطبي.',
    )
    add_audit_entry(actor_name, actor_role, 'اعتماد المفاضلة والأهلية المبدئية', app['application_number'], f'النقاط: {scores["total"]}')
    save_runtime_state()
    return True, f'تم احتساب نقاط المفاضلة ({scores["total"]} نقطة) واعتماد القبول المبدئي وإحالة الطالب لبوابة الفحص الطبي ✓'


def run_batch_merit_for_branch(branch_id: int | None, actor_name: str, actor_role: str) -> int:
    count = 0
    for app in STATE['applications'].values():
        recompute_application_derived(app)
        if branch_id and int(app['branch_id']) != int(branch_id):
            continue
        if app['gate_status']['docs_ok'] and not app['merit_approved'] and app['status'] != 'REJECTED':
            approve_merit_stage(app['id'], actor_name, actor_role)
            count += 1
    return count


# ---------------------------------------------------------------------------
# Stage 4 Action: Hospital Medical Examination
# ---------------------------------------------------------------------------
MED_STATUS_LABELS = {
    'FIT': 'لائق طبياً للسكن الجماعي',
    'FIT_CONDITIONAL': 'لائق بشروط ومراعاة مكانية',
    'NEEDS_REVIEW': 'يحتاج مراجعة وفحوصات إضافية',
    'UNFIT': 'غير لائق طبياً للسكن الجماعي',
}


def record_medical_decision(
    app_id: int,
    med_status: str,
    hospital_name: str,
    directive: str,
    notes: str,
    doctor_name: str,
) -> tuple[bool, str]:
    app = STATE['applications'].get(str(app_id))
    if not app:
        return False, 'الطلب غير موجود ضمن الإحالات الطبية النشطة.'
    recompute_application_derived(app)
    if not (app['gate_status']['docs_ok'] and app['merit_approved']):
        return False, 'لا يمكن إجراء الفحص الطبي قبل استكمال تدقيق الوثائق والمفاضلة المبدئية!'

    prev_status = app['status']
    med_id = _alloc_id('next_med_id')
    status_label = MED_STATUS_LABELS.get(med_status, med_status)
    med_case = {
        'id': med_id,
        'application_id': app['id'],
        'current_status': med_status,
        'requires_special_accommodation': (med_status == 'FIT_CONDITIONAL' or bool(directive)),
        'accommodation_directive': directive or '',
        'get_current_status_display': status_label,
    }
    med_rec = {
        'id': med_id,
        'pk': med_id,
        'result_number': med_id,
        'status': med_status,
        'get_status_display': status_label,
        'hospital_name': hospital_name or 'مستشفى الكويت الجامعي',
        'doctor_name': doctor_name or 'د. عصام المجاهد',
        'notes': notes or status_label,
        'examined_at': {'__dt__': now_iso()},
        'medical_case': med_case,
        'application': {
            'id': app['id'],
            'student_name': app['student_name'],
            'student_university_id': app['student_university_id'],
            'application_number': app['application_number'],
        },
    }
    app['medical_case'] = med_case
    app['medical_record'] = med_rec

    if med_status == 'UNFIT':
        app['status'] = 'REJECTED'
        app['rejection_reason'] = f'قرار اللجنة الطبية ({med_rec["hospital_name"]}): غير لائق طبياً للسكن الجماعي.'
        recompute_application_derived(app)
        _append_history(app, prev_status, 'REJECTED', 'طبيب مستشفى الجامعة', app['rejection_reason'])
        add_student_notif(app['student_university_id'], 'نتيجة الفحص الطبي', app['rejection_reason'])
    elif med_status == 'NEEDS_REVIEW':
        recompute_application_derived(app)
        _append_history(app, prev_status, 'MEDICAL_REVIEW_REQUIRED', 'طبيب مستشفى الجامعة', f'طلب استكمال فحوصات طبية إضافية: {notes}')
        add_student_notif(
            app['student_university_id'],
            'مطلوب مراجعة مستشفى الجامعة لاستكمال الفحص الطبي',
            f'سجل الطبيب المختص ملاحظة على فحصك الطبي: ({notes or "يرجى مراجعة عيادة السكن بالمستشفى"}).',
        )
    else:
        recompute_application_derived(app)
        _append_history(
            app,
            prev_status,
            'SECURITY_PENDING',
            'طبيب مستشفى الجامعة',
            f'اعتماد النتيجة الطبية ({status_label}) وإحالة الملف آلياً لبوابة المراجعة الأمنية (الحرس الجامعي).',
        )
        add_student_notif(
            app['student_university_id'],
            'اجتزت الفحص الطبي بنجاح ✓ — المرحلة 5: المراجعة الأمنية',
            f'تم اعتماد لياقتك الطبية ({status_label}) وإحالة ملفك إلكترونياً لإدارة أمن الحرس الجامعي.',
        )

    add_audit_entry(doctor_name, 'مستشفى الجامعة', 'اعتماد قرار الفحص الطبي', app['application_number'], status_label)
    save_runtime_state()
    return True, f'تم تسجيل النتيجة الطبية ({status_label}) للطالب ({app["student_name"]}) بنجاح ✓'


# ---------------------------------------------------------------------------
# Stage 5 Action: University Guard Security Clearance (+ Auto-Issue SAAR Fee Voucher)
# ---------------------------------------------------------------------------
SEC_STATUS_LABELS = {
    'APPROVED': 'موافقة أمنية معتمدة',
    'RETURNED': 'معاد لاستكمال التحقق والوثائق',
    'REJECTED': 'رفض أمني مسبب',
}


def record_security_decision(
    app_id: int,
    sec_status: str,
    notes: str,
    officer_name: str,
) -> tuple[bool, str]:
    app = STATE['applications'].get(str(app_id))
    if not app:
        return False, 'الطلب غير موجود ضمن الإحالات الأمنية.'
    recompute_application_derived(app)
    if not app['gate_status']['med_ok']:
        return False, 'لا يمكن البت الأمني قبل اجتياز الفحص الطبي في مستشفى الجامعة أولاً!'

    prev_status = app['status']
    sec_id = _alloc_id('next_sec_id')
    sec_label = SEC_STATUS_LABELS.get(sec_status, sec_status)
    sec_rec = {
        'id': sec_id,
        'pk': sec_id,
        'decision_number': sec_id,
        'status': sec_status,
        'get_status_display': sec_label,
        'officer_name': officer_name or 'م. ناصر الزبيري',
        'reason_and_notes': notes or sec_label,
        'reviewed_at': {'__dt__': now_iso()},
        'application': {
            'id': app['id'],
            'student_name': app['student_name'],
            'student_university_id': app['student_university_id'],
            'application_number': app['application_number'],
            'college': app['college'],
            'branch': app['branch'],
        },
    }
    app['security_record'] = sec_rec

    if sec_status == 'APPROVED':
        # Auto-issue SAAR Fee Voucher upon security clearance!
        if not app.get('hafitha_record'):
            hid = _alloc_id('next_hafitha_id')
            exp_date = (datetime.date.today() + datetime.timedelta(days=10)).isoformat()
            app['hafitha_record'] = {
                'id': hid,
                'pk': hid,
                'application_id': app['id'],
                'voucher_purpose': 'FRESHMEN',
                'get_voucher_purpose_display': 'رسوم تسكين طالب مقيد (سار)',
                'hafitha_number': f"SAAR-26-{app['student_university_id']}-01",
                'amount': 45000.0,
                'status': 'UNPAID',
                'get_status_display': 'صادرة من سار — بانتظار السداد',
                'status_display': 'صادرة من سار — بانتظار السداد',
                'payment_channel': 'كريمي جوال / فروع مصرف الكريمي / CAC Bank (سار)',
                'saar_transaction_ref': '',
                'issued_at': {'__dt__': now_iso()},
                'expires_at': {'__date__': exp_date},
                'expires_at_str': exp_date,
                'paid_at': None,
                'last_synced_at': {'__dt__': now_iso()},
                'exception_receipt_path': '',
                'exception_receipt_ver_id': None,
                'exception_receipt_notes': '',
            }
        recompute_application_derived(app)
        haf_no = app['hafitha_record']['hafitha_number']
        _append_history(
            app,
            prev_status,
            'PAYMENT_PENDING',
            'إدارة أمن الحرس الجامعي',
            f'اعتماد الموافقة الأمنية وفتح المرحلة 6: جلب حافظة رسوم السكن من نظام سار برقم ({haf_no}).',
        )
        add_student_notif(
            app['student_university_id'],
            f'صدرت الموافقة الأمنية وحافظة رسوم سار ({haf_no}) — المرحلة 6',
            f'تم اعتماد موافقتك الأمنية وصدرت حافظة رسوم السكن بمبلغ (45,000 ر.ي). يمكنك الآن تأكيد/مزامنة السداد من تبويب «الوثائق والحافظة».',
        )
        save_runtime_state()
        return True, f'تم اعتماد الموافقة الأمنية للطالب ({app["student_name"]}) وإصدار حافظة رسوم سار ({haf_no}) تلقائياً ✓'

    elif sec_status == 'RETURNED':
        # Add an extra document requirement from security so student can respond!
        app['security_record'] = None
        staff_request_extra_document(
            app['id'],
            'إثبات هوية/مرفق أمني أوضح بناءً على ملاحظة الحرس الجامعي',
            notes or 'يرجى إرفاق صورة أوضح للهوية الشخصية للمطابقة الأمنية.',
            officer_name,
            'إدارة أمن الحرس الجامعي',
        )
        return True, f'تمت إعادة المعاملة للطالب لاستكمال الملاحظة الأمنية ({notes}).'

    else:
        app['status'] = 'REJECTED'
        app['rejection_reason'] = f'قرار إدارة أمن الحرس الجامعي: {notes or "عدم الموافقة الأمنية"}'
        recompute_application_derived(app)
        _append_history(app, prev_status, 'REJECTED', 'إدارة أمن الحرس الجامعي', app['rejection_reason'])
        add_student_notif(app['student_university_id'], 'قرار المراجعة الأمنية', app['rejection_reason'])
        save_runtime_state()
        return True, f'تم تسجيل القرار الأمني (رفض مسبب) للطلب #{app["application_number"]}.'


# ---------------------------------------------------------------------------
# Stage 6 Action: SAAR Fee Voucher Payment Sync / Exception Paper Receipt
# ---------------------------------------------------------------------------
def find_app_by_hafitha(hafitha_id: int) -> dict | None:
    for app in STATE['applications'].values():
        haf = app.get('hafitha_record')
        if haf and int(haf['id']) == int(hafitha_id):
            return app
    return None


def confirm_hafitha_payment(hafitha_id: int, actor_name: str, actor_role: str, channel_note: str = '') -> tuple[bool, str]:
    app = find_app_by_hafitha(hafitha_id)
    if not app:
        return False, 'لم يتم العثور على الحافظة المطلوبة.'
    recompute_application_derived(app)
    if not app['gate_status']['sec_ok']:
        return False, 'لا يمكن تأكيد السداد قبل اجتياز الموافقة الأمنية.'

    prev_status = app['status']
    haf = app['hafitha_record']
    tx_ref = f"SAAR-TX-{haf['id']}-{secrets.token_hex(3).upper()}"
    haf['status'] = 'PAID'
    haf['get_status_display'] = 'مسددة ومؤكدة رسمياً من سار'
    haf['status_display'] = 'مسددة ومؤكدة رسمياً من سار'
    haf['saar_transaction_ref'] = tx_ref
    haf['paid_at'] = {'__dt__': now_iso()}
    haf['last_synced_at'] = {'__dt__': now_iso()}
    if channel_note:
        haf['payment_channel'] = channel_note

    recompute_application_derived(app)
    _append_history(
        app,
        prev_status,
        'PAYMENT_VERIFIED',
        actor_role,
        f'تأكيد ومزامنة سداد حافظة سار ({haf["hafitha_number"]}) بالمرجع ({tx_ref})؛ اكتملت جميع الشروط الأربعة والطلب جاهز لاعتماد القبول النهائي.',
    )
    add_student_notif(
        app['student_university_id'],
        f'تم تأكيد سداد حافظة سار ({haf["hafitha_number"]}) ✓ — المرحلة 7',
        f'تمت مزامنة سداد رسوم السكن برقم مرجعي ({tx_ref}). اكتملت جميع متطلبات طلبك وهو الآن جاهز لاعتماد القبول النهائي وتخصيص السرير.',
    )
    add_staff_notif(
        f'اكتمال شروط القبول النهائي للطلب #{app["application_number"]}',
        f'سدد الطالب {app["student_name"]} حافظة سار ({tx_ref}) وأصبح جاهزاً لاعتماد القبول النهائي.',
    )
    add_audit_entry(actor_name, actor_role, 'تأكيد سداد حافظة رسوم سار', haf['hafitha_number'], f'المرجع: {tx_ref}')
    save_runtime_state()
    return True, f'تمت مزامنة وتأكيد سداد الحافظة ({haf["hafitha_number"]}) من نظام سار بنجاح (مرجع العملية: {tx_ref}) ✓'


def upload_hafitha_exception_receipt(hafitha_id: int, receipt_file, notes: str, actor_name: str) -> tuple[bool, str]:
    app = find_app_by_hafitha(hafitha_id)
    if not app:
        return False, 'الحافظة غير موجودة.'
    haf = app['hafitha_record']
    if receipt_file:
        ver = save_uploaded_file(receipt_file, prefix='receipt')
        haf['exception_receipt_ver_id'] = ver['id']
        haf['exception_receipt_path'] = ver['file_path']
    else:
        haf['exception_receipt_path'] = 'uploaded_receipt_note'
    haf['exception_receipt_notes'] = (notes or 'سند إيداع بنكي مرفق للمطابقة').strip()
    haf['last_synced_at'] = {'__dt__': now_iso()}
    add_staff_notif(
        f'إيصال سداد ورقي مرفق للحافظة {haf["hafitha_number"]}',
        f'أرفق {actor_name} إيصال سداد للمطابقة في الطلب #{app["application_number"]} ({haf["exception_receipt_notes"]}).',
    )
    save_runtime_state()
    return True, f'تم حفظ وإرفاق إيصال السداد الورقي للحافظة ({haf["hafitha_number"]}) بنجاح؛ بانتظار تأكيد المطابقة المالية ✓'


# ---------------------------------------------------------------------------
# Stage 7 Action: Issue Final Admission Approval
# ---------------------------------------------------------------------------
def issue_final_admission_approval(app_id: int, actor_name: str, actor_role: str) -> tuple[bool, str]:
    app = STATE['applications'].get(str(app_id))
    if not app:
        return False, 'الطلب غير موجود.'
    recompute_application_derived(app)
    if not app['gate_status']['ready']:
        missing_txt = '، '.join(app['gate_status']['missing'])
        return False, f'لا يمكن اعتماد القبول النهائي قبل إنجاز المراحل السابقة بالترتيب! المتبقي: ({missing_txt}).'

    prev_status = app['status']
    app['status'] = 'FINAL_APPROVED'
    app['current_step'] = 7
    app['get_status_display'] = STATUS_LABELS['FINAL_APPROVED']
    app['status_display'] = STATUS_LABELS['FINAL_APPROVED']
    _append_history(
        app,
        prev_status,
        'FINAL_APPROVED',
        actor_role,
        f'اعتماد القبول النهائي الموثق بواسطة ({actor_name}) بعد التحقق من استيفاء جميع المراحل المتسلسلة (الوثائق + المفاضلة + الطبي + الأمني + السداد).',
    )
    add_student_notif(
        app['student_university_id'],
        f'مبارك! تم اعتماد قبولك النهائي في السكن الجامعي (#{app["application_number"]})',
        'تمت إحالة ملفك إلى وحدة التسكين ونظم المعلومات لتخصيص المبنى والغرفة والسرير وإصدار بطاقة السكن.',
    )
    add_audit_entry(actor_name, actor_role, 'اعتماد القبول النهائي الموثق', app['application_number'], 'جاهز لتخصيص السرير.')
    save_runtime_state()
    return True, f'تم اعتماد القبول النهائي الموثق للطالب ({app["student_name"]}) وإحالته إلى مصفوفة تخصيص الأسرة ✓'


# ---------------------------------------------------------------------------
# Stage 8 Actions: Enriched Beds Catalog, Auto Proposal, Atomic Allocation, Check-in
# ---------------------------------------------------------------------------
def get_enriched_available_beds(raw_beds: list[dict]) -> list[dict]:
    allocated_set = {int(x) for x in STATE.get('allocated_bed_ids', [])}
    enriched = []
    for b in copy.deepcopy(raw_beds):
        if int(b['id']) in allocated_set:
            continue
        rm = b.setdefault('room', {})
        bld_id = rm.get('building_id', 1)
        flr_id = rm.get('floor_id', 1)
        if 'building' not in rm:
            is_fem_bld = (int(bld_id) >= 3)
            rm['building'] = {
                'id': bld_id,
                'branch_id': 2 if is_fem_bld else 1,
                'name': 'مبنى الزهراء (أ) - طالبات' if is_fem_bld else ('مبنى الفاروق (أ)' if int(bld_id) == 1 else 'مبنى الزبيري (ب)'),
            }
        if 'floor' not in rm:
            rm['floor'] = {'id': flr_id, 'floor_number': ((int(flr_id) - 1) % 4) + 1}
        enriched.append(b)

    # Ensure Female branch (branch_id=2) also has vacant beds ready if not in raw_beds
    if not any(b['room']['building']['branch_id'] == 2 for b in enriched):
        for idx, (rnum, bnum, flr) in enumerate([('101', 'B1', 1), ('101', 'B2', 1), ('204', 'B1', 2), ('204', 'B3', 2)], start=901):
            if idx in allocated_set:
                continue
            enriched.append({
                'id': idx,
                'pk': idx,
                'bed_number': bnum,
                'status': 'AVAILABLE',
                'get_status_display': 'شاغر ومتاح',
                'room_id': idx,
                'room': {
                    'id': idx,
                    'room_number': rnum,
                    'capacity': 4,
                    'building_id': 3,
                    'floor_id': flr,
                    'building': {'id': 3, 'branch_id': 2, 'name': 'مبنى الزهراء (أ) - طالبات'},
                    'floor': {'id': flr, 'floor_number': flr},
                },
            })
    return enriched


def generate_bed_proposal(app_id: int, available_beds: list[dict]) -> tuple[bool, str]:
    app = STATE['applications'].get(str(app_id))
    if not app or app['status'] != 'FINAL_APPROVED':
        return False, 'الطلب غير جاهز لتخصيص السرير بعد.'
    branch_beds = [b for b in available_beds if int(b['room']['building']['branch_id']) == int(app['branch_id'])]
    if not branch_beds:
        return False, 'لا توجد أسرة شاغرة في فرع الطالب حالياً.'

    needs_ground = bool(app.get('medical_case') and app['medical_case'].get('requires_special_accommodation'))
    chosen = None
    if needs_ground:
        chosen = next((b for b in branch_beds if int(b['room']['floor']['floor_number']) == 1), None)
    if not chosen:
        chosen = branch_beds[0]

    explanation = (
        'تخصيص طابق أول استجابةً لتوجيه المراعاة الطبية من مستشفى الجامعة'
        if needs_ground else f'توزيع قاعدي متوازن ضمن ({app["branch"]["name"]}) لنفس الكلية والمستوى'
    )
    STATE['proposals'][str(app_id)] = {
        'proposed_bed_id': chosen['id'],
        'proposed_bed': chosen,
        'rule_explanation': explanation,
    }
    save_runtime_state()
    return True, f'تم توليد المقترح الآلي: {chosen["room"]["building"]["name"]} — غرفة ({chosen["room"]["room_number"]}) — سرير ({chosen["bed_number"]}) ✓'


def allocate_bed_to_app(
    app_id: int,
    bed_id: int,
    override_reason: str,
    available_beds: list[dict],
    actor_name: str,
) -> tuple[bool, str]:
    app = STATE['applications'].get(str(app_id))
    if not app:
        return False, 'الطلب غير موجود.'
    if app['status'] != 'FINAL_APPROVED':
        return False, 'لا يمكن تخصيص سرير قبل اعتماد القبول النهائي (المرحلة 7)!'

    chosen = next((b for b in available_beds if int(b['id']) == int(bed_id)), None)
    if not chosen:
        return False, 'السرير المختار غير متاح حالياً.'

    res_id = _alloc_id('next_res_id')
    card_id = _alloc_id('next_card_id')
    card_num = f"CARD-26-{card_id:05d}"
    barcode = f"SU-{app['student_university_id']}-V1"

    bld = chosen['room']['building']
    rm = chosen['room']

    res_obj = {
        'id': res_id,
        'pk': res_id,
        'application_id': app['id'],
        'student_university_id': app['student_university_id'],
        'student_name': app['student_name'],
        'academic_year': {'id': 3, 'name': '2026/2027م'},
        'branch_id': app['branch_id'],
        'branch': app['branch'],
        'building': bld,
        'room': rm,
        'bed': {'id': chosen['id'], 'bed_number': chosen['bed_number'], 'status': 'OCCUPIED'},
        'status': 'PENDING_CHECKIN',
        'get_status_display': 'بانتظار توقيع محضر الاستلام',
        'checkin_record': None,
        'personal_items': {'__manager__': True, 'items': []},
        'card_record': {
            'id': card_id,
            'pk': card_id,
            'card_number': card_num,
            'student_barcode': barcode,
            'status': 'ACTIVE',
            'get_status_display': 'بطاقة سارية ومعتمدة',
            'get_issue_type_display': 'إصدار أول',
            'issued_at': {'__dt__': now_iso()},
            'custom_title': 'بطاقة إقامة سكنية — جامعة صنعاء',
        },
        'created_at': {'__dt__': now_iso()},
    }

    STATE['residencies'].insert(0, res_obj)
    STATE['allocated_bed_ids'].append(int(chosen['id']))
    STATE['proposals'].pop(str(app_id), None)

    app['status'] = 'BED_ALLOCATED'
    app['current_step'] = 8
    app['get_status_display'] = STATUS_LABELS['BED_ALLOCATED']
    app['status_display'] = STATUS_LABELS['BED_ALLOCATED']
    app['residency_id'] = res_id
    _append_history(
        app,
        'FINAL_APPROVED',
        'BED_ALLOCATED',
        'وحدة التسكين ونظم المعلومات',
        f'تخصيص السرير ({chosen["bed_number"]}) في {bld["name"]} — غرفة ({rm["room_number"]}) وإصدار بطاقة السكن ({card_num}).',
    )
    add_student_notif(
        app['student_university_id'],
        f'تم تخصيص غرفتك وسريرك وإصدار بطاقة السكن ({card_num}) 🎉',
        f'تم تسكينك في ({bld["name"]} — غرفة {rm["room_number"]} — سرير {chosen["bed_number"]}). توجه لمشرف المبنى لاستلام المفتاح وتوقيع محضر الاستلام.',
    )
    add_audit_entry(actor_name, 'وحدة التسكين ونظم المعلومات', 'تخصيص سرير وإصدار بطاقة سكن', app['application_number'], f'{bld["name"]} غرفة {rm["room_number"]} سرير {chosen["bed_number"]}')
    save_runtime_state()
    return True, f'تم تخصيص السرير ({chosen["bed_number"]}) في {bld["name"]} — غرفة ({rm["room_number"]}) وإصدار البطاقة ({card_num}) بنجاح ✓'


def complete_room_checkin(
    residency_id: int,
    room_notes: str,
    item_name: str,
    item_serial: str,
    supervisor_name: str,
) -> tuple[bool, str]:
    res = next((r for r in STATE['residencies'] if int(r['id']) == int(residency_id)), None)
    if not res:
        return False, 'سجل الإقامة غير موجود ضمن السجلات التفاعلية.'

    res['status'] = 'ACTIVE'
    res['get_status_display'] = 'إقامة نشطة وسارية'
    res['checkin_record'] = {
        'checked_in_at': {'__dt__': now_iso()},
        'room_condition_notes': room_notes or 'تم تسليم الغرفة والسرير والمفتاح بحالة ممتازة.',
        'supervisor_name': supervisor_name or 'أ. عبدالرحمن القوسي',
    }
    if item_name and item_name.strip():
        res['personal_items']['items'].append({
            'id': _alloc_id('next_notif_id'),
            'item_name': item_name.strip(),
            'serial_or_description': (item_serial or 'مصرح به عند الدخول').strip(),
            'is_cleared_for_exit': False,
        })
    add_student_notif(
        res['student_university_id'],
        'تم تفعيل إقامتك السكنية وتوثيق محضر استلام الغرفة ✓',
        f'وقّع مشرف المبنى ({res["checkin_record"]["supervisor_name"]}) محضر تسليم المفتاح والغرفة ({res["room"]["room_number"]}) وأصبحت إقامتك نشطة.',
    )
    save_runtime_state()
    return True, f'تم توقيع محضر استلام الغرفة وتفعيل الإقامة السكنية للطالب ({res["student_name"]}) بنجاح ✓'


# ---------------------------------------------------------------------------
# View Context Builders (Seamless Injection into All Portal Templates)
# ---------------------------------------------------------------------------
def build_application_template_obj(app: dict) -> dict:
    recompute_application_derived(app)
    obj = copy.deepcopy(app)
    obj['documents'] = {
        '__manager__': True,
        'items': copy.deepcopy(app['doc_items']),
    }
    return obj


def build_student_portal_p(uid: str, base_p: dict, acc: dict) -> dict:
    p = copy.deepcopy(base_p)
    saar = SAAR_DB.get('students', {}).get(uid)
    app = next((a for a in STATE['applications'].values() if a['student_university_id'] == uid), None)

    if saar or app:
        src = app or saar
        p['student'] = {
            'id': acc.get('id', 100),
            'university_id': uid,
            'national_id': src.get('student_national_id') or src.get('national_id', ''),
            'full_name': src.get('student_name') or src.get('full_name', acc.get('full_name', '')),
            'gender': src.get('gender', 'ذكر'),
            'is_female': src.get('is_female', False),
            'phone': src.get('phone', ''),
            'governorate': src.get('governorate', ''),
            'address': src.get('address', ''),
            'blood_type': src.get('blood_type', 'O+'),
            'college': src.get('college', ''),
            'department': src.get('department', ''),
            'major': src.get('major', ''),
            'level': src.get('level', ''),
            'gpa': src.get('gpa', 0.0),
            'study_system': src.get('study_system', 'GENERAL'),
            'enrollment_status': src.get('enrollment_status', 'مقيد منتظم'),
            'branch_name': src.get('branch_name') or src.get('eligible_branch_name', 'فرع سكن الطلاب الجامعي'),
            'guardian_name': src.get('guardian_name', ''),
            'guardian_relationship': src.get('guardian_relationship', 'أب'),
            'guardian_phone': src.get('guardian_phone', ''),
            'guardian_national_id': src.get('guardian_national_id', ''),
            'proxy_name': src.get('proxy_name', ''),
            'proxy_relationship': src.get('proxy_relationship', 'أب'),
            'proxy_phone': src.get('proxy_phone', ''),
            'proxy_national_id': src.get('proxy_national_id', ''),
            'must_change_password': acc.get('must_change_password', False),
        }
        p['previous_residency'] = None
        p['waitlist_entry'] = None
        p['pending_hosting_consents'] = []
        p['leaves'] = []
        p['late_permits'] = []
        p['violations'] = []
        p['appeals'] = p.get('appeals', [])

    if app:
        recompute_application_derived(app)
        med = app.get('medical_record')
        sec = app.get('security_record')
        haf = app.get('hafitha_record')
        vouchers = []
        if haf:
            vouchers.append({
                'id': haf['id'],
                'hafitha_number': haf['hafitha_number'],
                'amount': haf['amount'],
                'status': haf['status'],
                'status_display': haf['status_display'],
                'expires_at': haf.get('expires_at_str', ''),
                'saar_transaction_ref': haf.get('saar_transaction_ref', ''),
                'exception_receipt_notes': haf.get('exception_receipt_notes', ''),
                'has_exception_receipt': bool(haf.get('exception_receipt_path')),
            })

        returned_docs = [d for d in app['doc_items'] if d['status'] in {'REJECTED', 'REQUIRED_EXTRA'}]
        p['application'] = {
            'id': app['id'],
            'application_number': app['application_number'],
            'academic_year_name': app['academic_year_name'],
            'application_type': app['application_type'],
            'application_type_display': app['application_type_display'],
            'status': app['status'],
            'status_display': app['status_display'],
            'current_step': app['current_step'],
            'branch_id': app['branch_id'],
            'branch_name': app['branch_name'],
            'college': app['college'],
            'department': app.get('department', ''),
            'major': app['major'],
            'level': app['level'],
            'gpa': app['gpa'],
            'merit_score': app['merit_score'],
            'rejection_reason': app['rejection_reason'],
            'documents': copy.deepcopy(app['doc_items']),
            'returned_docs': copy.deepcopy(returned_docs),
            'has_returned_docs': bool(returned_docs),
            'medical_hospital': med['hospital_name'] if med else 'مستشفى الكويت الجامعي',
            'medical_status_display': med['get_status_display'] if med else ('بانتظار الإحالة بعد المفاضلة' if not app['merit_approved'] else 'محال بانتظار قرار الفحص الطبي'),
            'security_status_display': sec['get_status_display'] if sec else ('بانتظار اجتياز الفحص الطبي أولاً' if not app['gate_status']['med_ok'] else 'محال بانتظار قرار الحرس الجامعي'),
            'vouchers': vouchers,
            'status_history': copy.deepcopy(app.get('status_history', [])),
        }

        res = next((r for r in STATE['residencies'] if int(r['application_id']) == int(app['id'])), None)
        if res:
            p['residency'] = {
                'id': res['id'],
                'academic_year': '2026/2027م',
                'building_name': res['building']['name'],
                'room_number': res['room']['room_number'],
                'bed_number': res['bed']['bed_number'],
                'status': res['status'],
                'status_display': res['get_status_display'],
                'card': {
                    'card_number': res['card_record']['card_number'],
                    'barcode': res['card_record']['student_barcode'],
                    'custom_title': res['card_record']['custom_title'],
                    'digital_card_enabled': True,
                },
                'checkin': res['checkin_record'],
            }
            p['personal_items'] = copy.deepcopy(res['personal_items']['items'])
        else:
            p['residency'] = None
            p['personal_items'] = []
    elif saar:
        p['application'] = None
        p['residency'] = None
        p['personal_items'] = []

    ops = STATE.setdefault('student_ops', {}).get(uid, {})
    if uid in STATE['registered_accounts']:
        p['leaves'] = copy.deepcopy(ops.get('leaves', []))
        p['late_permits'] = copy.deepcopy(ops.get('late_permits', []))
        p['card_loss_reports'] = copy.deepcopy(ops.get('card_loss_reports', []))
        p['hosting_requests'] = copy.deepcopy(ops.get('hosting_requests', []))
        p['transfer_requests'] = copy.deepcopy(ops.get('transfer_requests', []))
        p['appeals'] = copy.deepcopy(ops.get('appeals', []))
    else:
        p['leaves'] = copy.deepcopy(ops.get('leaves', [])) + p.get('leaves', [])
        p['late_permits'] = copy.deepcopy(ops.get('late_permits', [])) + p.get('late_permits', [])
        p['card_loss_reports'] = copy.deepcopy(ops.get('card_loss_reports', [])) + p.get('card_loss_reports', [])
        p['hosting_requests'] = copy.deepcopy(ops.get('hosting_requests', [])) + p.get('hosting_requests', [])
        p['transfer_requests'] = copy.deepcopy(ops.get('transfer_requests', [])) + p.get('transfer_requests', [])
        p['appeals'] = copy.deepcopy(ops.get('appeals', [])) + p.get('appeals', [])

    notifs = STATE['student_notifications'].get(uid, [])
    if uid in STATE['registered_accounts']:
        p['notifications'] = copy.deepcopy(notifs)
    elif notifs:
        p['notifications'] = copy.deepcopy(notifs) + p.get('notifications', [])

    # دمج تحديثات الملف الشخصي المحفوظة للطالب
    prof_ov = STATE.setdefault('student_profiles', {}).get(uid, {})
    if p.get('student') and prof_ov:
        p['student'].update(prof_ov)

    # احتساب آلة الحالة الذكية لمسار الطالب (State-Driven Student Journey)
    cur_app = p.get('application')
    cur_res = p.get('residency')
    prev_res = p.get('previous_residency')
    app_st = (cur_app or {}).get('status', '')
    is_rejected = app_st in {'REJECTED', 'INELIGIBLE', 'WITHDRAWN'}
    is_waitlisted = (app_st == 'WAITLISTED') or bool(p.get('waitlist_entry'))
    has_unpaid_voucher = bool(cur_app and any(v.get('status') != 'PAID' for v in cur_app.get('vouchers', [])))

    deadline_title, deadline_label, deadline_url, deadline_btn = '', '', '', ''
    if cur_app and cur_app.get('has_returned_docs'):
        deadline_title = 'مهلة استكمال الوثائق'
        deadline_label = '48 ساعة لإرفاق المستند المطلوب'
        deadline_url = '/student/clearance/'
        deadline_btn = 'رفع الوثيقة'
    elif has_unpaid_voucher:
        deadline_title = 'مهلة سداد حافظة سار'
        deadline_label = '72 ساعة قبل انتهاء صلاحية الحافظة'
        deadline_url = '/student/vouchers/'
        deadline_btn = 'سداد الحافظة'
    elif is_rejected and app_st != 'WITHDRAWN':
        deadline_title = 'مهلة التظلم الرسمي'
        deadline_label = '5 أيام عمل من تاريخ القرار'
        deadline_url = '/student/appeals/'
        deadline_btn = 'تقديم تظلم'

    p['journey'] = {
        'freshmen_window_open': True,
        'renewal_window_open': True,
        'has_application': bool(cur_app),
        'has_previous_residency': bool(prev_res),
        'can_apply_freshman': (not cur_app) and (not prev_res) and (not cur_res),
        'can_apply_renewal': (not cur_app) and bool(prev_res) and (not cur_res),
        'is_rejected': is_rejected,
        'is_waitlisted': is_waitlisted,
        'show_vouchers': bool(cur_app and (cur_app.get('vouchers') or int(cur_app.get('current_step', 1)) >= 6)),
        'can_appeal': is_rejected or is_waitlisted or bool(p.get('violations')) or bool(p.get('appeals')),
        'is_pending_checkin': bool(cur_res and cur_res.get('status') == 'PENDING_CHECKIN'),
        'is_active_resident': bool(cur_res and cur_res.get('status') == 'ACTIVE'),
        'can_withdraw': bool(cur_app and (not cur_res) and app_st not in {'REJECTED', 'INELIGIBLE', 'WITHDRAWN', 'BED_ALLOCATED'}),
        'deadline_title': deadline_title,
        'deadline_label': deadline_label,
        'deadline_action_url': deadline_url,
        'deadline_action_text': deadline_btn,
    }

    return p


def handle_student_service_action(uid: str, action: str, post_data: dict) -> tuple[bool, str]:
    ops = STATE.setdefault('student_ops', {}).setdefault(uid, {})
    res = next((r for r in STATE['residencies'] if r['student_university_id'] == uid), None)

    if action == 'create_leave':
        item_id = _alloc_id('next_notif_id')
        ops.setdefault('leaves', []).insert(0, {
            'id': item_id,
            'leave_type': (post_data.get('leave_type_name') or 'إجازة سكنية').strip(),
            'start_date': post_data.get('start_date') or today_iso(),
            'end_date': post_data.get('end_date') or today_iso(),
            'destination': (post_data.get('destination') or '').strip(),
            'reason': (post_data.get('reason') or '').strip(),
            'status': 'PENDING',
            'status_display': 'قيد مراجعة مدير الفرع',
        })
        save_runtime_state()
        return True, 'تم إرسال طلب الإجازة السكنية إلى مدير الفرع بنجاح ✓'

    if action == 'cancel_leave':
        lid = int(post_data.get('leave_id') or 0)
        for lv in ops.get('leaves', []):
            if int(lv['id']) == lid:
                lv['status'] = 'CANCELLED'
                lv['status_display'] = 'مسحوب من الطالب'
        save_runtime_state()
        return True, 'تم سحب وإلغاء طلب الإجازة المعلق.'

    if action == 'create_late_permit':
        item_id = _alloc_id('next_notif_id')
        ops.setdefault('late_permits', []).insert(0, {
            'id': item_id,
            'permit_date': post_data.get('permit_date') or today_iso(),
            'expected_return_time': (post_data.get('expected_return_time') or '11:00 م').strip(),
            'reason': (post_data.get('reason') or '').strip(),
            'qr_token': f"GATE-{secrets.token_hex(2).upper()}",
            'status': 'PENDING',
            'status_display': 'قيد اعتماد مدير الفرع',
        })
        save_runtime_state()
        return True, 'تم إرسال طلب تصريح الدخول المتأخر بنجاح ✓'

    if action == 'cancel_late_permit':
        pid = int(post_data.get('permit_id') or 0)
        for pm in ops.get('late_permits', []):
            if int(pm['id']) == pid:
                pm['status'] = 'CANCELLED'
                pm['status_display'] = 'ملغي من الطالب'
        save_runtime_state()
        return True, 'تم إلغاء طلب التصريح المعلق.'

    if action == 'report_card_loss':
        item_id = _alloc_id('next_notif_id')
        card_no = res['card_record']['card_number'] if (res and res.get('card_record')) else 'CARD-2026-001'
        ops.setdefault('card_loss_reports', []).insert(0, {
            'id': item_id,
            'loss_type': (post_data.get('loss_type') or 'بلاغ فقدان بطاقة السكن').strip(),
            'reason': (post_data.get('reason') or '').strip(),
            'card_number': card_no,
            'status': 'PENDING',
            'status_display': 'قيد المعالجة لدى وحدة نظم المعلومات',
            'created_at': now_iso(),
        })
        save_runtime_state()
        return True, 'تم رفع بلاغ فقدان/تلف بطاقة السكن إلى وحدة نظم المعلومات بنجاح ✓'

    if action == 'add_personal_item':
        item = {
            'id': _alloc_id('next_notif_id'),
            'item_name': (post_data.get('item_name') or '').strip(),
            'serial_or_description': (post_data.get('serial_or_description') or '').strip(),
            'is_cleared_for_exit': False,
        }
        if res:
            res['personal_items']['items'].insert(0, item)
        save_runtime_state()
        return True, f'تم تسجيل الغرض الشخصي ({item["item_name"]}) في سجلك بنجاح ✓'

    if action == 'delete_personal_item':
        iid = int(post_data.get('item_id') or 0)
        if res:
            res['personal_items']['items'] = [x for x in res['personal_items']['items'] if int(x['id']) != iid]
        save_runtime_state()
        return True, 'تم حذف الغرض الشخصي من سجلك.'

    if action == 'create_hosting':
        item_id = _alloc_id('next_notif_id')
        ops.setdefault('hosting_requests', []).insert(0, {
            'id': item_id,
            'guest_full_name': (post_data.get('guest_full_name') or '').strip(),
            'guest_university_id': (post_data.get('guest_university_id') or '').strip(),
            'justification': (post_data.get('justification') or '').strip(),
            'status': 'PENDING_RESIDENTS',
            'status_display': 'بانتظار موافقة زملاء الغرفة والإدارة',
        })
        save_runtime_state()
        return True, 'تم إرسال طلب الاستضافة بنجاح ✓'

    if action == 'cancel_hosting':
        hid = int(post_data.get('hosting_id') or 0)
        ops['hosting_requests'] = [h for h in ops.get('hosting_requests', []) if int(h['id']) != hid]
        save_runtime_state()
        return True, 'تم سحب وإلغاء طلب الاستضافة.'

    if action == 'create_transfer':
        item_id = _alloc_id('next_notif_id')
        ops.setdefault('transfer_requests', []).insert(0, {
            'id': item_id,
            'target_label': (post_data.get('target_bed_label') or 'سرير شاغر بالفرع').strip(),
            'reason': (post_data.get('reason') or '').strip(),
            'status': 'PENDING',
            'status_display': 'قيد مراجعة وحدة التسكين',
        })
        save_runtime_state()
        return True, 'تم إرسال طلب نقل الغرفة/السرير بنجاح ✓'

    if action == 'cancel_transfer':
        tid = int(post_data.get('transfer_id') or 0)
        for tr in ops.get('transfer_requests', []):
            if int(tr['id']) == tid:
                tr['status'] = 'CANCELLED'
                tr['status_display'] = 'مسحوب من الطالب'
        save_runtime_state()
        return True, 'تم سحب طلب النقل السكني.'

    if action == 'submit_appeal':
        item_id = _alloc_id('next_notif_id')
        ops.setdefault('appeals', []).insert(0, {
            'id': item_id,
            'appeal_type_display': (post_data.get('appeal_type') or 'تظلم رسمي').strip(),
            'statement': (post_data.get('statement') or '').strip(),
            'status': 'PENDING',
            'status_display': 'قيد النظر لدى نيابة شؤون الطلاب',
            'decision_reason': '',
        })
        save_runtime_state()
        return True, 'تم رفع التظلم رسمياً إلى نيابة شؤون الطلاب بنجاح ✓'

    if action == 'request_eviction':
        item_id = _alloc_id('next_notif_id')
        ops.setdefault('eviction_requests', []).insert(0, {
            'id': item_id,
            'eviction_type': post_data.get('eviction_type', 'END_OF_YEAR'),
            'expected_date': post_data.get('expected_date', today_iso()),
            'reason': (post_data.get('reason') or '').strip(),
            'status': 'PENDING_INSPECTION',
        })
        add_staff_notif('طلب إخلاء طرف وجرد عهدة', f'تقدم الطالب ({uid}) بطلب إخلاء طرف بتاريخ متوقع {post_data.get("expected_date", "")}.')
        save_runtime_state()
        return True, 'تم إرسال طلب إخلاء الطرف وجدولة جرد العهد لدى مشرف المبنى ✓'

    if action == 'withdraw_application':
        app = next((a for a in STATE['applications'].values() if a['student_university_id'] == uid), None)
        if app and app.get('status') not in {'BED_ALLOCATED', 'WITHDRAWN'}:
            prev = app['status']
            app['status'] = 'REJECTED'
            app['status_display'] = 'منسحب بطلب الطالب'
            app['rejection_reason'] = 'تم الانسحاب وإغلاق الطلب بناءً على رغبة الطالب.'
            _append_history(app, prev, 'WITHDRAWN', 'الطالب', app['rejection_reason'])
            add_audit_entry(app.get('student_name', uid), 'طالب', 'انسحاب طوعي من طلب التسكين', app['application_number'], 'تحرير المقعد لقائمة الانتظار')
            save_runtime_state()
            return True, 'تم تسجيل انسحابك من طلب التسكين وإغلاق المعاملة رسمياً.'
        return False, 'لا يوجد طلب قابل للانسحاب حالياً.'

    if action == 'confirm_waitlist_seat':
        save_runtime_state()
        return True, 'تم تأكيد رغبتك بالمقعد الشاغر بنجاح، وتم تحويل ملفك لاستكمال الفحص الطبي ✓'

    if action == 'decline_waitlist_seat':
        save_runtime_state()
        return True, 'تم تسجيل اعتذارك عن المقعد وترشيح الطالب التالي في قائمة الانتظار.'

    if action == 'update_student_profile':
        prof = STATE.setdefault('student_profiles', {}).setdefault(uid, {})
        for fld in ('phone', 'governorate', 'address', 'blood_type', 'special_needs_notes'):
            if fld in post_data:
                prof[fld] = (post_data.get(fld) or '').strip()
        save_runtime_state()
        return True, 'تم تحديث بيانات ملفك الشخصي بنجاح ✓'

    if action == 'update_student_guardian':
        prof = STATE.setdefault('student_profiles', {}).setdefault(uid, {})
        saar = SAAR_DB.get('students', {}).get(uid, {})
        is_female = bool(saar.get('is_female')) or (res and res.get('branch', {}).get('branch_type') == 'FEMALE')
        if is_female and res:
            prof['pending_guardian_update'] = True
            add_staff_notif('طلب تحديث بيانات الوكيل لطالبة مقيمة', f'رفعت الطالبة ({uid}) طلباً لتحديث بيانات ولي الأمر/الوكيل المعتمد.')
            save_runtime_state()
            return True, 'تم رفع طلب تحديث بيانات الوكيل المعتمد إلى إدارة الفرع للمراجعة والاعتماد ✓'
        for fld in ('guardian_name', 'guardian_phone', 'proxy_name', 'proxy_phone'):
            if fld in post_data:
                prof[fld] = (post_data.get(fld) or '').strip()
        save_runtime_state()
        return True, 'تم حفظ بيانات ولي الأمر والوكيل بنجاح ✓'

    return True, 'تم حفظ وتنفيذ الإجراء بنجاح ✓'
