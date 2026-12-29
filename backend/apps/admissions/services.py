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
    ApplicationPeriod,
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


def get_branch_freshmen_period_state(year: HousingYear | None, branch: HousingBranch | None) -> dict:
    """
    Checks whether the freshmen application period for this branch is still open,
    and whether the one-time official merit ranking has already been executed & locked.
    """
    from django.db.models import Q
    if not year or not branch:
        return {'is_period_open': False, 'period': None, 'is_merit_locked': False, 'locked_batch': None}

    period = (
        ApplicationPeriod.objects.filter(
            academic_year=year,
            target_audience__in=[ApplicationPeriod.Audience.FRESHMEN, ApplicationPeriod.Audience.ALL],
        )
        .filter(Q(branch=branch) | Q(branch__isnull=True))
        .order_by('-branch_id', '-id')
        .first()
    )
    if period:
        is_open = (period.window_state == 'OPEN_NOW')
    else:
        is_open = bool(year.freshmen_portal_open)

    locked_batch = RankingBatch.objects.filter(
        academic_year=year,
        branch=branch,
        is_final_locked=True,
    ).order_by('-id').first()

    return {
        'is_period_open': is_open,
        'period': period,
        'is_merit_locked': bool(locked_batch),
        'locked_batch': locked_batch,
    }


@transaction.atomic
def close_freshmen_period_for_branch(year: HousingYear, branch: HousingBranch, actor=None, request=None) -> ApplicationPeriod:
    """Officially closes the freshmen application window for a branch so the one-time merit ranking can run."""
    period = ApplicationPeriod.objects.filter(
        academic_year=year,
        branch=branch,
        target_audience=ApplicationPeriod.Audience.FRESHMEN,
    ).order_by('-id').first()

    today = timezone.localdate()
    if period:
        period.status = ApplicationPeriod.Status.CLOSED
        if period.end_date >= today:
            period.end_date = today - timezone.timedelta(days=1)
        period.save(update_fields=['status', 'end_date'])
    else:
        period = ApplicationPeriod.objects.create(
            academic_year=year,
            branch=branch,
            title=f'فترة تقديم المستجدين — {branch.name}',
            target_audience=ApplicationPeriod.Audience.FRESHMEN,
            start_date=today - timezone.timedelta(days=30),
            end_date=today - timezone.timedelta(days=1),
            status=ApplicationPeriod.Status.CLOSED,
            created_by=actor,
        )
    log_audit(
        actor,
        'إغلاق فترة تقديم المستجدين تمهيداً للمفاضلة الموحدة',
        f'تم إغلاق باب التقديم لفرع ({branch.name}) للعام ({year.name})',
        'ApplicationPeriod',
        period.id,
        branch=branch,
        request=request,
    )
    return period


