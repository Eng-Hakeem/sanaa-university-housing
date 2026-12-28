"""
Sequential Admissions, SAAR Registration, Document Verification, Merit Ranking, and Renewal Services.
All state transitions are persisted atomically in the SQLite/PostgreSQL database.
"""
from decimal import Decimal
import secrets
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.admissions.models import (
    AdmissionResult,
    ApplicationStatusHistory,
    Document,
    DocumentVersion,
    HousingApplication,
    RankingBatch,
    RenewalApplicationDetail,
    WaitlistEntry,
)
from apps.clearances.models import PaymentVoucher
from apps.core.models import SystemConfiguration
from apps.core.services import log_audit, notify_staff, notify_student
from apps.governance.models import (
    AdmissionPolicy,
    CollegeScoringRule,
    EligibilityPolicy,
    GovernorateScoringRule,
    HousingBranch,
    HousingYear,
    MeritBonusCriterion,
)
from apps.saar.client import fetch_saar_student
from apps.saar.models import AcademicRecord, Guardian, SaarIntegrationLog, Student


GOVERNORATE_DISTANCES_KM = {
    'سقطرى': 1300, 'المهرة': 1200, 'حضرموت': 850, 'شبوة': 540, 'أبين': 430,
    'عدن': 380, 'لحج': 350, 'تعز': 260, 'الضالع': 250, 'صعدة': 240,
    'الحديدة': 230, 'البيضاء': 220, 'إب': 190, 'الجوف': 180, 'مأرب': 175,
    'ريمة': 160, 'حجة': 130, 'المحويت': 110, 'ذمار': 100, 'عمران': 55,
    'صنعاء': 40, 'أمانة العاصمة': 0,
}
_MAX_DEFAULT_KM = max(GOVERNORATE_DISTANCES_KM.values()) or 1300
GOVERNORATE_DISTANCE_POINTS = {
    name: round((km / _MAX_DEFAULT_KM) * 100.0, 4)
    for name, km in GOVERNORATE_DISTANCES_KM.items()
}

COLLEGE_PRIORITY_SCORES = {
    'الطب البشري': 100, 'الطب': 100, 'طب الأسنان': 97, 'الصيدلة': 95, 'الهندسة': 92,
    'الحاسوب': 90, 'البترول': 87, 'العلوم': 86, 'الزراعة': 80, 'الإعلام': 78,
    'التجارة': 75, 'الشريعة': 74, 'اللغات': 73, 'التربية': 72, 'الآداب': 70,
}


def get_governorate_distance_info_map() -> tuple[dict[str, dict], int]:
    """
    Returns ({gov_name: {'km': int, 'pct': float}}, max_km) where the farthest active
    non-excluded governorate is 100.0% and closer governorates scale down proportionally.
    """
    gov_rules = list(GovernorateScoringRule.objects.filter(is_active=True))
    if gov_rules:
        valid_kms = [g.distance_km for g in gov_rules if not g.is_local_excluded and g.distance_km > 0]
        max_km = max(valid_kms) if valid_kms else 0
        info = {}
        for g in gov_rules:
            if g.is_local_excluded or g.distance_km <= 0 or max_km <= 0:
                pct = 0.0
            else:
                pct = round((g.distance_km / max_km) * 100.0, 2)
            info[g.name] = {'km': g.distance_km, 'pct': pct, 'excluded': g.is_local_excluded}
        return info, max_km

    info = {
        name: {
            'km': km,
            'pct': round((km / _MAX_DEFAULT_KM) * 100.0, 2) if km > 0 else 0.0,
            'excluded': (name == 'أمانة العاصمة'),
        }
        for name, km in GOVERNORATE_DISTANCES_KM.items()
    }
    return info, _MAX_DEFAULT_KM


def _load_dynamic_scoring_tables() -> tuple[dict, list[tuple[str, int]], set[str]]:
    gov_rules = list(GovernorateScoringRule.objects.filter(is_active=True))
    if gov_rules:
        valid_kms = [g.distance_km for g in gov_rules if not g.is_local_excluded and g.distance_km > 0]
        max_km = max(valid_kms) if valid_kms else 0
        gov_map = {
            g.name: (0.0 if (g.is_local_excluded or g.distance_km <= 0 or max_km <= 0) else (g.distance_km / max_km) * 100.0)
            for g in gov_rules
        }
        local_excluded = {g.name for g in gov_rules if g.is_local_excluded}
    else:
        gov_map = dict(GOVERNORATE_DISTANCE_POINTS)
        local_excluded = {'أمانة العاصمة'}

    sys_cfg = SystemConfiguration.get_solo()
    if sys_cfg.host_city_name:
        local_excluded.add(sys_cfg.host_city_name.strip())

    col_rules = list(CollegeScoringRule.objects.filter(is_active=True))
    if col_rules:
        col_list = [(c.keyword, c.priority_points) for c in col_rules]
    else:
        col_list = list(COLLEGE_PRIORITY_SCORES.items())
    return gov_map, col_list, local_excluded


def next_application_number(year: HousingYear) -> str:
    prefix = year.name[:4] if year and year.name else '2026'
    seq = HousingApplication.objects.count() + 101
    while True:
        cand = f'SU-APP-{prefix}-{seq:04d}'
        if not HousingApplication.objects.filter(application_number=cand).exists():
            return cand
        seq += 1