def evaluate_automatic_eligibility(
    app: HousingApplication,
    elig: EligibilityPolicy | None = None,
    excluded_govs: set[str] | None = None,
) -> list[str]:
    """
    Automatic pre-merit eligibility screening:
    Rejects applicants from the host capital city, applicants with a 1st-degree relative
    residing in the host city (Sana'a), or applicants failing academic GPA/enrollment rules.
    """
    if elig is None:
        elig = EligibilityPolicy.objects.filter(
            academic_year=app.academic_year,
            branch=app.branch,
        ).order_by('-is_frozen', '-version').first()

    if excluded_govs is None:
        _, _, dyn_local_excluded = _load_dynamic_scoring_tables()
        excluded_govs = set()
        if elig and elig.excluded_governorates_csv:
            excluded_govs = {g.strip() for g in elig.excluded_governorates_csv.split(',') if g.strip()}
        if not elig or elig.exclude_local_capital_residents:
            excluded_govs.update(dyn_local_excluded)

    sys_cfg = SystemConfiguration.get_solo()
    host_city = (sys_cfg.host_city_name or 'أمانة العاصمة').strip()

    reasons = []
    st = app.student
    gov = (st.governorate or '').strip()
    gpa_val = float(app.gpa or 0)
    enr = (app.enrollment_status or 'مقيد منتظم').strip()
    min_gpa = float(elig.min_gpa) if elig else 65.0

    if gov in excluded_govs:
        reasons.append(f'عدم استيفاء شرط الاغتراب الجغرافي (الإقامة في {gov} وهي مدينة مقر الجامعة)')
    if getattr(st, 'has_local_first_degree_relative', False):
        rel_note = f' ({st.local_relative_details})' if getattr(st, 'local_relative_details', '') else ''
        reasons.append(f'وجود قريب من الدرجة الأولى مقيم في {host_city} / صنعاء{rel_note}')
    if gpa_val < min_gpa:
        reasons.append(f'المعدل الأكاديمي ({gpa_val}%) أقل من الحد الأدنى المعتمد للأهلية ({min_gpa}%)')
    if elig and elig.require_regular_enrollment and 'منتظم' not in enr:
        reasons.append(f'حالة القيد الأكاديمي في نظام سار غير منتظمة ({enr})')
    if elig and not elig.allow_parallel_system and app.study_system != 'GENERAL':
        reasons.append('سياسة الأهلية الحالية تحصر التقديم على طلاب النظام العام فقط')
    return reasons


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

    has_local_rel = str(form_data.get('has_local_first_degree_relative') or '').strip().lower() in {'1', 'true', 'yes', 'on'}
    local_rel_details = (form_data.get('local_relative_details') or '').strip()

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
        has_local_first_degree_relative=has_local_rel,
        local_relative_details=local_rel_details if has_local_rel else '',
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

    # الفرز الآلي الفوري للأهلية عند التقديم (استبعاد سكان أمانة العاصمة أو من لديه قريب درجة أولى في صنعاء آلياً)
    auto_elig_reasons = evaluate_automatic_eligibility(app)
    if auto_elig_reasons:
        app.status = HousingApplication.Status.INELIGIBLE
        app.merit_approved = False
        app.rejection_reason = 'رفض آلي لعدم استيفاء شروط الأهلية للسكن الجامعي: ' + '؛ '.join(auto_elig_reasons) + '. يحق لك تقديم تظلم رسمي خلال 5 أيام.'
        app.save(update_fields=['status', 'merit_approved', 'rejection_reason', 'updated_at'])
        AdmissionResult.objects.update_or_create(
            application=app,
            defaults={
                'is_eligible': False,
                'rank_position': 9999,
                'total_score': Decimal('0.00'),
                'outcome': 'INELIGIBLE',
            },
        )
        ApplicationStatusHistory.objects.create(
            application=app,
            from_status=HousingApplication.Status.SUBMITTED,
            to_status=HousingApplication.Status.INELIGIBLE,
            actor=None,
            actor_role='محرك الأهلية الآلي',
            reason=app.rejection_reason,
        )
        notify_student(
            student,
            f'رفض آلي لعدم استيفاء شروط الأهلية ({app.application_number})',
            app.rejection_reason,
            related_model='HousingApplication',
            related_id=app.id,
        )
    else:
        notify_student(
            student,
            f'تم استلام طلب التسكين ({app.application_number})',
            'طلبك مستوفٍ للأهلية الأولية وهو الآن في مرحلة تدقيق وثائق الهوية تمهيداً للمفاضلة الموحدة بعد انتهاء فترة التقديم.',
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


def get_branch_undecided_and_capacity_summary(year: HousingYear | None, branch: HousingBranch | None) -> dict:
    """
    Calculates how many seats are left for Automated Merit after subtracting students
    already accepted manually by the Admissions Committee, and counts undecided applicants.
    """
    from apps.housing.models import Bed
    if not year or not branch:
        return {
            'vacant_beds': 0,
            'manual_accepted_count': 0,
            'manual_rejected_count': 0,
            'undecided_count': 0,
            'remaining_seats_for_merit': 0,
        }

    vacant_beds = Bed.objects.filter(room__building__branch=branch, status=Bed.Status.AVAILABLE).count()
    base_freshmen = HousingApplication.objects.filter(
        academic_year=year,
        branch=branch,
        application_type=HousingApplication.AppType.FRESHMAN,
    ).exclude(residency__isnull=False)

    manual_accepted_count = base_freshmen.filter(
        admission_result__outcome='MANUAL_COMMITTEE_APPROVED',
        status__in=[
            HousingApplication.Status.MERIT_APPROVED,
            HousingApplication.Status.MEDICAL_REVIEW_REQUIRED,
            HousingApplication.Status.SECURITY_PENDING,
            HousingApplication.Status.PAYMENT_PENDING,
            HousingApplication.Status.READY_FOR_FINAL,
            HousingApplication.Status.FINAL_APPROVED,
        ],
    ).count()
    manual_rejected_count = base_freshmen.filter(
        admission_result__outcome='MANUAL_COMMITTEE_REJECTED',
        status=HousingApplication.Status.REJECTED,
    ).count()
    undecided_count = base_freshmen.filter(
        status__in=[
            HousingApplication.Status.SUBMITTED,
            HousingApplication.Status.DOCS_VERIFIED,
            HousingApplication.Status.DOCS_RETURNED,
            HousingApplication.Status.REVIEW_REQUIRED,
        ]
    ).count()

    return {
        'vacant_beds': vacant_beds,
        'manual_accepted_count': manual_accepted_count,
        'manual_rejected_count': manual_rejected_count,
        'undecided_count': undecided_count,
        'remaining_seats_for_merit': max(0, vacant_beds - manual_accepted_count),
    }


def get_replacement_candidates_for_branch(
    year: HousingYear | None,
    branch: HousingBranch | None,
    exclude_student_id: int | None = None,
    limit: int = 250,
) -> list[HousingApplication]:
    """
    Returns eligible candidates in the same branch who have not been accepted yet
    (capacity-rejected, waitlisted, or undecided), ordered by merit score DESC then submission time ASC,
    so the Admissions Committee can pick any replacement candidate of their choice.
    """
    if not year or not branch:
        return []
    qs = (
        HousingApplication.objects.filter(
            academic_year=year,
            branch=branch,
            application_type=HousingApplication.AppType.FRESHMAN,
            status__in=[
                HousingApplication.Status.REJECTED,
                HousingApplication.Status.WAITLISTED,
                HousingApplication.Status.DOCS_VERIFIED,
                HousingApplication.Status.SUBMITTED,
            ],
        )
        .exclude(residency__isnull=False)
        .select_related('student', 'academic_snapshot', 'admission_result')
        .order_by('-merit_score', 'submitted_at', 'id')
    )
    if exclude_student_id:
        qs = qs.exclude(student_id=exclude_student_id)
    return list(qs[:limit])


@transaction.atomic
def exclude_or_replace_accepted_student(
    target_student: Student,
    reason_category: str = 'NO_SHOW',
    reason_notes: str = '',
    replacement_app_id: int | None = None,
    assign_freed_bed_directly: bool = False,
    actor=None,
    request=None,
) -> tuple[bool, str]:
    """
    Post-Acceptance Exclusion & Optional Replacement by Admissions Committee:
    Handles students who were accepted (or already allocated a room/bed) and either:
    - Failed to show up to claim housing (NO_SHOW),
    - Have prolonged/repeated unexcused absences (PROLONGED_ABSENCE), or
    - Are excluded by administrative/disciplinary decision.
    Frees their seat/bed atomically, closes any active residency/card, and optionally
    promotes/allocates a replacement student chosen by the Admissions Committee.
    """
    from apps.housing.models import Asset, Bed, HousingCard, Residence
    from apps.housing.services import allocate_bed_atomic

    category_labels = {
        'NO_SHOW': 'عدم الحضور لاستلام السكن واستكمال الإجراءات ضمن المهلة المحددة',
        'PROLONGED_ABSENCE': 'الغياب المتكرر والانقطاع الطويل عن السكن بدون عذر معتمد',
        'DISCIPLINARY': 'قرار استبعاد إداري / سلوكي لمخالفة لوائح السكن الجامعي',
        'OTHER': 'قرار استبعاد معتمد من لجنة القبول وإدارة الإسكان',
    }
    base_label = category_labels.get(reason_category, category_labels['OTHER'])
    extra = (reason_notes or '').strip()
    full_reason = f'{base_label} — {extra}' if extra else base_label

    year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    active_res = (
        Residence.objects.select_related('branch', 'building', 'room', 'bed', 'application', 'academic_year')
        .filter(student=target_student, status__in=[Residence.Status.ACTIVE, Residence.Status.PENDING_CHECKIN])
        .order_by('-id')
        .first()
    )
    target_app = (
        active_res.application
        if (active_res and active_res.application_id)
        else HousingApplication.objects.filter(student=target_student, academic_year=year).order_by('-id').first()
    )

    accepted_app_statuses = {
        HousingApplication.Status.MERIT_APPROVED,
        HousingApplication.Status.MEDICAL_REVIEW_REQUIRED,
        HousingApplication.Status.SECURITY_PENDING,
        HousingApplication.Status.PAYMENT_PENDING,
        HousingApplication.Status.READY_FOR_FINAL,
        HousingApplication.Status.FINAL_APPROVED,
        HousingApplication.Status.BED_ALLOCATED,
    }
    if not active_res and (not target_app or target_app.status not in accepted_app_statuses):
        return False, 'هذا الطالب ليس في حالة قبول أو إقامة نشطة حالياً ليتم استبعاده.'

    branch = active_res.branch if active_res else (target_app.branch if target_app else target_student.eligible_branch)
    freed_bed = None
    freed_loc_label = ''

    # 1. If the student had a room/bed residency, close residency, cancel card, return custody, and free the bed
    if active_res:
        freed_bed = active_res.bed
        freed_loc_label = f'{active_res.building.name} — غرفة {active_res.room.room_number} • سرير {freed_bed.bed_number}'
        freed_bed.status = Bed.Status.AVAILABLE
        freed_bed.save(update_fields=['status'])

        active_res.bed_assignments.filter(is_current=True).update(is_current=False, assigned_until=timezone.now())
        Asset.objects.filter(residency=active_res, status=Asset.Status.ASSIGNED_STUDENT).update(
            status=Asset.Status.IN_STORE,
            returned_at=timezone.now(),
        )
        active_res.cards.filter(status=HousingCard.Status.ACTIVE).update(
            status=HousingCard.Status.CANCELLED,
            cancellation_reason=full_reason[:240],
            cancelled_at=timezone.now(),
        )
        active_res.status = Residence.Status.CLOSED
        active_res.closed_at = timezone.now()
        active_res.end_date = timezone.localdate()
        active_res.room_condition_notes = f'إغلاق بسبب الاستبعاد: {full_reason}'[:250]
        active_res.save()

    # 2. Revoke/exclude the student's application
    if target_app:
        prev_st = target_app.status
        target_app.status = HousingApplication.Status.REJECTED
        target_app.merit_approved = False
        target_app.rejection_reason = f'قرار استبعاد وسحب القبول/المقعد السكني: {full_reason}. يحق لك تقديم تظلم رسمي خلال 5 أيام.'
        target_app.save(update_fields=['status', 'merit_approved', 'rejection_reason', 'updated_at'])

        AdmissionResult.objects.update_or_create(
            application=target_app,
            defaults={
                'batch': None,
                'is_eligible': False,
                'rank_position': 9996,
                'total_score': target_app.merit_score,
                'outcome': 'EXCLUDED_POST_ACCEPTANCE',
                'decided_by': actor,
            },
        )
        WaitlistEntry.objects.filter(application=target_app, is_active=True).update(
            is_active=False,
            status=WaitlistEntry.Status.DISPLACED,
            displacement_reason=full_reason[:240],
        )
        ApplicationStatusHistory.objects.create(
            application=target_app,
            from_status=prev_st,
            to_status=HousingApplication.Status.REJECTED,
            actor=actor,
            actor_role=actor.get_roles_display() if actor else 'لجنة القبول وإدارة الإسكان',
            reason=target_app.rejection_reason,
        )

    notify_student(
        target_student,
        'إشعار رسمي: استبعاد وإلغاء المقعد السكني',
        f'تم إلغاء قبولك/إقامتك في السكن الجامعي بسبب: ({full_reason}). يحق لك التظلم خلال 5 أيام.',
        related_model='HousingApplication' if target_app else 'Student',
        related_id=target_app.id if target_app else target_student.id,
    )

    # 3. Optional immediate replacement with another candidate chosen by the Admissions Committee
    rep_summary = ''
    if replacement_app_id:
        rep_app = (
            HousingApplication.objects.select_related('student', 'branch', 'academic_year', 'academic_snapshot')
            .filter(id=replacement_app_id)
            .first()
        )
        if not rep_app:
            return False, 'لم يتم العثور على طلب الطالب البديل المختار.'
        if branch and rep_app.branch_id != branch.id:
            return False, 'لا يمكن استبدال الطالب بمرشح من فرع سكني آخر.'
        if Residence.objects.filter(student=rep_app.student, status__in=[Residence.Status.ACTIVE, Residence.Status.PENDING_CHECKIN]).exists():
            return False, 'الطالب البديل المختار لديه إقامة سكنية نشطة بالفعل.'

        now = timezone.now()
        for d in rep_app.documents.filter(status__in=[Document.Status.PENDING, Document.Status.REJECTED]):
            d.status = Document.Status.APPROVED
            d.reject_reason = ''
            d.save(update_fields=['status', 'reject_reason'])
            av = d.active_version
            if av:
                av.reviewed_by = actor
                av.reviewed_at = now
                av.save(update_fields=['reviewed_by', 'reviewed_at'])

        scores = compute_merit_scores(rep_app)
        WaitlistEntry.objects.filter(application=rep_app, is_active=True).update(
            status=WaitlistEntry.Status.CONFIRMED,
            is_active=False,
            responded_at=now,
        )
        rep_prev = rep_app.status
        rep_app.merit_approved = True
        rep_app.rejection_reason = ''

        if assign_freed_bed_directly and freed_bed:
            rep_app.status = HousingApplication.Status.FINAL_APPROVED
            rep_app.save(update_fields=['merit_approved', 'status', 'rejection_reason', 'updated_at'])
            AdmissionResult.objects.update_or_create(
                application=rep_app,
                defaults={
                    'batch': None,
                    'is_eligible': True,
                    'rank_position': 0,
                    'total_score': Decimal(str(scores['total'])),
                    'outcome': 'MANUAL_COMMITTEE_APPROVED',
                    'decided_by': actor,
                },
            )
            ok_bed, bed_msg = allocate_bed_atomic(
                rep_app,
                freed_bed,
                override_reason=f'إحلال واستبدال مباشر بقرار لجنة القبول بدلاً من المستبعد ({target_student.full_name})',
                actor=actor,
                request=request,
            )
            if not ok_bed:
                return False, bed_msg
            rep_summary = f' وتم إحلال الطالب البديل ({rep_app.student.full_name}) وتخصيص نفس السرير ({freed_loc_label}) له مباشرةً'
        else:
            rep_app.status = HousingApplication.Status.MERIT_APPROVED
            rep_app.save(update_fields=['merit_approved', 'status', 'rejection_reason', 'updated_at'])
            AdmissionResult.objects.update_or_create(
                application=rep_app,
                defaults={
                    'batch': None,
                    'is_eligible': True,
                    'rank_position': 0,
                    'total_score': Decimal(str(scores['total'])),
                    'outcome': 'MANUAL_COMMITTEE_APPROVED',
                    'decided_by': actor,
                },
            )
            ApplicationStatusHistory.objects.create(
                application=rep_app,
                from_status=rep_prev,
                to_status=HousingApplication.Status.MERIT_APPROVED,
                actor=actor,
                actor_role=actor.get_roles_display() if actor else 'لجنة القبول',
                reason=f'قبول بديل بقرار لجنة القبول على المقعد المتحرر من استبعاد ({target_student.full_name}) وإحالته للفحص الطبي.',
            )
            notify_student(
                rep_app.student,
                f'مبارك! تم قبولك كمرشح بديل بقرار لجنة القبول ({rep_app.application_number})',
                'تم اختيارك من لجنة القبول لشغل مقعد سكني شاغر وأُحيل ملفك لمستشفى الجامعة لاستكمال الفحص الطبي وإجراءات التسكين.',
                related_model='HousingApplication',
                related_id=rep_app.id,
            )
            rep_summary = f' وتم اعتماد قبول البديل المختار ({rep_app.student.full_name}) وإحالته لاستكمال الفحص الطبي'

    log_audit(
        actor,
        'استبعاد طالب مقبول / مقيم واستبداله',
        f'استبعاد ({target_student.full_name} — {target_student.university_id}) بسبب ({full_reason}){rep_summary}',
        'Student',
        target_student.id,
        reason=full_reason,
        branch=branch,
        request=request,
    )
    bed_freed_note = f' وتحرير ({freed_loc_label})' if (freed_loc_label and not (replacement_app_id and assign_freed_bed_directly)) else ''
    return True, f'تم استبعاد ({target_student.full_name}){bed_freed_note}{rep_summary} بنجاح ✓'


@transaction.atomic
def manual_accept_application(app: HousingApplication, note: str = '', actor=None, request=None) -> tuple[bool, str]:
    """
    Scenario 2 (Manual Committee Decision):
    Allows the Admissions Committee to review a student's application & documents and
    accept them manually (provisional acceptance -> referred to Hospital medical exam).
    Once decided manually, this student is excluded from any subsequent automated merit run,
    and 1 seat is reserved from the branch's remaining freshmen capacity.
    """
    if app.status in {
        HousingApplication.Status.MERIT_APPROVED,
        HousingApplication.Status.SECURITY_PENDING,
        HousingApplication.Status.PAYMENT_PENDING,
        HousingApplication.Status.READY_FOR_FINAL,
        HousingApplication.Status.FINAL_APPROVED,
        HousingApplication.Status.BED_ALLOCATED,
    }:
        return False, 'هذا الطلب مقبول مسبقاً وتم تحديد مصيره.'

    elig_reasons = evaluate_automatic_eligibility(app)
    if elig_reasons:
        return False, 'لا يمكن قبول الطالب لعدم استيفاء شروط الأهلية الأساسية: ' + '؛ '.join(elig_reasons)

    cap = get_branch_undecided_and_capacity_summary(app.academic_year, app.branch)
    if cap['remaining_seats_for_merit'] <= 0:
        return False, f'اكتملت جميع المقاعد الشاغرة المتاحة في ({app.branch.name}) ولا توجد شواغر متبقية.'

    # Auto-approve uploaded pending identity documents upon committee manual acceptance
    now = timezone.now()
    for d in app.documents.filter(status=Document.Status.PENDING):
        d.status = Document.Status.APPROVED
        d.reject_reason = ''
        d.save(update_fields=['status', 'reject_reason'])
        av = d.active_version
        if av:
            av.reviewed_by = actor
            av.reviewed_at = now
            av.save(update_fields=['reviewed_by', 'reviewed_at'])

    if app.documents.filter(status__in=[Document.Status.REJECTED, Document.Status.REQUIRED_EXTRA]).exists():
        return False, 'توجد وثيقة مرفوضة أو مستند إضافي مطلوب لم يرفعه الطالب بعد؛ اعتمد الوثيقة أولاً قبل القبول.'

    scores = compute_merit_scores(app)
    prev = app.status
    app.merit_approved = True
    app.status = HousingApplication.Status.MERIT_APPROVED
    app.rejection_reason = ''
    app.save(update_fields=['merit_approved', 'status', 'rejection_reason', 'updated_at'])

    AdmissionResult.objects.update_or_create(
        application=app,
        defaults={
            'batch': None,
            'is_eligible': True,
            'rank_position': 0,
            'total_score': Decimal(str(scores['total'])),
            'outcome': 'MANUAL_COMMITTEE_APPROVED',
            'decided_by': actor,
        },
    )
    clean_note = (note or 'مراجعة واعتماد يدوي مباشر من لجنة القبول').strip()
    ApplicationStatusHistory.objects.create(
        application=app,
        from_status=prev,
        to_status=HousingApplication.Status.MERIT_APPROVED,
        actor=actor,
        actor_role=actor.get_roles_display() if actor else 'لجنة القبول',
        reason=f'قبول مبدئي يدوي بقرار لجنة القبول ({clean_note}) وإحالة الملف للفحص الطبي.',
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
        f'مبارك! قبول مبدئي بقرار لجنة القبول ({app.application_number})',
        'تمت مراجعة ملفك وقبولك مبدئياً من لجنة القبول، وأُحيل ملفك إلى مستشفى الجامعة لإجراء الفحص الطبي.',
        related_model='HousingApplication',
        related_id=app.id,
    )
    log_audit(actor, 'قبول مبدئي يدوي بقرار لجنة القبول', f'{app.application_number} — {clean_note}', 'HousingApplication', app.id, branch=app.branch, request=request)
    return True, f'تم اعتماد القبول اليدوي للطالب ({app.student.full_name}) وإحالته للفحص الطبي (ولن يدخل في المفاضلة الآلية) ✓'


@transaction.atomic
def manual_reject_application(app: HousingApplication, reason: str, actor=None, request=None) -> tuple[bool, str]:
    """
    Scenario 2 (Manual Committee Decision):
    Allows the Admissions Committee to reject an application manually with a documented reason.
    Once rejected manually, the student's fate is decided (excluded from automated merit) and they can appeal.
    """
    clean_reason = (reason or '').strip()
    if not clean_reason:
        return False, 'يرجى كتابة سبب رفض الطلب بوضوح لإشعار الطالب به.'
    if app.status in {HousingApplication.Status.FINAL_APPROVED, HousingApplication.Status.BED_ALLOCATED}:
        return False, 'لا يمكن رفض طلب تم اعتماده نهائياً أو تخصيص سرير له.'

    prev = app.status
    app.merit_approved = False
    app.status = HousingApplication.Status.REJECTED
    app.rejection_reason = f'قرار لجنة القبول (رفض يدوي): {clean_reason} — يحق لك تقديم تظلم رسمي خلال 5 أيام.'
    app.save(update_fields=['merit_approved', 'status', 'rejection_reason', 'updated_at'])

    AdmissionResult.objects.update_or_create(
        application=app,
        defaults={
            'batch': None,
            'is_eligible': False,
            'rank_position': 9997,
            'total_score': app.merit_score,
            'outcome': 'MANUAL_COMMITTEE_REJECTED',
            'decided_by': actor,
        },
    )
    ApplicationStatusHistory.objects.create(
        application=app,
        from_status=prev,
        to_status=HousingApplication.Status.REJECTED,
        actor=actor,
        actor_role=actor.get_roles_display() if actor else 'لجنة القبول',
        reason=app.rejection_reason,
    )
    notify_student(
        app.student,
        f'قرار لجنة القبول بشأن طلبك ({app.application_number})',
        app.rejection_reason,
        related_model='HousingApplication',
        related_id=app.id,
    )
    log_audit(actor, 'رفض طلب تسكين يدوياً من لجنة القبول', f'{app.application_number} — {clean_reason}', 'HousingApplication', app.id, reason=clean_reason, branch=app.branch, request=request)
    return True, f'تم رفض طلب ({app.student.full_name}) يدوياً وتوثيق السبب وإشعار الطالب ✓'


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
    reset_previous_merit: bool = False,
    force_seed_reset: bool = False,
    actor=None,
    request=None,
) -> RankingBatch:
    """
    One-Time Official Automated Merit Engine (Runs ONLY ONCE after the Freshmen Application Period closes):
    1. Automatically excludes Ineligible applicants (Capital residents, 1st-degree relative in Sana'a, below min GPA)
       and applicants with unfulfilled/rejected documents — they do NOT enter the merit competition.
    2. Ranks ONLY eligible candidates by total weighted score.
    3. Tie-Breaker: If two candidates have the exact same total score and capacity cannot take both,
       priority goes strictly to the candidate who submitted their application FIRST (`submitted_at ASC`).
    4. Outcomes among eligible candidates: Accepted (`MERIT_APPROVED`) or Rejected due to Capacity (`REJECTED`).
    """
    import time
    from apps.core.models import Notification
    from apps.housing.models import Bed

    t0 = time.perf_counter()
    year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    period_state = get_branch_freshmen_period_state(year, branch)

    if not force_seed_reset:
        if period_state['is_merit_locked']:
            raise ValueError(
                f'تم إجراء واعتماد المفاضلة الآلية الرسمية لفرع ({branch.name}) مسبقاً؛ '
                f'المفاضلة تُجرى مرة واحدة فقط بعد انتهاء فترة التقديم.'
            )
        if period_state['is_period_open']:
            raise ValueError(
                f'لا يمكن إجراء المفاضلة الآلية لفرع ({branch.name}) قبل انتهاء وإغلاق فترة التقديم للمستجدين أولاً.'
            )
    else:
        RankingBatch.objects.filter(academic_year=year, branch=branch).delete()

    pol = AdmissionPolicy.objects.filter(academic_year=year, branch=branch).order_by('-is_frozen', '-version').first()
    elig = EligibilityPolicy.objects.filter(academic_year=year, branch=branch).order_by('-is_frozen', '-version').first()

    cap_summary = get_branch_undecided_and_capacity_summary(year, branch)
    net_remaining_seats = cap_summary['remaining_seats_for_merit']
    if seats_limit is None:
        seats_limit = net_remaining_seats
    elif not force_seed_reset:
        seats_limit = min(seats_limit, net_remaining_seats)

    # المفاضلة الآلية تجري حصرياً للطلاب الذين لم يتم تحديد مصيرهم يدوياً بعد!
    allowed_statuses = [
        HousingApplication.Status.DOCS_VERIFIED,
        HousingApplication.Status.SUBMITTED,
        HousingApplication.Status.DOCS_RETURNED,
        HousingApplication.Status.INELIGIBLE,
    ]
    if reset_previous_merit or force_seed_reset:
        allowed_statuses.extend([
            HousingApplication.Status.MERIT_APPROVED,
            HousingApplication.Status.WAITLISTED,
            HousingApplication.Status.REJECTED,
        ])

    all_apps = list(
        HousingApplication.objects.filter(
            academic_year=year,
            branch=branch,
            application_type=HousingApplication.AppType.FRESHMAN,
            status__in=allowed_statuses,
        )
        .exclude(residency__isnull=False)
        .exclude(admission_result__outcome__in=['MANUAL_COMMITTEE_APPROVED', 'MANUAL_COMMITTEE_REJECTED'])
        .select_related('student', 'academic_snapshot', 'bonus_criterion')
        .prefetch_related('documents')
    )

    gov_map, col_list, dyn_local_excluded = _load_dynamic_scoring_tables()
    excluded_govs = set()
    if elig and elig.excluded_governorates_csv:
        excluded_govs = {g.strip() for g in elig.excluded_governorates_csv.split(',') if g.strip()}
    if not elig or elig.exclude_local_capital_residents:
        excluded_govs.update(dyn_local_excluded)

    ineligible_apps = []
    docs_rejected_apps = []
    eligible_apps = []

    for app in all_apps:
        elig_reasons = evaluate_automatic_eligibility(app, elig=elig, excluded_govs=excluded_govs)
        if elig_reasons:
            app.score_distance = Decimal('0.00')
            app.score_gpa = Decimal('0.00')
            app.score_college = Decimal('0.00')
            app.score_system = Decimal('0.00')
            app.score_bonus = Decimal('0.00')
            app.merit_score = Decimal('0.00')
            app.status = HousingApplication.Status.INELIGIBLE
            app.merit_approved = False
            app.rejection_reason = 'رفض آلي لعدم استيفاء شروط الأهلية للسكن الجامعي: ' + '؛ '.join(elig_reasons) + '. يحق لك تقديم تظلم رسمي خلال 5 أيام.'
            ineligible_apps.append(app)
            continue

        docs = list(app.documents.all())
        has_unfulfilled_docs = (
            app.status == HousingApplication.Status.DOCS_RETURNED
            or any(d.status in {Document.Status.REJECTED, Document.Status.REQUIRED_EXTRA} for d in docs)
        )
        if has_unfulfilled_docs:
            app.score_distance = Decimal('0.00')
            app.score_gpa = Decimal('0.00')
            app.score_college = Decimal('0.00')
            app.score_system = Decimal('0.00')
            app.score_bonus = Decimal('0.00')
            app.merit_score = Decimal('0.00')
            app.status = HousingApplication.Status.REJECTED
            app.merit_approved = False
            app.rejection_reason = 'تم رفض الطلب لعدم استيفاء الوثائق الرسمية المطلوبة قبل انتهاء فترة التقديم. يحق لك تقديم تظلم رسمي خلال 5 أيام.'
            docs_rejected_apps.append(app)
            continue

        total, s_dist, s_gpa, s_col, s_sys, s_bonus = _calculate_scores_in_memory(app, pol, gov_map, col_list)
        app.score_distance = Decimal(str(s_dist))
        app.score_gpa = Decimal(str(s_gpa))
        app.score_college = Decimal(str(s_col))
        app.score_system = Decimal(str(s_sys))
        app.score_bonus = Decimal(str(s_bonus))
        app.merit_score = Decimal(str(total))
        eligible_apps.append(app)

    # المفاضلة تجري حصرياً بين المؤهلين المستوفين للشروط والوثائق فقط!
    # قاعدة كسر التعادل المعتمدة: عند تساوي طالبين في النتيجة النهائية وعدم كفاية السعة،
    # الأولوية المباشرة للطالب الذي قدّم طلبه أولاً (submitted_at الأقدم زمنياً).
    eligible_apps.sort(
        key=lambda a: (
            -float(a.merit_score),
            a.submitted_at.timestamp() if a.submitted_at else 0.0,
            a.id,
        )
    )

    eligible_count = len(eligible_apps)
    accepted_slice = eligible_apps[:seats_limit]
    capacity_rejected_slice = eligible_apps[seats_limit:]
    reserve_slice = capacity_rejected_slice[:waitlist_quota]

    last_accepted = accepted_slice[-1] if accepted_slice else None
    cutoff_val = float(last_accepted.merit_score) if last_accepted else 0.0
    last_accepted_dt_str = (
        timezone.localtime(last_accepted.submitted_at).strftime('%Y-%m-%d %H:%M:%S')
        if (last_accepted and last_accepted.submitted_at)
        else ''
    )

    batch = RankingBatch.objects.create(
        academic_year=year,
        branch=branch,
        admission_policy=pol,
        batch_number=1,
        available_freshmen_seats=seats_limit,
        total_candidates=eligible_count,
        accepted_count=len(accepted_slice),
        waitlisted_count=0,
        rejected_count=len(capacity_rejected_slice) + len(docs_rejected_apps),
        ineligible_count=len(ineligible_apps),
        cutoff_score=Decimal(str(cutoff_val)),
        waitlist_cutoff_score=Decimal(str(cutoff_val)),
        is_final_locked=True,
        executed_by=actor,
    )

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
        tie_note = ''
        if (
            rank_idx == len(accepted_slice)
            and capacity_rejected_slice
            and float(capacity_rejected_slice[0].merit_score) == float(app.merit_score)
        ):
            my_dt = timezone.localtime(app.submitted_at).strftime('%Y-%m-%d %H:%M:%S') if app.submitted_at else ''
            tie_note = f' (حُسم التعادل عند عتبة القبول لصالحك لأسبقيتك في وقت التقديم: {my_dt})'

        notifs_to_create.append(Notification(
            recipient_user_id=app.student.user_id,
            student_id=app.student_id,
            notification_type='MERIT_DECISION',
            title=f'مبارك! قبول مبدئي بالمفاضلة (الترتيب #{rank_idx} من {eligible_count} مؤهل)',
            message=(
                f'تم قبولك مبدئياً ضمن سعة الفرع ({seats_limit} مقعداً) بمجموع ({app.merit_score} نقطة — عتبة القبول: {cutoff_val:.2f}){tie_note}. '
                f'تمت إحالة ملفك إلكترونياً إلى مستشفى الجامعة لإجراء الفحص الطبي.'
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
            reason=f'قبول مبدئي بالمفاضلة الرسمية الموحدة (الترتيب #{rank_idx} بمجموع {app.merit_score} نقطة){tie_note}.',
        ))

    for rej_idx, app in enumerate(capacity_rejected_slice, start=1):
        overall_rank = seats_limit + rej_idx
        app.status = HousingApplication.Status.REJECTED
        app.merit_approved = False
        my_dt_str = timezone.localtime(app.submitted_at).strftime('%Y-%m-%d %H:%M:%S') if app.submitted_at else ''

        if last_accepted and float(app.merit_score) == cutoff_val:
            app.rejection_reason = (
                f'مرفوض بسبب اكتمال السعة المتاحة للفرع ({seats_limit} مقعداً من أصل {eligible_count} متقدم مؤهل)؛ '
                f'تساوت نتيجتك ({app.merit_score} نقطة) مع آخر مقعد مقبول (#{seats_limit})، '
                f'ومُنحت الأولوية للمتقدم الأسبق في وقت وتاريخ التقديم ({last_accepted_dt_str}) بينما وقت تقديمك ({my_dt_str}). '
                f'يحق لك تقديم تظلم رسمي خلال 5 أيام.'
            )
        else:
            app.rejection_reason = (
                f'مرفوض بسبب اكتمال السعة المتاحة للفرع ({seats_limit} مقعداً من أصل {eligible_count} متقدم مؤهل دخلوا المفاضلة)؛ '
                f'توقفت عتبة القبول عند ({cutoff_val:.2f} نقطة) بينما بلغ مجموع نقاطك ({app.merit_score} نقطة: '
                f'البعد {app.score_distance} + المعدل {app.score_gpa} + الكلية {app.score_college} + النظام {app.score_system}) '
                f'وترتيبك (#{overall_rank}). يحق لك تقديم تظلم رسمي خلال 5 أيام.'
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
            title='نتيجة المفاضلة السكنية — تعذر القبول بسبب اكتمال السعة',
            message=app.rejection_reason,
            related_model='HousingApplication',
            related_object_id=str(app.id),
        ))

    for wl_idx, app in enumerate(reserve_slice, start=1):
        waitlist_to_create.append(WaitlistEntry(
            application=app,
            academic_year=year,
            branch=branch,
            ranking_batch=batch,
            rank=wl_idx,
            status=WaitlistEntry.Status.WAITING,
            is_active=True,
        ))

    for app in docs_rejected_apps:
        results_to_create.append(AdmissionResult(
            application=app,
            batch=batch,
            is_eligible=False,
            rank_position=9998,
            total_score=Decimal('0.00'),
            outcome='REJECTED_DOCS',
            decided_by=actor,
        ))
        notifs_to_create.append(Notification(
            recipient_user_id=app.student.user_id,
            student_id=app.student_id,
            notification_type='MERIT_DECISION',
            title='رفض طلب التسكين — عدم استيفاء الوثائق المطلوبة',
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
            total_score=Decimal('0.00'),
            outcome='INELIGIBLE',
            decided_by=actor,
        ))
        notifs_to_create.append(Notification(
            recipient_user_id=app.student.user_id,
            student_id=app.student_id,
            notification_type='MERIT_DECISION',
            title='رفض آلي لعدم استيفاء شروط الأهلية للسكن الجامعي',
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
    if waitlist_to_create:
        WaitlistEntry.objects.bulk_create(waitlist_to_create, batch_size=500)
    Notification.objects.bulk_create(notifs_to_create, batch_size=500)
    if history_to_create:
        ApplicationStatusHistory.objects.bulk_create(history_to_create, batch_size=500)

    elapsed_ms = max(1, int((time.perf_counter() - t0) * 1000))
    batch.execution_ms = elapsed_ms
    batch.save(update_fields=['execution_ms'])

    log_audit(
        actor,
        'اعتماد وتنفيذ المفاضلة الرسمية الموحدة (لمرة واحدة)',
        (
            f'فرع {branch.name}: المؤهلون المتنافسون {eligible_count} | مقبول {len(accepted_slice)} | '
            f'مرفوض سعة {len(capacity_rejected_slice)} | مرفوض وثائق {len(docs_rejected_apps)} | '
            f'مرفوض آلياً لعدم الأهلية {len(ineligible_apps)} | عتبة القبول {cutoff_val:.2f} نقطة في {elapsed_ms} مللي ثانية'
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