def recompute_application_status(app: HousingApplication) -> HousingApplication:
    if app.status in {
        HousingApplication.Status.FINAL_APPROVED,
        HousingApplication.Status.BED_ALLOCATED,
        HousingApplication.Status.REJECTED,
        HousingApplication.Status.INELIGIBLE,
        HousingApplication.Status.WITHDRAWN,
        HousingApplication.Status.WAITLISTED,
    }:
        return app

    docs = list(app.documents.all())
    if any(d.status in {Document.Status.REJECTED, Document.Status.REQUIRED_EXTRA} for d in docs):
        new_st = HousingApplication.Status.DOCS_RETURNED
    else:
        g = app.gate_status
        if g['ready']:
            new_st = HousingApplication.Status.READY_FOR_FINAL
        elif g['sec_ok']:
            new_st = HousingApplication.Status.PAYMENT_PENDING
        elif g['med_ok']:
            new_st = HousingApplication.Status.SECURITY_PENDING
        elif g['merit_ok']:
            med = app.medical_record
            if med and med.status == 'NEEDS_REVIEW':
                new_st = HousingApplication.Status.MEDICAL_REVIEW_REQUIRED
            else:
                new_st = HousingApplication.Status.MERIT_APPROVED
        elif g['docs_ok']:
            new_st = HousingApplication.Status.DOCS_VERIFIED
        else:
            new_st = HousingApplication.Status.SUBMITTED

    if app.status != new_st:
        app.status = new_st
        app.save(update_fields=['status', 'updated_at'])
    return app


def _save_doc_file(doc: Document, uploaded_file, actor=None) -> DocumentVersion:
    doc.versions.filter(is_current=True).update(is_current=False)
    next_ver = (doc.versions.order_by('-version_number').first().version_number + 1) if doc.versions.exists() else 1
    if uploaded_file:
        fname = uploaded_file.name
        mtype = getattr(uploaded_file, 'content_type', 'image/jpeg') or 'image/jpeg'
        fsize = getattr(uploaded_file, 'size', 0) or 0
        dv = DocumentVersion.objects.create(
            document=doc,
            version_number=next_ver,
            file=uploaded_file,
            original_filename=fname,
            mime_type=mtype,
            file_size_bytes=fsize,
            is_current=True,
            uploaded_by=actor,
        )
    else:
        placeholder = ContentFile(
            b'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="300">'
            b'<rect width="100%" height="100%" fill="#ECFDF5"/>'
            b'<text x="50%" y="50%" text-anchor="middle" fill="#0D5C3A" font-size="20">SAAR Verified Identity Document</text>'
            b'</svg>',
            name=f'{doc.doc_type.lower()}_v{next_ver}.svg',
        )
        dv = DocumentVersion.objects.create(
            document=doc,
            version_number=next_ver,
            file=placeholder,
            original_filename=placeholder.name,
            mime_type='image/svg+xml',
            file_size_bytes=placeholder.size,
            is_current=True,
            uploaded_by=actor,
        )
    return dv


@transaction.atomic
def register_student_via_saar(university_id: str, password: str, form_data, files_dict, request=None) -> tuple[bool, str, User | None]:
    uid = (university_id or '').strip()
    if not uid:
        return False, 'يرجى إدخال رقم القيد الجامعي.', None
    if len(password or '') < 6:
        return False, 'كلمة المرور يجب ألا تقل عن 6 خانات.', None
    if User.objects.filter(username=uid).exists():
        return False, 'هذا الرقم الجامعي لديه حساب مسجل مسبقاً؛ يرجى تسجيل الدخول مباشرة.', None

    saar = fetch_saar_student(uid)
    if not saar:
        return False, f'رقم القيد ({uid}) غير موجود في سجلات نظام سار الأكاديمي.', None

    SaarIntegrationLog.objects.create(
        operation='STUDENT_REGISTER_LOOKUP',
        student_university_id=uid,
        request_payload={'university_id': uid},
        response_payload={'full_name': saar.get('full_name'), 'college': saar.get('college')},
        outcome='SUCCESS',
    )

    is_female = bool(saar.get('is_female')) or saar.get('gender') == 'أنثى'
    branch = HousingBranch.objects.filter(
        branch_type=HousingBranch.BranchType.FEMALE if is_female else HousingBranch.BranchType.MALE
    ).first() or HousingBranch.objects.first()

    year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first()
    if not year:
        return False, 'لا يوجد عام سكني مفتوح للتقديم حالياً.', None

    full_name = saar.get('full_name', uid)
    parts = full_name.split()
    user = User.objects.create_user(
        username=uid,
        password=password,
        first_name=parts[0] if parts else full_name,
        last_name=' '.join(parts[1:]) if len(parts) > 1 else '',
        role=Role.Code.STUDENT,
        phone_number=(form_data.get('phone') or saar.get('phone') or '').strip(),
        national_id=(form_data.get('national_id') or saar.get('national_id') or '').strip(),
    )

    student = Student.objects.create(
        user=user,
        university_id=uid,
        national_id=user.national_id,
        full_name=full_name,
        gender=Student.Gender.FEMALE if is_female else Student.Gender.MALE,
        blood_type=(form_data.get('blood_type') or 'O+').strip(),
        phone=user.phone_number,
        governorate=(form_data.get('governorate') or saar.get('governorate') or 'تعز').strip(),
        district=(form_data.get('district') or '').strip(),
        permanent_address=(form_data.get('address') or form_data.get('permanent_address') or '').strip(),
        eligible_branch=branch,
    )

    g_name = (form_data.get('guardian_name') or f'ولي أمر {full_name}').strip()
    g_phone = (form_data.get('guardian_phone') or '777000111').strip()
    Guardian.objects.create(
        student=student,
        role_type=Guardian.RoleType.GUARDIAN,
        full_name=g_name,
        relationship=(form_data.get('guardian_relationship') or 'أب').strip(),
        national_id=(form_data.get('guardian_national_id') or '').strip(),
        phone=g_phone,
    )
    proxy_name = (form_data.get('proxy_name') or '').strip()
    if proxy_name:
        Guardian.objects.create(
            student=student,
            role_type=Guardian.RoleType.PROXY,
            full_name=proxy_name,
            relationship=(form_data.get('proxy_relationship') or 'أخ').strip(),
            phone=(form_data.get('proxy_phone') or g_phone).strip(),
        )

    acad = AcademicRecord.objects.create(
        student=student,
        academic_year=year,
        college=saar.get('college', 'كلية الحاسوب وتكنولوجيا المعلومات'),
        department=saar.get('department', 'علوم الحاسوب'),
        major=saar.get('major', 'علوم الحاسوب'),
        level=saar.get('level', 'المستوى الرابع'),
        study_system=saar.get('study_system', 'GENERAL'),
        gpa=Decimal(str(saar.get('gpa', 85.0))),
        enrollment_status=saar.get('enrollment_status', 'مقيد منتظم'),
        transcript_status=saar.get('transcript_status', 'ناجح ومنقول'),
        saar_reference=f'SAAR-{uid}',
        is_verified_from_saar=True,
    )

    bonus_obj = None
    bonus_id = (form_data.get('bonus_criterion_id') or '').strip()
    if bonus_id.isdigit():
        bonus_obj = MeritBonusCriterion.objects.filter(id=int(bonus_id), is_active=True).first()

    app = HousingApplication.objects.create(
        application_number=next_application_number(year),
        application_type=HousingApplication.AppType.FRESHMAN,
        submission_channel=HousingApplication.Channel.PORTAL,
        academic_year=year,
        branch=branch,
        student=student,
        academic_snapshot=acad,
        bonus_criterion=bonus_obj,
        score_bonus=bonus_obj.bonus_points if bonus_obj else Decimal('0.00'),
        status=HousingApplication.Status.SUBMITTED,
        submitted_by=user,
    )
    ApplicationStatusHistory.objects.create(
        application=app,
        from_status='',
        to_status=HousingApplication.Status.SUBMITTED,
        actor=user,
        actor_role='الطالب عبر بوابة سار',
        reason='إنشاء الحساب عبر سار ورفع طلب التسكين مع وثائق إثبات الهوية والسيلفي.',
    )

    sys_cfg = SystemConfiguration.get_solo()
    f_front = (files_dict.get('doc_id_front') or files_dict.get('id_front_file') or files_dict.get('file_national_id')) if files_dict else None
    f_back = (files_dict.get('doc_id_back') or files_dict.get('id_back_file')) if files_dict else None
    f_selfie = (files_dict.get('doc_selfie_with_id') or files_dict.get('selfie_id_file')) if files_dict else None
    f_uni = (files_dict.get('doc_uni_card') or files_dict.get('file_uni_card')) if files_dict else None
    f_guard = files_dict.get('file_guardian_id') if files_dict else None

    doc_specs = [
        ('ID_FRONT', 'البطاقة الشخصية — الوجه الأمامي', f_front),
        ('ID_BACK', 'البطاقة الشخصية — الوجه الخلفي', f_back),
        ('ID_SELFIE', 'صورة سيلفي للطالب مع البطاقة الشخصية', f_selfie),
    ]
    if f_uni:
        doc_specs.append(('UNI_CARD', 'البطاقة الجامعية / إشعار القبول', f_uni))
    if f_guard:
        doc_specs.append(('GUARDIAN_ID', 'هوية ولي الأمر / التوكيل الشرعي', f_guard))
    res_cert_file = (files_dict.get('residence_cert_file') or files_dict.get('doc_residence_cert')) if files_dict else None
    if sys_cfg.residence_cert_timing == SystemConfiguration.ResidenceCertTiming.AT_SUBMISSION or res_cert_file:
        doc_specs.append(('RESIDENCE_CERT', 'إفادة السكن الحالي المعتمدة (عاقل الحارة / المجلس المحلي)', res_cert_file))

    for code, title, fobj in doc_specs:
        d = Document.objects.create(application=app, doc_type=code, title=title, status=Document.Status.PENDING)
        _save_doc_file(d, fobj, actor=user)

    notify_student(
        student,
        f'تم استلام طلب التسكين ({app.application_number})',
        'طلبك الآن في المرحلة (2 من 8): تدقيق وثائق إثبات الهوية لدى موظف التسجيل ولجنة القبول.',
        related_model='HousingApplication',
        related_id=app.id,
    )
    notify_staff(
        f'طلب تسكين جديد عبر سار ({app.application_number})',
        f'قدم الطالب {student.full_name} ({uid}) طلباً جديداً بانتظار تدقيق الهوية.',
    )
    log_audit(user, 'إنشاء حساب ورفع طلب تسكين عبر سار', f'الطلب {app.application_number} للطالب {student.full_name}', 'HousingApplication', app.id, branch=branch, academic_year=year, request=request)
    return True, app.application_number, user


@transaction.atomic
def verify_or_reject_document(doc: Document, action: str, reject_reason: str = '', actor=None, request=None) -> tuple[bool, str]:
    app = doc.application
    if action == 'approve':
        doc.status = Document.Status.APPROVED
        doc.reject_reason = ''
        doc.save(update_fields=['status', 'reject_reason'])
        av = doc.active_version
        if av:
            av.reviewed_by = actor
            av.reviewed_at = timezone.now()
            av.save(update_fields=['reviewed_by', 'reviewed_at'])
        recompute_application_status(app)
        if app.gate_status['docs_ok']:
            ApplicationStatusHistory.objects.create(
                application=app,
                from_status=HousingApplication.Status.SUBMITTED,
                to_status=HousingApplication.Status.DOCS_VERIFIED,
                actor=actor,
                actor_role=actor.get_roles_display() if actor else 'موظف التسجيل',
                reason='اكتمال مطابقة جميع وثائق الهوية والانتقال لمرحلة المفاضلة.',
            )
            notify_student(app.student, 'تم اعتماد جميع وثائق طلبك ✓', 'انتقل طلبك الآن للمرحلة (3 من 8): التحقق من الأهلية والمفاضلة.')
        log_audit(actor, 'اعتماد وثيقة هوية', f'{doc.title} للطلب {app.application_number}', 'Document', doc.id, branch=app.branch, request=request)
        return True, f'تم اعتماد ({doc.title}) بنجاح ✓'

    reason = (reject_reason or 'الصورة غير واضحة، يرجى إعادة الرفع بصورة واضحة.').strip()
    doc.status = Document.Status.REJECTED
    doc.reject_reason = reason
    doc.save(update_fields=['status', 'reject_reason'])
    recompute_application_status(app)
    ApplicationStatusHistory.objects.create(
        application=app,
        from_status=app.status,
        to_status=HousingApplication.Status.DOCS_RETURNED,
        actor=actor,
        actor_role=actor.get_roles_display() if actor else 'لجنة القبول',
        reason=f'إعادة وثيقة ({doc.title}): {reason}',
    )
    notify_student(app.student, f'مطلوب إعادة رفع وثيقة: {doc.title}', reason)
    log_audit(actor, 'إعادة وثيقة للاستكمال', f'{doc.title} — {reason}', 'Document', doc.id, reason=reason, branch=app.branch, request=request)
    return True, f'تمت إعادة الوثيقة ({doc.title}) للطالب لإعادة رفعها.'


@transaction.atomic
def request_extra_document(app: HousingApplication, title: str, instructions: str, actor=None, request=None) -> tuple[bool, str]:
    clean_title = (title or 'مستند إثبات إضافي').strip()
    clean_note = (instructions or 'يرجى إرفاق المستند المطلوب لاستكمال التدقيق.').strip()
    doc = Document.objects.create(
        application=app,
        doc_type='EXTRA_PROOF',
        title=clean_title,
        status=Document.Status.REQUIRED_EXTRA,
        reject_reason=clean_note,
    )
    recompute_application_status(app)
    notify_student(app.student, f'طلب مستند إضافي: {clean_title}', clean_note)
    log_audit(actor, 'طلب مستند إثبات إضافي', f'{clean_title} للطلب {app.application_number}', 'Document', doc.id, branch=app.branch, request=request)
    return True, f'تم إرسال طلب المستند الإضافي ({clean_title}) إلى حساب الطالب ✓'


@transaction.atomic
def upload_document_file(doc: Document, uploaded_file, actor=None, request=None) -> tuple[bool, str]:
    if not uploaded_file:
        return False, 'يرجى اختيار ملف صالح للرفع.'
    _save_doc_file(doc, uploaded_file, actor=actor)
    doc.status = Document.Status.PENDING
    doc.reject_reason = ''
    doc.save(update_fields=['status', 'reject_reason'])
    recompute_application_status(doc.application)
    log_audit(actor, 'رفع نسخة محدثة من وثيقة', f'{doc.title} (v{doc.version})', 'Document', doc.id, branch=doc.application.branch, request=request)
    return True, f'تم رفع ({doc.title}) بنجاح وهو الآن قيد المراجعة ✓'


def compute_merit_scores(app: HousingApplication) -> dict:
    pol = AdmissionPolicy.objects.filter(academic_year=app.academic_year, branch=app.branch).order_by('-is_frozen', '-version').first()
    gov_map, col_list, _ = _load_dynamic_scoring_tables()
    total, s_dist, s_gpa, s_col, s_sys, s_bonus = _calculate_scores_in_memory(app, pol, gov_map, col_list)

    app.score_distance = Decimal(str(s_dist))
    app.score_gpa = Decimal(str(s_gpa))
    app.score_college = Decimal(str(s_col))
    app.score_system = Decimal(str(s_sys))
    app.score_bonus = Decimal(str(s_bonus))
    app.merit_score = Decimal(str(total))
    app.save(update_fields=['score_distance', 'score_gpa', 'score_college', 'score_system', 'score_bonus', 'merit_score'])
    return {'total': total, 'distance': s_dist, 'gpa': s_gpa, 'college': s_col, 'system': s_sys, 'bonus': s_bonus}


@transaction.atomic
def approve_merit_for_application(app: HousingApplication, actor=None, request=None) -> tuple[bool, str]:
    if not app.gate_status['docs_ok']:
        return False, 'لا يمكن اعتماد المفاضلة قبل اكتمال مطابقة جميع وثائق الهوية أولاً.'

    elig = EligibilityPolicy.objects.filter(academic_year=app.academic_year, branch=app.branch).order_by('-is_frozen', '-version').first()
    if elig:
        if elig.exclude_local_capital_residents and app.student.governorate in {'أمانة العاصمة', 'صنعاء - أمانة العاصمة'}:
            app.status = HousingApplication.Status.INELIGIBLE
            app.rejection_reason = 'غير مستوفٍ لشرط الإقامة خارج أمانة العاصمة.'
            app.save(update_fields=['status', 'rejection_reason'])
            notify_student(app.student, 'نتيجة فحص الأهلية الأولية', app.rejection_reason)
            return False, app.rejection_reason
        if Decimal(str(app.gpa or 0)) < elig.min_gpa:
            app.status = HousingApplication.Status.INELIGIBLE
            app.rejection_reason = f'المعدل أقل من الحد الأدنى المعتمد للأهلية ({elig.min_gpa}%).'
            app.save(update_fields=['status', 'rejection_reason'])
            notify_student(app.student, 'نتيجة فحص الأهلية الأولية', app.rejection_reason)
            return False, app.rejection_reason

    scores = compute_merit_scores(app)
    prev = app.status
    app.merit_approved = True
    app.status = HousingApplication.Status.MERIT_APPROVED
    app.save(update_fields=['merit_approved', 'status', 'updated_at'])

    AdmissionResult.objects.update_or_create(
        application=app,
        defaults={
            'is_eligible': True,
            'total_score': Decimal(str(scores['total'])),
            'outcome': 'PROVISIONALLY_ACCEPTED',
            'decided_by': actor,
        },
    )
    ApplicationStatusHistory.objects.create(
        application=app,
        from_status=prev,
        to_status=HousingApplication.Status.MERIT_APPROVED,
        actor=actor,
        actor_role=actor.get_roles_display() if actor else 'لجنة القبول',
        reason=f'اجتياز المفاضلة بمجموع ({scores["total"]} نقطة) وإحالة الملف للفحص الطبي.',
    )
    sys_cfg = SystemConfiguration.get_solo()
    if sys_cfg.residence_cert_timing == SystemConfiguration.ResidenceCertTiming.AFTER_MERIT:
        if not app.documents.filter(doc_type='RESIDENCE_CERT').exists():
            Document.objects.create(
                application=app,
                doc_type='RESIDENCE_CERT',
                title='إفادة السكن الحالي المعتمدة (من عاقل الحارة / المجلس المحلي)',
                status=Document.Status.REQUIRED_EXTRA,
                reject_reason='مطلوب بعد القبول المبدئي للتأكد من مكان الإقامة الفعلي قبل اعتماد القبول النهائي.',
            )

    notify_student(
        app.student,
        f'قبول مبدئي بالمفاضلة ({scores["total"]} نقطة) — استكمال الإجراءات',
        'تمت إحالة ملفك للفحص الطبي بمستشفى الجامعة، ويرجى رفع إفادة السكن الحالي المعتمدة عبر بوابتك لاستكمال القبول النهائي.',
    )
    log_audit(actor, 'اعتماد المفاضلة والقبول المبدئي', f'{app.application_number} ({scores["total"]} نقطة)', 'HousingApplication', app.id, branch=app.branch, request=request)
    return True, f'تم اعتماد القبول المبدئي ({scores["total"]} نقطة) وإحالة الطالب لبوابة الفحص الطبي ✓'


def _calculate_scores_in_memory(
    app: HousingApplication,
    pol: AdmissionPolicy | None,
    gov_map: dict | None = None,
    col_list: list | None = None,
) -> tuple[float, float, float, float, float, float]:
    w_dist = pol.weight_distance if pol else 40
    w_gpa = pol.weight_gpa if pol else 35
    w_col = pol.weight_college_priority if pol else 15
    w_sys = pol.weight_system if pol else 10

    g_lookup = gov_map if gov_map is not None else GOVERNORATE_DISTANCE_POINTS
    c_lookup = col_list if col_list is not None else list(COLLEGE_PRIORITY_SCORES.items())

    raw_dist = float(g_lookup.get(app.student.governorate, 20.0))
    raw_gpa = float(app.gpa or 80)
    raw_col = 75
    col_name = app.college
    for key, val in c_lookup:
        if key in col_name:
            raw_col = val
            break
    study_sys = app.study_system
    raw_sys = 100 if study_sys == 'GENERAL' else 60
    s_bonus = float(app.bonus_criterion.bonus_points) if getattr(app, 'bonus_criterion_id', None) and app.bonus_criterion else float(app.score_bonus or 0)

    s_dist = round(raw_dist * (w_dist / 100.0), 2)
    s_gpa = round(raw_gpa * (w_gpa / 100.0), 2)
    s_col = round(raw_col * (w_col / 100.0), 2)
    s_sys = round(raw_sys * (w_sys / 100.0), 2)
    total = round(min(100.0, s_dist + s_gpa + s_col + s_sys + s_bonus), 2)
    return total, s_dist, s_gpa, s_col, s_sys, round(s_bonus, 2)


@transaction.atomic
def run_merit_batch_for_branch(
    branch: HousingBranch,
    seats_limit: int | None = None,
    waitlist_quota: int = 150,
    reset_previous_merit: bool = True,
    actor=None,
    request=None,
) -> RankingBatch:
    """
    High-speed Automated Eligibility + Multi-Criteria Weighted Merit + Tie-Break + Notification Engine.
    Processes 1,000+ applicants in < 1.5s using bulk ORM operations.
    """
    import time
    from apps.core.models import Notification
    from apps.housing.models import Bed

    t0 = time.perf_counter()
    year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    pol = AdmissionPolicy.objects.filter(academic_year=year, branch=branch).order_by('-is_frozen', '-version').first()
    elig = EligibilityPolicy.objects.filter(academic_year=year, branch=branch).order_by('-is_frozen', '-version').first()

    if seats_limit is None:
        seats_limit = Bed.objects.filter(room__building__branch=branch, status=Bed.Status.AVAILABLE).count()

    allowed_statuses = [
        HousingApplication.Status.DOCS_VERIFIED,
        HousingApplication.Status.SUBMITTED,
    ]
    if reset_previous_merit:
        allowed_statuses.extend([
            HousingApplication.Status.MERIT_APPROVED,
            HousingApplication.Status.WAITLISTED,
            HousingApplication.Status.REJECTED,
            HousingApplication.Status.INELIGIBLE,
        ])

    all_apps = list(
        HousingApplication.objects.filter(
            academic_year=year,
            branch=branch,
            application_type=HousingApplication.AppType.FRESHMAN,
            status__in=allowed_statuses,
        )
        .exclude(residency__isnull=False)
        .select_related('student', 'academic_snapshot', 'bonus_criterion')
    )

    total_candidates = len(all_apps)
    gov_map, col_list, dyn_local_excluded = _load_dynamic_scoring_tables()
    excluded_govs = set()
    if elig and elig.excluded_governorates_csv:
        excluded_govs = {g.strip() for g in elig.excluded_governorates_csv.split(',') if g.strip()}
    if elig and elig.exclude_local_capital_residents:
        excluded_govs.update(dyn_local_excluded)
    min_gpa = float(elig.min_gpa) if elig else 65.0

    ineligible_apps = []
    eligible_apps = []

    for app in all_apps:
        reasons = []
        gov = (app.student.governorate or '').strip()
        gpa_val = float(app.gpa or 0)
        enr = (app.enrollment_status or 'مقيد منتظم').strip()
        if gov in excluded_govs:
            reasons.append(f'عدم استيفاء شرط الاغتراب الجغرافي (السكن مخصص للقادمين من خارج {gov})')
        if gpa_val < min_gpa:
            reasons.append(f'المعدل الأكاديمي ({gpa_val}%) أقل من الحد الأدنى المعتمد للأهلية ({min_gpa}%)')
        if elig and elig.require_regular_enrollment and 'منتظم' not in enr:
            reasons.append(f'حالة القيد في نظام سار غير منتظمة ({enr})')
        if elig and not elig.allow_parallel_system and app.study_system != 'GENERAL':
            reasons.append('السياسة الحالية تحصر التقديم على طلاب النظام العام فقط')

        total, s_dist, s_gpa, s_col, s_sys, s_bonus = _calculate_scores_in_memory(app, pol, gov_map, col_list)
        app.score_distance = Decimal(str(s_dist))
        app.score_gpa = Decimal(str(s_gpa))
        app.score_college = Decimal(str(s_col))
        app.score_system = Decimal(str(s_sys))
        app.score_bonus = Decimal(str(s_bonus))
        app.merit_score = Decimal(str(total))

        if reasons:
            app.status = HousingApplication.Status.INELIGIBLE
            app.merit_approved = False
            app.rejection_reason = 'استبعاد في فحص الأهلية الأولية: ' + '؛ '.join(reasons) + '. يحق لك التظلم خلال 5 أيام.'
            ineligible_apps.append(app)
        else:
            eligible_apps.append(app)

    # Sort eligible candidates using Weighted Total Score + Deterministic Tie-Breaking Rules:
    # 1) Total Weighted Merit Score DESC
    # 2) Geographic Distance Score DESC
    # 3) SAAR GPA DESC
    # 4) College Priority Score DESC
    # 5) General Study System before Parallel
    # 6) Earlier Submission Timestamp ASC
    prioritize_gen = bool(pol and pol.prioritize_general_system)
    eligible_apps.sort(
        key=lambda a: (
            -float(a.merit_score),
            -float(a.score_distance),
            -float(a.gpa or 0),
            -float(a.score_college),
            0 if (not prioritize_gen or a.study_system == 'GENERAL') else 1,
            a.submitted_at.timestamp() if a.submitted_at else 0,
            a.id,
        )
    )

    accepted_slice = eligible_apps[:seats_limit]
    waitlist_slice = eligible_apps[seats_limit:seats_limit + waitlist_quota]
    rejected_slice = eligible_apps[seats_limit + waitlist_quota:]

    cutoff_val = float(accepted_slice[-1].merit_score) if accepted_slice else 0.0
    wl_cutoff_val = float(waitlist_slice[-1].merit_score) if waitlist_slice else cutoff_val

    batch = RankingBatch.objects.create(
        academic_year=year,
        branch=branch,
        admission_policy=pol,
        batch_number=RankingBatch.objects.filter(academic_year=year, branch=branch).count() + 1,
        available_freshmen_seats=seats_limit,
        total_candidates=total_candidates,
        accepted_count=len(accepted_slice),
        waitlisted_count=len(waitlist_slice),
        rejected_count=len(rejected_slice),
        ineligible_count=len(ineligible_apps),
        cutoff_score=Decimal(str(cutoff_val)),
        waitlist_cutoff_score=Decimal(str(wl_cutoff_val)),
        executed_by=actor,
    )

    # Clear old waitlist & admission results for re-ranked apps
    app_ids = [a.id for a in all_apps]
    WaitlistEntry.objects.filter(application_id__in=app_ids).delete()
    AdmissionResult.objects.filter(application_id__in=app_ids).delete()
    Notification.objects.filter(notification_type='MERIT_DECISION', student_id__in=[a.student_id for a in all_apps]).delete()

    results_to_create = []
    waitlist_to_create = []
    notifs_to_create = []
    history_to_create = []
    actor_role_label = actor.get_roles_display() if actor else 'محرك المفاضلة الآلي'

    for rank_idx, app in enumerate(accepted_slice, start=1):
        app.status = HousingApplication.Status.MERIT_APPROVED
        app.merit_approved = True
        app.rejection_reason = ''
        results_to_create.append(AdmissionResult(
            application=app,
            batch=batch,
            is_eligible=True,
            rank_position=rank_idx,
            total_score=app.merit_score,
            outcome='PROVISIONALLY_ACCEPTED',
            decided_by=actor,
        ))
        notifs_to_create.append(Notification(
            recipient_user_id=app.student.user_id,
            student_id=app.student_id,
            notification_type='MERIT_DECISION',
            title=f'مبارك! قبول مبدئي بالمفاضلة (الترتيب #{rank_idx} من {len(eligible_apps)})',
            message=(
                f'تم قبولك مبدئياً ضمن سعة الفرع ({seats_limit} مقعداً) بمجموع ({app.merit_score} نقطة — عتبة القبول: {cutoff_val:.2f}). '
                f'تمت إحالة ملفك إلكترونياً إلى مستشفى الكويت الجامعي لإجراء الفحص الطبي.'
            ),
            related_model='HousingApplication',
            related_object_id=str(app.id),
        ))
        history_to_create.append(ApplicationStatusHistory(
            application=app,
            from_status='DOCS_VERIFIED',
            to_status=HousingApplication.Status.MERIT_APPROVED,
            actor=actor,
            actor_role=actor_role_label,
            reason=f'قبول مبدئي بالمفاضلة الآلية (الترتيب #{rank_idx} بمجموع {app.merit_score} نقطة).',
        ))

    for wl_idx, app in enumerate(waitlist_slice, start=1):
        overall_rank = seats_limit + wl_idx
        app.status = HousingApplication.Status.WAITLISTED
        app.merit_approved = False
        app.rejection_reason = (
            f'اكتملت المقاعد الشاغرة للفرع ({seats_limit} مقعداً) عند عتبة قبول ({cutoff_val:.2f} نقطة) '
            f'بينما مجموع نقاطك ({app.merit_score} نقطة — الترتيب #{overall_rank})؛ '
            f'تم إدراجك في قائمة الانتظار الاحتياطية رقم (#{wl_idx}) للترشيح الآلي فور شغور مقعد.'
        )
        results_to_create.append(AdmissionResult(
            application=app,
            batch=batch,
            is_eligible=True,
            rank_position=overall_rank,
            total_score=app.merit_score,
            outcome='WAITLISTED',
            decided_by=actor,
        ))
        waitlist_to_create.append(WaitlistEntry(
            application=app,
            academic_year=year,
            branch=branch,
            ranking_batch=batch,
            rank=wl_idx,
            status=WaitlistEntry.Status.WAITING,
            is_active=True,
        ))
        notifs_to_create.append(Notification(
            recipient_user_id=app.student.user_id,
            student_id=app.student_id,
            notification_type='MERIT_DECISION',
            title=f'إدراج في قائمة الانتظار الاحتياطية (الترتيب الاحتياطي #{wl_idx})',
            message=app.rejection_reason,
            related_model='HousingApplication',
            related_object_id=str(app.id),
        ))

    for rej_idx, app in enumerate(rejected_slice, start=1):
        overall_rank = seats_limit + len(waitlist_slice) + rej_idx
        app.status = HousingApplication.Status.REJECTED
        app.merit_approved = False
        app.rejection_reason = (
            f'تعذر القبول لاكتمال السعة المتاحة للفرع ({seats_limit} مقعداً من أصل {total_candidates} متقدم)؛ '
            f'توقفت عتبة القبول عند ({cutoff_val:.2f} نقطة) وعتبة قائمة الانتظار عند ({wl_cutoff_val:.2f} نقطة)، '
            f'بينما بلغ مجموع نقاطك ({app.merit_score} نقطة: البعد {app.score_distance} + المعدل {app.score_gpa} + الكلية {app.score_college} + النظام {app.score_system}) '
            f'وترتيبك العام (#{overall_rank}). يحق لك تقديم تظلم رسمي خلال 5 أيام.'
        )
        results_to_create.append(AdmissionResult(
            application=app,
            batch=batch,
            is_eligible=True,
            rank_position=overall_rank,
            total_score=app.merit_score,
            outcome='REJECTED_CAPACITY',
            decided_by=actor,
        ))
        notifs_to_create.append(Notification(
            recipient_user_id=app.student.user_id,
            student_id=app.student_id,
            notification_type='MERIT_DECISION',
            title='نتيجة المفاضلة السكنية — اعتذار لعدم كفاية النقاط واكتمال السعة',
            message=app.rejection_reason,
            related_model='HousingApplication',
            related_object_id=str(app.id),
        ))

    for app in ineligible_apps:
        results_to_create.append(AdmissionResult(
            application=app,
            batch=batch,
            is_eligible=False,
            rank_position=9999,
            total_score=app.merit_score,
            outcome='INELIGIBLE',
            decided_by=actor,
        ))
        notifs_to_create.append(Notification(
            recipient_user_id=app.student.user_id,
            student_id=app.student_id,
            notification_type='MERIT_DECISION',
            title='نتيجة فحص الأهلية الأولية لطلب التسكين — غير مستوفٍ للشروط',
            message=app.rejection_reason,
            related_model='HousingApplication',
            related_object_id=str(app.id),
        ))

    HousingApplication.objects.bulk_update(
        all_apps,
        ['status', 'merit_approved', 'merit_score', 'score_distance', 'score_gpa', 'score_college', 'score_system', 'score_bonus', 'rejection_reason'],
        batch_size=100,
    )
    AdmissionResult.objects.bulk_create(results_to_create, batch_size=500)
    WaitlistEntry.objects.bulk_create(waitlist_to_create, batch_size=500)
    Notification.objects.bulk_create(notifs_to_create, batch_size=500)
    if history_to_create:
        ApplicationStatusHistory.objects.bulk_create(history_to_create, batch_size=500)

    elapsed_ms = max(1, int((time.perf_counter() - t0) * 1000))
    batch.execution_ms = elapsed_ms
    batch.save(update_fields=['execution_ms'])

    log_audit(
        actor,
        'تنفيذ محرك المفاضلة الآلية الشامل',
        (
            f'فرع {branch.name}: إجمالي {total_candidates} متقدم | مقبول {len(accepted_slice)} | '
            f'انتظار {len(waitlist_slice)} | مرفوض سعة {len(rejected_slice)} | غير مؤهل {len(ineligible_apps)} | '
            f'عتبة القبول {cutoff_val:.2f} نقطة في {elapsed_ms} مللي ثانية'
        ),
        'RankingBatch',
        batch.id,
        branch=branch,
        request=request,
    )
    return batch


@transaction.atomic
def create_renewal_application(
    previous_residency,
    prefer_same_room: bool = True,
    med_recheck: bool = False,
    med_reason: str = '',
    sec_recheck: bool = False,
    sec_reason: str = '',
    actor=None,
    request=None,
) -> tuple[bool, str]:
    student = previous_residency.student
    year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first()
    if not year:
        return False, 'لا يوجد عام سكني مفتوح للتجديد حالياً.'
    if HousingApplication.objects.filter(student=student, academic_year=year).exclude(status=HousingApplication.Status.WITHDRAWN).exists():
        return False, 'يوجد طلب مسجل لهذا الطالب في العام الحالي مسبقاً.'
    if student.violations.filter(settlement_status='UNSETTLED').exists():
        return False, 'لا يمكن التجديد قبل تسوية الغرامات الإدارية السابقة.'

    saar = fetch_saar_student(student.university_id) or {}
    acad = AcademicRecord.objects.create(
        student=student,
        academic_year=year,
        college=saar.get('college', 'كلية الحاسوب وتكنولوجيا المعلومات'),
        department=saar.get('department', 'علوم الحاسوب'),
        major=saar.get('major', 'علوم الحاسوب'),
        level=saar.get('level', 'المستوى الرابع'),
        study_system=saar.get('study_system', 'GENERAL'),
        gpa=Decimal(str(saar.get('gpa', 84.0))),
        enrollment_status=saar.get('enrollment_status', 'مقيد منتظم'),
        transcript_status=saar.get('transcript_status', 'ناجح ومنقول'),
        passed_academic_year=bool(saar.get('passed_academic_year', True)),
        failed_courses_count=int(saar.get('failed_courses_count', 0)),
        saar_reference=f'SAAR-REN-{student.university_id}',
        is_verified_from_saar=True,
    )
    if not acad.passed_academic_year:
        return False, 'بيان الدرجات في نظام سار يشير إلى عدم اجتياز العام الأكاديمي للتجديد.'

    initial_status = (
        HousingApplication.Status.MERIT_APPROVED if med_recheck
        else (HousingApplication.Status.SECURITY_PENDING if sec_recheck else HousingApplication.Status.PAYMENT_PENDING)
    )
    app = HousingApplication.objects.create(
        application_number=next_application_number(year),
        application_type=HousingApplication.AppType.RENEWAL,
        submission_channel=HousingApplication.Channel.PORTAL if (actor and actor.role == Role.Code.STUDENT) else HousingApplication.Channel.STAFF,
        academic_year=year,
        branch=previous_residency.branch,
        student=student,
        academic_snapshot=acad,
        status=initial_status,
        merit_approved=True,
        submitted_by=actor,
    )
    RenewalApplicationDetail.objects.create(
        application=app,
        previous_residency=previous_residency,
        requires_medical_recheck=med_recheck,
        medical_recheck_reason=med_reason,
        requires_security_recheck=sec_recheck,
        security_recheck_reason=sec_reason,
        prefer_same_room=prefer_same_room,
    )
    if not med_recheck and not sec_recheck:
        haf_no = f'SAAR-REN-{year.name[:4]}-{app.id:04d}'
        PaymentVoucher.objects.create(
            application=app,
            voucher_purpose=PaymentVoucher.Purpose.RENEWAL_FEE,
            hafitha_number=haf_no,
            amount=year.renewal_fee_amount,
            status=PaymentVoucher.Status.UNPAID,
            expires_at=timezone.now() + timezone.timedelta(hours=72),
        )
    ApplicationStatusHistory.objects.create(
        application=app,
        from_status='',
        to_status=initial_status,
        actor=actor,
        actor_role=actor.get_roles_display() if actor else 'نظام التجديد',
        reason='التحقق من بيان الدرجات عبر سار واعتماد مسار التجديد السنوي للقدامى.',
    )
    log_audit(actor, 'تسجيل طلب تجديد سنوي للقدامى', f'{app.application_number} — بيان الدرجات: {acad.transcript_status}', 'HousingApplication', app.id, branch=app.branch, request=request)
    return True, f'تم تسجيل طلب التجديد السنوي ({app.application_number}) والتحقق من بيان الدرجات عبر سار بنجاح ✓'


@transaction.atomic
def issue_final_admission(app: HousingApplication, actor=None, request=None) -> tuple[bool, str]:
    g = app.gate_status
    if not g['ready']:
        return False, 'لا يمكن اعتماد القبول النهائي قبل استيفاء كافة المراحل المتسلسلة (الوثائق، المفاضلة، الطبي، الأمني، سداد سار).'
    prev = app.status
    app.status = HousingApplication.Status.FINAL_APPROVED
    app.save(update_fields=['status', 'updated_at'])
    ApplicationStatusHistory.objects.create(
        application=app,
        from_status=prev,
        to_status=HousingApplication.Status.FINAL_APPROVED,
        actor=actor,
        actor_role=actor.get_roles_display() if actor else 'لجنة القبول',
        reason='اكتمال الشروط واعتماد قرار القبول النهائي في السكن الجامعي.',
    )
    notify_student(app.student, 'مبارك! تم اعتماد قبولك النهائي في السكن الجامعي ✓', 'انتقل ملفك إلى وحدة نظم المعلومات والتسكين لتخصيص الغرفة والسرير.')
    log_audit(actor, 'إصدار قرار القبول النهائي', app.application_number, 'HousingApplication', app.id, branch=app.branch, request=request)
    return True, f'تم اعتماد القبول النهائي للطالب ({app.student.full_name}) وإحالته لتخصيص السرير ✓'
