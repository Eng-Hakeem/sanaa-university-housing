"""
Core Analytics, Dashboard, Reports, Immutable Audit Log, Notifications, and Global Search Views.
Every single number and row comes 100% live from the SQLite/PostgreSQL database!
"""
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import PasswordResetRequest, Role, User, UserRole
from apps.admissions.models import HousingApplication, WaitlistEntry
from apps.clearances.models import Appeal, MedicalExamination, PaymentVoucher, SecurityApproval
from apps.core.models import AuditLog, Notification, SensitiveAccessLog, SystemConfiguration
from apps.core.permissions import get_user_scope
from apps.core.services import log_audit
from apps.governance.models import AdmissionPolicy, EligibilityPolicy, HousingBranch, HousingYear
from apps.housing.models import Bed, Building, Floor, HousingCard, Residence, Room
from apps.operations.models import AttendanceRecord, LatePermit, LeaveRequest, TransferRequest, Violation
from apps.saar.models import Student


def _build_role_dashboard_context(request) -> dict:
    user = request.user
    role = getattr(user, 'role', Role.Code.HOUSING_DIRECTOR)
    q = (request.GET.get('q') or '').strip()
    today = timezone.localdate()

    # 1. طبيب مستشفى الجامعة — لا يرى إلا الفحص الطبي وقائمة المحالين مع بحث ونقر مباشر!
    if role == Role.Code.HOSPITAL_STAFF:
        pending_qs = HousingApplication.objects.filter(
            status__in=[HousingApplication.Status.MERIT_APPROVED, HousingApplication.Status.MEDICAL_REVIEW_REQUIRED]
        ).select_related('student', 'branch', 'academic_snapshot').order_by('-merit_score', 'id')
        pending_total = pending_qs.count()
        if q:
            pending_qs = pending_qs.filter(
                Q(student__full_name__icontains=q)
                | Q(student__university_id__icontains=q)
                | Q(application_number__icontains=q)
                | Q(academic_snapshot__college__icontains=q)
            )
        exams_qs = MedicalExamination.objects.filter(is_current=True)
        rows = [
            {
                'url': reverse('hospital_exam_detail', args=[a.id]),
                'detail_url': reverse('student_full_detail', args=[a.student_id]),
                'primary': a.student.full_name,
                'badge_female': a.student.is_female,
                'code': f'{a.student.university_id} • {a.application_number}',
                'col3': f'{a.branch.name} — {a.college}',
                'col4': f'فصيلة {a.student.blood_type}',
                'status_text': 'بانتظار الفحص الطبي',
                'status_class': 'bg-warning-subtle text-dark border',
                'btn_text': 'إدخال نتيجة الفحص',
                'btn_icon': 'bi-clipboard2-pulse',
            }
            for a in pending_qs
        ]
        return {
            'role_mode': 'HOSPITAL',
            'dash_title': 'لوحة الفحص الطبي — مستشفى الكويت الجامعي',
            'dash_subtitle': 'ابحث عن الطالب أو الطالبة المحالة للفحص الطبي وانقر على السطر لإدخال نتيجة اللياقة الطبية مباشرة',
            'dash_icon': 'bi-hospital-fill',
            'quick_actions': [
                {'label': 'بوابة الفحص الطبي الكاملة', 'url': reverse('hospital_portal'), 'icon': 'bi-clipboard2-pulse', 'cls': 'btn-university'},
                {'label': 'سجل الفحوصات المنجزة', 'url': f"{reverse('hospital_portal')}?tab=completed", 'icon': 'bi-journal-medical', 'cls': 'btn-outline-success'},
            ],
            'kpis': [
                {'label': 'المحالون بانتظار الفحص', 'value': pending_total, 'border': 'border-warning', 'text': 'text-warning'},
                {'label': 'إجمالي من تم فحصهم', 'value': exams_qs.count(), 'border': 'border-primary', 'text': 'text-primary'},
                {'label': 'لائقون طبياً للسكن', 'value': exams_qs.filter(status='FIT').count(), 'border': 'border-success', 'text': 'text-success'},
                {'label': 'توجيه طابق أرضي / مراجعة', 'value': exams_qs.exclude(status='FIT').count(), 'border': 'border-info', 'text': 'text-info'},
            ],
            'queue_title': 'قائمة الطلاب المحالين للفحص الطبي',
            'queue_all_url': reverse('hospital_portal'),
            'searchable': True,
            'search_q': q,
            'search_placeholder': 'ابحث باسم الطالب، الرقم الجامعي، أو رقم الطلب...',
            'col_headers': ['الطالب / الطالبة', 'الرقم الجامعي والطلب', 'الفرع والكلية', 'فصيلة الدم', 'الحالة', 'الفحص'],
            'rows': rows,
        }

    # 2. ضابط الحرس الجامعي — لا يرى إلا التزكية الأمنية وتصاريح البوابة!
    if role == Role.Code.SECURITY_STAFF:
        pending_qs = HousingApplication.objects.filter(
            status=HousingApplication.Status.SECURITY_PENDING
        ).select_related('student', 'branch', 'academic_snapshot').order_by('-merit_score', 'id')
        pending_total = pending_qs.count()
        if q:
            pending_qs = pending_qs.filter(
                Q(student__full_name__icontains=q)
                | Q(student__university_id__icontains=q)
                | Q(application_number__icontains=q)
            )
        sec_qs = SecurityApproval.objects.filter(is_current=True)
        rows = [
            {
                'url': reverse('security_review_detail', args=[a.id]),
                'detail_url': reverse('student_full_detail', args=[a.student_id]),
                'primary': a.student.full_name,
                'badge_female': a.student.is_female,
                'code': f'{a.student.university_id} • {a.application_number}',
                'col3': f'{a.branch.name} — {a.college}',
                'col4': a.student.governorate,
                'status_text': 'بانتظار القرار الأمني',
                'status_class': 'bg-warning-subtle text-dark border',
                'btn_text': 'مراجعة واعتماد',
                'btn_icon': 'bi-shield-check',
            }
            for a in pending_qs
        ]
        return {
            'role_mode': 'SECURITY',
            'dash_title': 'لوحة التزكية الأمنية وبوابة السكن — الحرس الجامعي',
            'dash_subtitle': 'مراجعة ملفات المرشحين المجتازين للفحص الطبي والتحقق من تصاريح البوابة المسائية',
            'dash_icon': 'bi-shield-lock-fill',
            'quick_actions': [
                {'label': 'فاحص بوابة السكن (QR)', 'url': reverse('gate_scanner'), 'icon': 'bi-qr-code-scan', 'cls': 'btn-gold'},
                {'label': 'بوابة المراجعة الأمنية', 'url': reverse('security_portal'), 'icon': 'bi-shield-check', 'cls': 'btn-university'},
            ],
            'kpis': [
                {'label': 'بانتظار التزكية الأمنية', 'value': pending_total, 'border': 'border-warning', 'text': 'text-warning'},
                {'label': 'تزكيات أمنية معتمدة', 'value': sec_qs.filter(status='APPROVED').count(), 'border': 'border-success', 'text': 'text-success'},
                {'label': 'تصاريح تأخر سارية الليلة', 'value': LatePermit.objects.filter(permit_date=today, status='APPROVED').count(), 'border': 'border-primary', 'text': 'text-primary'},
                {'label': 'بطاقات مفقودة / موقوفة', 'value': HousingCard.objects.filter(status='LOST').count(), 'border': 'border-danger', 'text': 'text-danger'},
            ],
            'queue_title': 'المرشحون المحالون للمراجعة الأمنية',
            'queue_all_url': reverse('security_portal'),
            'searchable': True,
            'search_q': q,
            'search_placeholder': 'ابحث باسم الطالب أو الرقم الجامعي...',
            'col_headers': ['الطالب / الطالبة', 'الرقم الجامعي والطلب', 'الفرع والكلية', 'المحافظة', 'الحالة', 'المراجعة'],
            'rows': rows,
        }

    # 3. موظف التسجيل — مطابقة الهوية والتقديم الحضوري
    if role == Role.Code.REGISTRATION_STAFF:
        pending_qs = HousingApplication.objects.filter(
            status__in=[HousingApplication.Status.SUBMITTED, HousingApplication.Status.DOCS_RETURNED]
        ).select_related('student', 'branch', 'academic_snapshot').order_by('-submitted_at', '-id')
        if q:
            pending_qs = pending_qs.filter(
                Q(student__full_name__icontains=q) | Q(student__university_id__icontains=q) | Q(application_number__icontains=q)
            )
        rows = [
            {
                'url': reverse('application_detail', args=[a.id]),
                'detail_url': reverse('student_full_detail', args=[a.student_id]),
                'primary': a.student.full_name,
                'badge_female': a.student.is_female,
                'code': f'{a.student.university_id} • {a.application_number}',
                'col3': f'{a.branch.name} — {a.college}',
                'col4': a.student.governorate,
                'status_text': a.get_status_display(),
                'status_class': 'bg-warning-subtle text-dark border',
                'btn_text': 'تدقيق الوثائق',
                'btn_icon': 'bi-person-vcard',
            }
            for a in pending_qs
        ]
        return {
            'role_mode': 'REGISTRATION',
            'dash_title': 'لوحة التسجيل وتدقيق وثائق الهوية',
            'dash_subtitle': 'مراجعة صور البطاقة الشخصية والسيلفي للطلبات الجديدة وتسجيل التقديم الحضوري',
            'dash_icon': 'bi-person-check-fill',
            'quick_actions': [
                {'label': 'تقديم حضوري جديد', 'url': reverse('create_application'), 'icon': 'bi-person-plus', 'cls': 'btn-university'},
                {'label': 'سجل الطلبات', 'url': reverse('applications_list'), 'icon': 'bi-list-ul', 'cls': 'btn-outline-success'},
            ],
            'kpis': [
                {'label': 'بانتظار تدقيق الهوية', 'value': HousingApplication.objects.filter(status='SUBMITTED').count(), 'border': 'border-warning', 'text': 'text-warning'},
                {'label': 'معادة لاستكمال وثائق', 'value': HousingApplication.objects.filter(status='DOCS_RETURNED').count(), 'border': 'border-danger', 'text': 'text-danger'},
                {'label': 'موثقو الهوية للمفاضلة', 'value': HousingApplication.objects.filter(status='DOCS_VERIFIED').count(), 'border': 'border-success', 'text': 'text-success'},
                {'label': 'طلبات التقديم الحضوري', 'value': HousingApplication.objects.filter(submission_channel='STAFF').count(), 'border': 'border-primary', 'text': 'text-primary'},
            ],
            'queue_title': 'طلبات بانتظار تدقيق ومطابقة وثائق الهوية',
            'queue_all_url': f"{reverse('applications_list')}?status=SUBMITTED",
            'searchable': True,
            'search_q': q,
            'search_placeholder': 'ابحث باسم المتقدم أو رقم القيد...',
            'col_headers': ['المتقدم', 'الرقم الجامعي والطلب', 'الفرع والكلية', 'المحافظة', 'الحالة', 'التدقيق'],
            'rows': rows,
        }

    # 4. لجنة القبول والمفاضلة
    if role == Role.Code.ADMISSIONS_COMMITTEE:
        qs = HousingApplication.objects.filter(
            status__in=[
                HousingApplication.Status.PAYMENT_PENDING,
                HousingApplication.Status.READY_FOR_FINAL,
                HousingApplication.Status.FINAL_APPROVED,
                HousingApplication.Status.MERIT_APPROVED,
            ]
        ).select_related('student', 'branch', 'academic_snapshot').order_by('-merit_score', '-id')
        if q:
            qs = qs.filter(Q(student__full_name__icontains=q) | Q(student__university_id__icontains=q) | Q(application_number__icontains=q))
        rows = [
            {
                'url': reverse('application_detail', args=[a.id]),
                'detail_url': reverse('student_full_detail', args=[a.student_id]),
                'primary': a.student.full_name,
                'badge_female': a.student.is_female,
                'code': f'{a.student.university_id} • {a.application_number}',
                'col3': f'{a.branch.name} — {a.college}',
                'col4': f'{a.merit_score} نقطة',
                'status_text': a.get_status_display(),
                'status_class': 'bg-success-subtle text-success border',
                'btn_text': 'فتح الملف',
                'btn_icon': 'bi-folder2-open',
            }
            for a in qs
        ]
        return {
            'role_mode': 'ADMISSIONS',
            'dash_title': 'لوحة لجنة القبول ومحرك المفاضلة الآلية',
            'dash_subtitle': 'إدارة دفعات المفاضلة، قوائم الانتظار الاحتياطية، وإصدار قرارات القبول النهائي',
            'dash_icon': 'bi-calculator-fill',
            'quick_actions': [
                {'label': 'محرك المفاضلة الآلية', 'url': reverse('run_merit_ranking'), 'icon': 'bi-calculator', 'cls': 'btn-university'},
                {'label': 'قوائم الانتظار', 'url': reverse('waitlist'), 'icon': 'bi-hourglass-split', 'cls': 'btn-outline-warning text-dark'},
                {'label': 'القبول النهائي', 'url': reverse('final_admission'), 'icon': 'bi-patch-check', 'cls': 'btn-gold'},
            ],
            'kpis': [
                {'label': 'إجمالي متقدمي المفاضلة', 'value': HousingApplication.objects.filter(application_type='FRESHMAN').exclude(residency__isnull=False).count(), 'border': 'border-primary', 'text': 'text-primary'},
                {'label': 'المقبولون مبدئياً بالمفاضلة', 'value': HousingApplication.objects.filter(status='MERIT_APPROVED').count(), 'border': 'border-success', 'text': 'text-success'},
                {'label': 'قائمة الانتظار النشطة', 'value': WaitlistEntry.objects.filter(status='WAITING', is_active=True).count(), 'border': 'border-warning', 'text': 'text-warning'},
                {'label': 'مرفوضو السعة / الأهلية', 'value': HousingApplication.objects.filter(status__in=['REJECTED', 'INELIGIBLE']).count(), 'border': 'border-danger', 'text': 'text-danger'},
            ],
            'queue_title': 'أعلى المقبولين والملفات قيد الاستكمال للقبول النهائي',
            'queue_all_url': reverse('run_merit_ranking'),
            'searchable': True,
            'search_q': q,
            'search_placeholder': 'بحث سريع عن متقدم...',
            'col_headers': ['الطالب / الطالبة', 'الرقم الجامعي والطلب', 'الفرع والكلية', 'نقاط المفاضلة', 'المرحلة الحالية', 'الملف'],
            'rows': rows,
        }

    # 5. نيابة شؤون الطلاب وسار
    if role == Role.Code.STUDENT_AFFAIRS:
        appeals_qs = Appeal.objects.select_related('student', 'application').order_by('status', '-submitted_at')
        if q:
            appeals_qs = appeals_qs.filter(Q(student__full_name__icontains=q) | Q(student__university_id__icontains=q))
        rows = [
            {
                'url': reverse('appeals_portal'),
                'detail_url': reverse('student_full_detail', args=[ap.student_id]),
                'primary': ap.student.full_name,
                'badge_female': ap.student.is_female,
                'code': ap.student.university_id,
                'col3': ap.get_appeal_type_display(),
                'col4': (ap.student_statement or '')[:45],
                'status_text': ap.get_status_display(),
                'status_class': 'bg-warning-subtle text-dark border' if ap.status == 'PENDING' else 'bg-success-subtle text-success border',
                'btn_text': 'البت في التظلم',
                'btn_icon': 'bi-hammer',
            }
            for ap in appeals_qs
        ]
        return {
            'role_mode': 'AFFAIRS',
            'dash_title': 'لوحة نيابة شؤون الطلاب وحوافظ سار والتظلمات',
            'dash_subtitle': 'البت في التظلمات الرسمية ومراقبة سداد حوافظ الرسوم عبر نظام سار المالي',
            'dash_icon': 'bi-wallet2',
            'quick_actions': [
                {'label': 'بوابة التظلمات', 'url': reverse('appeals_portal'), 'icon': 'bi-hammer', 'cls': 'btn-university'},
                {'label': 'مراقبة حوافظ سار', 'url': reverse('saar_monitor'), 'icon': 'bi-wallet2', 'cls': 'btn-gold'},
            ],
            'kpis': [
                {'label': 'تظلمات بانتظار البت', 'value': Appeal.objects.filter(status='PENDING').count(), 'border': 'border-danger', 'text': 'text-danger'},
                {'label': 'حوافظ سار بانتظار السداد', 'value': PaymentVoucher.objects.exclude(status='PAID').count(), 'border': 'border-warning', 'text': 'text-warning'},
                {'label': 'حوافظ سار المسددة', 'value': PaymentVoucher.objects.filter(status='PAID').count(), 'border': 'border-success', 'text': 'text-success'},
                {'label': 'إعلانات وتعاميم منشورة', 'value': HousingApplication.objects.filter(application_type='RENEWAL').count(), 'border': 'border-primary', 'text': 'text-primary'},
            ],
            'queue_title': 'التظلمات المرفوعة من الطلاب والطالبات',
            'queue_all_url': reverse('appeals_portal'),
            'searchable': True,
            'search_q': q,
            'search_placeholder': 'بحث في التظلمات باسم الطالب أو القيد...',
            'col_headers': ['الطالب / الطالبة', 'الرقم الجامعي', 'نوع التظلم', 'مضمون التظلم', 'الحالة', 'إجراء'],
            'rows': rows,
        }

    # 6. وحدة نظم المعلومات والتسكين
    if role == Role.Code.IT_UNIT:
        ready_qs = HousingApplication.objects.filter(
            status=HousingApplication.Status.FINAL_APPROVED
        ).select_related('student', 'branch', 'academic_snapshot').order_by('-updated_at')
        if q:
            ready_qs = ready_qs.filter(Q(student__full_name__icontains=q) | Q(student__university_id__icontains=q))
        rows = [
            {
                'url': reverse('bed_allocation'),
                'detail_url': reverse('student_full_detail', args=[a.student_id]),
                'primary': a.student.full_name,
                'badge_female': a.student.is_female,
                'code': f'{a.student.university_id} • {a.application_number}',
                'col3': f'{a.branch.name} — {a.college}',
                'col4': a.student.governorate,
                'status_text': 'بانتظار تخصيص سرير',
                'status_class': 'bg-primary-subtle text-primary border',
                'btn_text': 'تخصيص غرفة وسرير',
                'btn_icon': 'bi-house-add',
            }
            for a in ready_qs
        ]
        return {
            'role_mode': 'IT_UNIT',
            'dash_title': 'لوحة التسكين والبطاقات السكنية الذكية',
            'dash_subtitle': 'تخصيص المباني والغرف والأسرة للمقبولين نهائياً وإصدار البطاقات السكنية',
            'dash_icon': 'bi-house-gear-fill',
            'quick_actions': [
                {'label': 'تخصيص الأسرة', 'url': reverse('bed_allocation'), 'icon': 'bi-house-add', 'cls': 'btn-university'},
                {'label': 'البطاقات السكنية', 'url': reverse('housing_cards'), 'icon': 'bi-credit-card-2-front', 'cls': 'btn-gold'},
                {'label': 'مناقلات الغرف', 'url': reverse('room_transfers'), 'icon': 'bi-arrow-left-right', 'cls': 'btn-outline-success'},
            ],
            'kpis': [
                {'label': 'مقبولون نهائياً بانتظار سرير', 'value': HousingApplication.objects.filter(status='FINAL_APPROVED').count(), 'border': 'border-warning', 'text': 'text-warning'},
                {'label': 'الأسرة الشاغرة للتسكين', 'value': Bed.objects.filter(status='AVAILABLE').count(), 'border': 'border-success', 'text': 'text-success'},
                {'label': 'البطاقات السكنية الفعالة', 'value': HousingCard.objects.filter(status='ACTIVE').count(), 'border': 'border-primary', 'text': 'text-primary'},
                {'label': 'طلبات نقل الغرف المعلقة', 'value': TransferRequest.objects.filter(status='PENDING').count(), 'border': 'border-info', 'text': 'text-info'},
            ],
            'queue_title': 'قائمة المقبولين نهائياً الجاهزين لتخصيص السرير',
            'queue_all_url': reverse('bed_allocation'),
            'searchable': True,
            'search_q': q,
            'search_placeholder': 'بحث باسم الطالب أو رقم القيد...',
            'col_headers': ['الطالب / الطالبة', 'الرقم الجامعي والطلب', 'الفرع والكلية', 'المحافظة', 'الحالة', 'التسكين'],
            'rows': rows,
        }

    # 7. مدير فرع الطلاب / مديرة فرع الطالبات — معزول تماماً حسب فرعه فقط!
    if role == Role.Code.BRANCH_MANAGER:
        br, _ = get_user_scope(user)
        is_fem_br = bool(br and br.is_female_branch)
        br_beds = Bed.objects.filter(room__building__branch=br)
        tot_b = br_beds.count()
        occ_b = br_beds.filter(status='OCCUPIED').count()
        leaves_qs = LeaveRequest.objects.filter(branch=br).select_related('student', 'residency__building', 'residency__room').order_by('status', '-id')
        if q:
            leaves_qs = leaves_qs.filter(Q(student__full_name__icontains=q) | Q(student__university_id__icontains=q))
        rows = [
            {
                'url': reverse('leaves_management'),
                'detail_url': reverse('student_full_detail', args=[lv.student_id]),
                'primary': lv.student.full_name,
                'badge_female': lv.student.is_female,
                'code': lv.student.university_id,
                'col3': f'{lv.residency.building.name} — غرفة {lv.residency.room.room_number}',
                'col4': f'{lv.leave_type} ({lv.destination})',
                'status_text': (
                    'بانتظار تحقق موافقة ولي الأمر/المحرم'
                    if (is_fem_br and lv.status == 'PENDING' and not lv.guardian_verified)
                    else lv.get_status_display()
                ),
                'status_class': 'bg-danger-subtle text-danger border' if (is_fem_br and lv.status == 'PENDING') else 'bg-warning-subtle text-dark border',
                'btn_text': 'مراجعة الإجازة',
                'btn_icon': 'bi-door-open',
            }
            for lv in leaves_qs
        ]
        return {
            'role_mode': 'BRANCH_MANAGER',
            'is_female_scope': is_fem_br,
            'dash_title': f'لوحة إدارة {br.name if br else "الفرع السكني"}',
            'dash_subtitle': (
                'نطاق معزول خاص بفرع الطالبات — التحقق الإلزامي من موافقة ولي الأمر والمحرم المعتمد قبل منح تصاريح الخروج والإجازات'
                if is_fem_br
                else 'إدارة الإشغال والإجازات وتصاريح التأخر والانضباط الخاصة بفرع سكن الطلاب'
            ),
            'dash_icon': 'bi-building-lock' if is_fem_br else 'bi-buildings-fill',
            'quick_actions': [
                {'label': 'إجازات الفرع', 'url': reverse('leaves_management'), 'icon': 'bi-luggage', 'cls': 'btn-university'},
                {'label': 'تصاريح التأخر', 'url': reverse('late_permits'), 'icon': 'bi-clock-history', 'cls': 'btn-gold'},
                {'label': 'تواصل أولياء الأمور', 'url': reverse('guardian_contacts'), 'icon': 'bi-telephone', 'cls': 'btn-outline-success'},
            ],
            'kpis': [
                {'label': f'إشغال الفرع ({occ_b}/{tot_b})', 'value': f'{round((occ_b / tot_b) * 100, 1) if tot_b else 0}%', 'border': 'border-success', 'text': 'text-success'},
                {
                    'label': 'إجازات بانتظار تحقق الولي/المحرم' if is_fem_br else 'إجازات معلقة بالفرع',
                    'value': LeaveRequest.objects.filter(branch=br, status='PENDING').count(),
                    'border': 'border-danger' if is_fem_br else 'border-warning',
                    'text': 'text-danger' if is_fem_br else 'text-warning',
                },
                {'label': 'تصاريح التأخر اليوم', 'value': LatePermit.objects.filter(branch=br, permit_date=today).count(), 'border': 'border-primary', 'text': 'text-primary'},
                {'label': 'مخالفات غير مسواة بالفرع', 'value': Violation.objects.filter(branch=br, settlement_status='UNSETTLED').count(), 'border': 'border-info', 'text': 'text-info'},
            ],
            'queue_title': f'طلبات الإجازات وتصاريح الخروج — {br.name if br else ""}',
            'queue_all_url': reverse('leaves_management'),
            'searchable': True,
            'search_q': q,
            'search_placeholder': 'بحث باسم المقيم/المقيمة في الفرع...',
            'col_headers': ['المقيم / المقيمة', 'الرقم الجامعي', 'المبنى والغرفة', 'نوع الإجازة والوجهة', 'حالة التحقق', 'إجراء'],
            'rows': rows,
        }

    # 8. مشرف / مشرفة المبنى — معزول حسب المبنى المشرف عليه فقط!
    if role == Role.Code.BUILDING_SUPERVISOR:
        br, bldg = get_user_scope(user)
        is_fem_br = bool(br and br.is_female_branch)
        res_qs = Residence.objects.filter(
            status__in=[Residence.Status.PENDING_CHECKIN, Residence.Status.ACTIVE]
        ).select_related('student', 'building', 'room', 'bed').order_by('-status', 'room__room_number')
        if bldg:
            res_qs = res_qs.filter(building=bldg)
        elif br:
            res_qs = res_qs.filter(branch=br)
        if q:
            res_qs = res_qs.filter(Q(student__full_name__icontains=q) | Q(student__university_id__icontains=q) | Q(room__room_number__icontains=q))
        att_qs = AttendanceRecord.objects.filter(date=today)
        if bldg:
            att_qs = att_qs.filter(building=bldg)
        rows = [
            {
                'url': reverse('residencies_list'),
                'detail_url': reverse('student_full_detail', args=[r.student_id]),
                'primary': r.student.full_name,
                'badge_female': r.student.is_female,
                'code': r.student.university_id,
                'col3': f'{r.building.name} — غرفة {r.room.room_number}',
                'col4': f'سرير {r.bed.bed_number}',
                'status_text': r.get_status_display(),
                'status_class': 'bg-warning text-dark' if r.status == 'PENDING_CHECKIN' else 'bg-success-subtle text-success border',
                'btn_text': 'تسليم مفتاح' if r.status == 'PENDING_CHECKIN' else 'سجل الإقامة',
                'btn_icon': 'bi-key-fill' if r.status == 'PENDING_CHECKIN' else 'bi-house-check',
            }
            for r in res_qs
        ]
        return {
            'role_mode': 'SUPERVISOR',
            'is_female_scope': is_fem_br,
            'dash_title': f'لوحة إشراف {bldg.name if bldg else "المبنى السكني"}',
            'dash_subtitle': 'متابعة تسليم المفاتيح ومحاضر الاستلام، التحضير المسائي اليومي، وعهد الغرف في المبنى',
            'dash_icon': 'bi-clipboard-check-fill',
            'quick_actions': [
                {'label': 'كشف التحضير الليلي', 'url': reverse('attendance_log'), 'icon': 'bi-calendar2-check', 'cls': 'btn-university'},
                {'label': 'محاضر استلام الغرف', 'url': reverse('residencies_list'), 'icon': 'bi-key', 'cls': 'btn-gold'},
                {'label': 'عهد الأثاث', 'url': reverse('custody_assets'), 'icon': 'bi-box-seam', 'cls': 'btn-outline-success'},
            ],
            'kpis': [
                {'label': 'المقيمون النشطون بالمبنى', 'value': res_qs.filter(status='ACTIVE').count(), 'border': 'border-success', 'text': 'text-success'},
                {'label': 'بانتظار تسليم المفتاح', 'value': res_qs.filter(status='PENDING_CHECKIN').count(), 'border': 'border-warning', 'text': 'text-warning'},
                {'label': 'الحاضرون الليلة بالمبنى', 'value': att_qs.filter(status='PRESENT').count(), 'border': 'border-primary', 'text': 'text-primary'},
                {'label': 'غائبون بدون عذر الليلة', 'value': att_qs.filter(status='ABSENT').count(), 'border': 'border-danger', 'text': 'text-danger'},
            ],
            'queue_title': f'سجل مقيمي {bldg.name if bldg else "المبنى"} ومحاضر الاستلام',
            'queue_all_url': reverse('residencies_list'),
            'searchable': True,
            'search_q': q,
            'search_placeholder': 'ابحث برقم الغرفة أو اسم المقيم...',
            'col_headers': ['المقيم / المقيمة', 'الرقم الجامعي', 'الغرفة', 'السرير', 'حالة الإقامة', 'إجراء'],
            'rows': rows,
        }

    # 9. مسؤول النظام التقني (SYS_ADMIN)
    if role == Role.Code.SYS_ADMIN and not user.username == 'admin_housing':
        pwd_qs = PasswordResetRequest.objects.filter(resolved=False)
        logs_qs = AuditLog.objects.select_related('user').all()[:12]
        rows = [
            {
                'url': reverse('student_password_requests'),
                'primary': pr.title,
                'badge_female': False,
                'code': pr.ref_code,
                'col3': pr.phone,
                'col4': pr.note or 'طلب استعادة كلمة مرور',
                'status_text': 'معلق',
                'status_class': 'bg-warning-subtle text-dark border',
                'btn_text': 'إعادة التعيين',
                'btn_icon': 'bi-key',
            }
            for pr in pwd_qs[:15]
        ]
        return {
            'role_mode': 'SYS_ADMIN',
            'dash_title': 'لوحة إدارة النظام والحسابات والأمان التقني',
            'dash_subtitle': 'إدارة الحسابات والأدوار، طلبات استعادة كلمات المرور، وفصل تخزين الوسائط وسجل التدقيق',
            'dash_icon': 'bi-hdd-network-fill',
            'quick_actions': [
                {'label': 'إدارة المستخدمين والأدوار', 'url': reverse('users_list'), 'icon': 'bi-people', 'cls': 'btn-university'},
                {'label': 'طلبات كلمات المرور', 'url': reverse('student_password_requests'), 'icon': 'bi-key', 'cls': 'btn-gold'},
                {'label': 'سجل التدقيق الشامل', 'url': reverse('audit_log'), 'icon': 'bi-shield-check', 'cls': 'btn-outline-success'},
            ],
            'kpis': [
                {'label': 'إجمالي الحسابات النشطة', 'value': User.objects.filter(is_active=True).count(), 'border': 'border-primary', 'text': 'text-primary'},
                {'label': 'طلبات استعادة كلمة المرور', 'value': pwd_qs.count(), 'border': 'border-warning', 'text': 'text-warning'},
                {'label': 'سجلات التدقيق الأمني', 'value': AuditLog.objects.count(), 'border': 'border-success', 'text': 'text-success'},
                {'label': 'تخزين الصور والوسائط', 'value': 'معزول (Path Only)', 'border': 'border-info', 'text': 'text-info'},
            ],
            'queue_title': 'طلبات استعادة كلمات المرور المعلقة',
            'queue_all_url': reverse('student_password_requests'),
            'searchable': False,
            'col_headers': ['صاحب الطلب', 'الرمز المرجعي', 'رقم الهاتف', 'الملاحظة', 'الحالة', 'إجراء'],
            'rows': rows,
            'recent_logs': logs_qs,
            'can_see_audit': True,
        }

    # 10. اللوحة التنفيذية لمدير عام الإسكان / نائب المدير
    total_beds = Bed.objects.count()
    occupied_beds = Bed.objects.filter(status=Bed.Status.OCCUPIED).count()
    occ_rate = round((occupied_beds / total_beds) * 100, 1) if total_beds else 0

    branches_comparison = []
    for br in HousingBranch.objects.filter(is_active=True):
        b_tot = Bed.objects.filter(room__building__branch=br).count()
        b_occ = Bed.objects.filter(room__building__branch=br, status=Bed.Status.OCCUPIED).count()
        b_vac = Bed.objects.filter(room__building__branch=br, status=Bed.Status.AVAILABLE).count()
        b_apps = HousingApplication.objects.filter(branch=br).exclude(residency__isnull=False).count()
        b_acc = HousingApplication.objects.filter(branch=br, merit_approved=True).exclude(residency__isnull=False).count()
        branches_comparison.append({
            'branch': br,
            'total_beds': b_tot,
            'occupied_beds': b_occ,
            'vacant_beds': b_vac,
            'applicants': b_apps,
            'merit_accepted': b_acc,
            'occ_pct': round((b_occ / b_tot) * 100, 1) if b_tot else 0,
        })

    recent_qs = HousingApplication.objects.select_related('student', 'branch', 'academic_snapshot').order_by('-submitted_at', '-id')[:40]
    rows = [
        {
            'url': reverse('application_detail', args=[a.id]),
            'detail_url': reverse('student_full_detail', args=[a.student_id]),
            'primary': a.student.full_name,
            'badge_female': a.student.is_female,
            'code': f'{a.student.university_id} • {a.application_number}',
            'col3': f'{a.branch.name} — {a.college}',
            'col4': f'{a.merit_score} نقطة' if a.merit_score else a.student.governorate,
            'status_text': a.get_status_display(),
            'status_class': 'bg-success-subtle text-success border' if a.merit_approved else 'bg-warning-subtle text-dark border',
            'btn_text': 'إجراءات الطلب',
            'btn_icon': 'bi-folder2-open',
        }
        for a in recent_qs
    ]
    return {
        'role_mode': 'EXECUTIVE',
        'dash_title': 'اللوحة التنفيذية للإدارة العامة للإسكان الجامعي',
        'dash_subtitle': 'مؤشرات الإشغال والقبول والرقابة عبر فرع سكن الطلاب وفرع سكن الطالبات',
        'dash_icon': 'bi-speedometer2',
        'quick_actions': [
            {'label': 'محرك المفاضلة الآلية', 'url': reverse('run_merit_ranking'), 'icon': 'bi-calculator', 'cls': 'btn-university'},
            {'label': 'طلبات التسكين', 'url': reverse('applications_list'), 'icon': 'bi-person-lines-fill', 'cls': 'btn-outline-success'},
            {'label': 'التقارير الإحصائية', 'url': reverse('reports'), 'icon': 'bi-file-earmark-bar-graph', 'cls': 'btn-gold'},
        ],
        'kpis': [
            {'label': f'نسبة الإشغال الكلية ({occupied_beds}/{total_beds})', 'value': f'{occ_rate}%', 'border': 'border-success', 'text': 'text-success'},
            {'label': 'إجمالي متقدمي العام الحالي', 'value': HousingApplication.objects.exclude(residency__isnull=False).count(), 'border': 'border-primary', 'text': 'text-primary'},
            {'label': 'المقبولون مبدئياً بالمفاضلة', 'value': HousingApplication.objects.filter(merit_approved=True).exclude(residency__isnull=False).count(), 'border': 'border-warning', 'text': 'text-warning'},
            {'label': 'رقابة خصوصية بيانات الطالبات', 'value': f'{SensitiveAccessLog.objects.count()} سجل موثق', 'border': 'border-danger', 'text': 'text-danger'},
        ],
        'branches_comparison': branches_comparison,
        'queue_title': 'أحدث طلبات التسكين عبر الفرعين',
        'queue_all_url': reverse('applications_list'),
        'searchable': False,
        'col_headers': ['الطالب / الطالبة', 'الرقم الجامعي والطلب', 'الفرع والكلية', 'النقاط / المحافظة', 'الحالة', 'عرض'],
        'rows': rows,
        'recent_logs': AuditLog.objects.select_related('user').all()[:8],
        'can_see_audit': user.is_superuser or role in {Role.Code.SYS_ADMIN, Role.Code.HOUSING_DIRECTOR},
    }


@login_required
def dashboard_view(request):
    if request.user.role == Role.Code.STUDENT and not request.user.is_superuser:
        return redirect('student_portal_dashboard')
    sys_cfg = SystemConfiguration.get_solo()
    if sys_cfg.needs_initial_setup and (
        request.user.is_superuser or request.user.role in {Role.Code.SYS_ADMIN, Role.Code.HOUSING_DIRECTOR}
    ):
        return redirect('setup_wizard')
    return render(request, 'audit_reports/dashboard.html', _build_role_dashboard_context(request))


@login_required
def setup_wizard_view(request):
    """
    Multi-University Initial Onboarding & Bulk Facility Generator Wizard:
    Allows deploying a fresh empty database to ANY university housing system in 5 minutes.
    """
    sys_cfg = SystemConfiguration.get_solo()
    if request.method == 'POST':
        act = request.POST.get('action', '')
        with transaction.atomic():
            if act == 'save_institution':
                sys_cfg.university_name = (request.POST.get('university_name') or sys_cfg.university_name).strip()
                sys_cfg.housing_department_name = (request.POST.get('housing_department_name') or sys_cfg.housing_department_name).strip()
                sys_cfg.host_city_name = (request.POST.get('host_city_name') or sys_cfg.host_city_name).strip()
                sys_cfg.residence_cert_timing = request.POST.get('residence_cert_timing') or sys_cfg.residence_cert_timing
                sys_cfg.save()
                log_audit(request.user, 'تحديث بيانات الجامعة والتأسيس', sys_cfg.university_name, 'SystemConfiguration', 1, request=request)
                messages.success(request, f'تم حفظ هوية المؤسسة ({sys_cfg.university_name}) بنجاح ✓')

            elif act == 'create_year':
                y_name = (request.POST.get('year_name') or '2026/2027م').strip()
                yr, _ = HousingYear.objects.update_or_create(
                    name=y_name,
                    defaults={
                        'status': HousingYear.Status.OPEN,
                        'start_date': request.POST.get('start_date') or timezone.localdate(),
                        'end_date': request.POST.get('end_date') or (timezone.localdate() + timezone.timedelta(days=300)),
                        'freshmen_fee_amount': Decimal(str(request.POST.get('freshmen_fee') or '15000')),
                        'renewal_fee_amount': Decimal(str(request.POST.get('renewal_fee') or '12000')),
                        'freshmen_portal_open': True,
                        'renewal_portal_open': True,
                    },
                )
                messages.success(request, f'تم افتتاح العام السكني ({yr.name}) وتفعيل نوافذ التقديم ✓')

            elif act == 'create_branch':
                code = (request.POST.get('code') or '').strip().upper()
                name = (request.POST.get('name') or '').strip()
                b_type = request.POST.get('branch_type') or HousingBranch.BranchType.MALE
                loc = (request.POST.get('location') or sys_cfg.university_name).strip()
                if code and name:
                    br, _ = HousingBranch.objects.update_or_create(
                        code=code,
                        defaults={'name': name, 'branch_type': b_type, 'location': loc, 'is_active': True},
                    )
                    cur_yr = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
                    if cur_yr:
                        EligibilityPolicy.objects.get_or_create(
                            academic_year=cur_yr,
                            branch=br,
                            version=1,
                            defaults={
                                'exclude_local_capital_residents': True,
                                'excluded_governorates_csv': sys_cfg.host_city_name,
                                'min_gpa': Decimal('65.00'),
                                'is_frozen': True,
                            },
                        )
                        AdmissionPolicy.objects.get_or_create(
                            academic_year=cur_yr,
                            branch=br,
                            version=1,
                            defaults={
                                'weight_distance': 40,
                                'weight_gpa': 35,
                                'weight_college_priority': 15,
                                'weight_system': 10,
                                'is_frozen': True,
                                'frozen_at': timezone.now(),
                            },
                        )
                    messages.success(request, f'تم إنشاء الفرع السكني ({br.name}) وتوليد سياسات الأهلية والمفاضلة الافتراضية له ✓')

            elif act == 'bulk_generate_building':
                br = get_object_or_404(HousingBranch, id=request.POST.get('branch_id'))
                letter = (request.POST.get('building_code') or 'A').strip().upper()
                b_name = (request.POST.get('building_name') or f'مبنى {letter}').strip()
                floors_cnt = max(1, min(20, int(request.POST.get('floors_count') or 3)))
                reg_rooms_cnt = max(0, min(500, int(request.POST.get('regular_rooms_count') or 74)))
                reg_cap = max(1, min(12, int(request.POST.get('regular_room_capacity') or 2)))
                k_rooms_cnt = max(0, min(100, int(request.POST.get('large_rooms_count') or 4)))
                k_cap = max(1, min(12, int(request.POST.get('large_room_capacity') or 4)))

                full_code = f'BLD-{letter}' if not letter.startswith('BLD-') else letter
                if Building.objects.filter(code=full_code).exists():
                    full_code = f'{full_code}-{br.id}'

                bldg = Building.objects.create(
                    branch=br,
                    code=full_code,
                    name=b_name,
                    floors_count=floors_cnt,
                    notes=f'{reg_rooms_cnt} غرفة قياسية ({reg_cap} سرير) + {k_rooms_cnt} غرفة كبيرة ({k_cap} أسرة)',
                )
                floors = {
                    fn: Floor.objects.create(building=bldg, floor_number=fn, name=f'الطابق {fn}')
                    for fn in range(1, floors_cnt + 1)
                }

                rooms_to_make = []
                base_per_floor = reg_rooms_cnt // floors_cnt
                rem = reg_rooms_cnt % floors_cnt
                clean_tag = letter.replace('BLD-', '')
                for fn in range(1, floors_cnt + 1):
                    cnt_here = base_per_floor + (1 if fn <= rem else 0)
                    for idx in range(1, cnt_here + 1):
                        rooms_to_make.append(Room(
                            building=bldg,
                            floor=floors[fn],
                            room_number=f'{clean_tag}{fn}{idx:02d}',
                            capacity=reg_cap,
                            max_hosting_extra_capacity=0,
                            notes=f'غرفة قياسية ({reg_cap} طلاب)',
                        ))
                for k_i in range(1, k_rooms_cnt + 1):
                    target_fn = ((k_i - 1) % floors_cnt) + 1
                    rooms_to_make.append(Room(
                        building=bldg,
                        floor=floors[target_fn],
                        room_number=f'{clean_tag}-K{k_i}',
                        capacity=k_cap,
                        max_hosting_extra_capacity=1,
                        notes=f'غرفة K كبيرة ({k_cap} طلاب)',
                    ))

                Room.objects.bulk_create(rooms_to_make)
                created_rms = list(Room.objects.filter(building=bldg).order_by('id'))
                beds_to_make = []
                for rm in created_rms:
                    for bi in range(1, rm.capacity + 1):
                        beds_to_make.append(Bed(room=rm, bed_number=f'B{bi}', status=Bed.Status.AVAILABLE))
                Bed.objects.bulk_create(beds_to_make)

                br.capacity = Bed.objects.filter(room__building__branch=br).count()
                br.save(update_fields=['capacity'])
                messages.success(
                    request,
                    f'تم توليد ({bldg.name}) بنجاح: ({floors_cnt}) طوابق، ({len(created_rms)}) غرفة، و ({len(beds_to_make)}) سريراً دفعة واحدة ✓',
                )

            elif act == 'create_staff_user':
                uname = (request.POST.get('username') or '').strip()
                pw = request.POST.get('password') or 'Admin@12345'
                full = (request.POST.get('full_name') or uname).strip()
                role_code = request.POST.get('role') or Role.Code.REGISTRATION_STAFF
                br_id = request.POST.get('branch_id')
                bldg_id = request.POST.get('building_id')
                if uname and not User.objects.filter(username=uname).exists():
                    parts = full.split()
                    new_u = User.objects.create_user(
                        username=uname,
                        password=pw,
                        first_name=parts[0] if parts else uname,
                        last_name=' '.join(parts[1:]) if len(parts) > 1 else '',
                        role=role_code,
                        job_title=dict(Role.Code.choices).get(role_code, ''),
                        is_staff=True,
                    )
                    r_obj = Role.objects.filter(code=role_code).first()
                    if r_obj:
                        sc_type = UserRole.ScopeType.BUILDING if bldg_id else (UserRole.ScopeType.BRANCH if br_id else UserRole.ScopeType.UNIVERSITY)
                        UserRole.objects.create(
                            user=new_u,
                            role=r_obj,
                            scope_type=sc_type,
                            branch_id=int(br_id) if br_id else None,
                            building_id=int(bldg_id) if bldg_id else None,
                            is_primary=True,
                            assigned_by=request.user,
                        )
                    if bldg_id and role_code == Role.Code.BUILDING_SUPERVISOR:
                        Building.objects.filter(id=bldg_id).update(supervisor=new_u)
                    messages.success(request, f'تم إنشاء حساب الموظف ({full} — {uname}) ومنحه صلاحية ({new_u.get_role_display()}) ✓')
                else:
                    messages.error(request, 'اسم المستخدم موجود مسبقاً أو غير صالح.')

            elif act == 'complete_setup':
                sys_cfg.setup_completed = True
                sys_cfg.save(update_fields=['setup_completed', 'updated_at'])
                messages.success(request, f'اكتمل تأسيس نظام ({sys_cfg.university_name}) بنجاح وهو جاهز لاستقبال الطلاب والموظفين ✓')
                return redirect('dashboard')

        return redirect('setup_wizard')

    return render(request, 'audit_reports/setup_wizard.html', {
        'sys_config': sys_cfg,
        'res_cert_choices': SystemConfiguration.ResidenceCertTiming.choices,
        'years': HousingYear.objects.all(),
        'branches': HousingBranch.objects.annotate(bldgs_cnt=Count('buildings')),
        'buildings': Building.objects.select_related('branch').annotate(rooms_cnt=Count('rooms')),
        'total_rooms': Room.objects.count(),
        'total_beds': Bed.objects.count(),
        'staff_users': User.objects.exclude(role=Role.Code.STUDENT).order_by('id')[:30],
        'staff_roles': [c for c in Role.Code.choices if c[0] != Role.Code.STUDENT],
        'branch_types': HousingBranch.BranchType.choices,
        'today': timezone.localdate(),
    })


@login_required
def audit_log_view(request):
    q = (request.GET.get('q') or '').strip()
    logs_qs = AuditLog.objects.select_related('user', 'branch', 'academic_year').all()
    if q:
        logs_qs = logs_qs.filter(Q(action__icontains=q) | Q(details__icontains=q) | Q(user_role__icontains=q))
    sens_qs = SensitiveAccessLog.objects.select_related('user', 'student', 'branch').all()
    return render(request, 'audit_reports/audit_log.html', {
        'logs': logs_qs[:100],
        'sensitive_logs': sens_qs[:100],
        'search_q': q,
    })


@login_required
def reports_view(request):
    from io import BytesIO
    from django.http import HttpResponse
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    scoped_br, _ = get_user_scope(request.user)
    report_type = (request.GET.get('type') or request.GET.get('report') or 'occupancy').strip()
    if report_type == 'financial':
        report_type = 'saar'

    titles = {
        'occupancy': 'تقرير الإشغال والتسكين والطاقة الاستيعابية للمرافق',
        'admissions': 'تقرير إحصاءات القبول والمفاضلة والأهلية',
        'attendance': 'تقرير كشف الحضور والغياب والانضباط اليومي',
        'appeals': 'تقرير التظلمات والاعتراضات الرسمية',
        'saar': 'تقرير حوافظ رسوم سار والسداد المالي',
        'violations': 'تقرير المخالفات والغرامات والتسويات السكنية',
    }
    if report_type not in titles:
        report_type = 'occupancy'

    years_qs = HousingYear.objects.all()
    open_year = years_qs.filter(status=HousingYear.Status.OPEN).first() or years_qs.first()
    sel_year_raw = (request.GET.get('year') or '').strip()
    current_year = years_qs.filter(id=sel_year_raw).first() if sel_year_raw.isdigit() else open_year
    selected_year_id = str(current_year.id) if current_year else ''

    branches_qs = HousingBranch.objects.filter(id=scoped_br.id) if scoped_br else HousingBranch.objects.filter(is_active=True)
    sel_branch_raw = str(scoped_br.id) if scoped_br else (request.GET.get('branch') or '').strip()
    selected_branch = branches_qs.filter(id=sel_branch_raw).first() if sel_branch_raw.isdigit() else None
    selected_branch_id = str(selected_branch.id) if selected_branch else ''

    res_qs = Residence.objects.select_related('student', 'branch', 'building', 'room', 'bed')
    apps_qs = HousingApplication.objects.select_related('student', 'branch', 'academic_snapshot')
    vouchers_qs = PaymentVoucher.objects.select_related('application__student', 'application__branch')
    violations_qs = Violation.objects.select_related('student', 'branch', 'building')
    att_qs = AttendanceRecord.objects.select_related('student', 'building__branch', 'residency__room')
    appeals_qs = Appeal.objects.select_related('student', 'application__branch')
    bldgs_qs = Building.objects.select_related('branch').annotate(rooms_cnt=Count('rooms'))

    if current_year:
        res_qs = res_qs.filter(academic_year=current_year)
        apps_qs = apps_qs.filter(academic_year=current_year)
        vouchers_qs = vouchers_qs.filter(application__academic_year=current_year)
        appeals_qs = appeals_qs.filter(academic_year=current_year)

    if selected_branch:
        res_qs = res_qs.filter(branch=selected_branch)
        apps_qs = apps_qs.filter(branch=selected_branch)
        vouchers_qs = vouchers_qs.filter(application__branch=selected_branch)
        violations_qs = violations_qs.filter(branch=selected_branch)
        att_qs = att_qs.filter(building__branch=selected_branch)
        appeals_qs = appeals_qs.filter(student__eligible_branch=selected_branch)
        bldgs_qs = bldgs_qs.filter(branch=selected_branch)

    status_labels = dict(HousingApplication.Status.choices)
    apps_by_status = [
        {
            'status': row['status'],
            'status_label': status_labels.get(row['status'], row['status']),
            'count': row['count'],
        }
        for row in apps_qs.values('status').annotate(count=Count('id')).order_by('-count')
    ]
    apps_by_branch = list(apps_qs.values('branch__name').annotate(count=Count('id')).order_by('-count'))
    appeals_by_type = list(appeals_qs.values('appeal_type').annotate(count=Count('id')).order_by('-count'))

    total_apps = apps_qs.count()
    accepted_apps = apps_qs.filter(
        status__in=[
            HousingApplication.Status.MERIT_APPROVED,
            HousingApplication.Status.SECURITY_PENDING,
            HousingApplication.Status.PAYMENT_PENDING,
            HousingApplication.Status.READY_FOR_FINAL,
            HousingApplication.Status.FINAL_APPROVED,
            HousingApplication.Status.BED_ALLOCATED,
        ]
    ).count()
    rejected_apps = apps_qs.filter(
        status__in=[HousingApplication.Status.REJECTED, HousingApplication.Status.INELIGIBLE]
    ).count()
    avg_merit = apps_qs.exclude(merit_score=0).aggregate(avg=Avg('merit_score'))['avg'] or 0

    total_attendance = att_qs.count()
    today_present = att_qs.filter(status=AttendanceRecord.Status.PRESENT).count()
    today_absent = att_qs.filter(status=AttendanceRecord.Status.ABSENT).count()
    today_on_leave = att_qs.filter(status=AttendanceRecord.Status.ON_LEAVE).count()

    # Real Excel (.xlsx) Export
    if (request.GET.get('export') or '').strip().lower() == 'xlsx':
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.sheet_view.rightToLeft = True
        ws.title = report_type[:30]

        header_fill = PatternFill(start_color='0D5C3A', end_color='0D5C3A', fill_type='solid')
        title_fill = PatternFill(start_color='ECFDF5', end_color='ECFDF5', fill_type='solid')
        header_font = Font(name='Cairo', size=11, bold=True, color='FFFFFF')
        title_font = Font(name='Cairo', size=13, bold=True, color='0D5C3A')
        cell_font = Font(name='Cairo', size=11)
        thin_border = Border(
            left=Side(style='thin', color='CBD5E1'),
            right=Side(style='thin', color='CBD5E1'),
            top=Side(style='thin', color='CBD5E1'),
            bottom=Side(style='thin', color='CBD5E1'),
        )

        if report_type == 'occupancy':
            headers = ['#', 'الرقم الجامعي', 'اسم الطالب', 'الفرع', 'المبنى', 'الغرفة', 'السرير', 'تاريخ التسكين', 'الحالة']
            rows_data = [
                [i, r.student_university_id, r.student_name, r.branch.name, r.building.name, r.room.room_number, r.bed.bed_number, str(r.start_date or ''), r.get_status_display()]
                for i, r in enumerate(res_qs[:500], start=1)
            ]
        elif report_type == 'admissions':
            headers = ['#', 'رقم الطلب', 'الرقم الجامعي', 'اسم الطالب', 'الفرع', 'الكلية', 'المحافظة', 'مجموع المفاضلة', 'الحالة']
            rows_data = [
                [i, a.application_number, a.student_university_id, a.student_name, a.branch.name, a.college, a.governorate, float(a.merit_score), a.get_status_display()]
                for i, a in enumerate(apps_qs[:1000], start=1)
            ]
        elif report_type == 'attendance':
            headers = ['#', 'التاريخ', 'الرقم الجامعي', 'اسم الطالب', 'المبنى', 'الغرفة', 'الوردية', 'الحالة']
            rows_data = [
                [i, str(rec.date), rec.student.university_id, rec.student.full_name, rec.building.name, rec.residency.room.room_number, rec.shift_name, rec.get_status_display()]
                for i, rec in enumerate(att_qs[:500], start=1)
            ]
        elif report_type == 'appeals':
            headers = ['#', 'الرقم الجامعي', 'اسم الطالب', 'نوع التظلم', 'نص التظلم', 'الحالة', 'قرار البت']
            rows_data = [
                [i, ap.student.university_id, ap.student.full_name, ap.get_appeal_type_display(), ap.student_statement, ap.get_status_display(), ap.decision_reason or '-']
                for i, ap in enumerate(appeals_qs[:500], start=1)
            ]
        elif report_type == 'saar':
            headers = ['#', 'رقم الحافظة', 'الرقم الجامعي', 'اسم الطالب', 'المبلغ (ر.ي)', 'قناة السداد', 'مرجع سار', 'حالة السداد']
            rows_data = [
                [i, h.hafitha_number, h.application.student_university_id, h.application.student_name, float(h.amount), h.payment_channel or '-', h.saar_transaction_ref or '-', h.get_status_display()]
                for i, h in enumerate(vouchers_qs[:500], start=1)
            ]
        else:
            headers = ['#', 'الرقم الجامعي', 'اسم الطالب', 'الفرع', 'المبنى', 'نوع المخالفة', 'الغرامة (ر.ي)', 'حالة التسوية']
            rows_data = [
                [i, v.student_university_id, v.student_name, v.branch.name, v.building.name, v.violation_type, float(v.fine_amount), v.get_settlement_status_display()]
                for i, v in enumerate(violations_qs[:500], start=1)
            ]

        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
        t_cell = ws.cell(row=1, column=1, value=f"{titles[report_type]} — العام {current_year.name if current_year else ''}")
        t_cell.font = title_font
        t_cell.fill = title_fill
        t_cell.alignment = Alignment(horizontal='center', vertical='center')
        ws.row_dimensions[1].height = 28

        for col_idx, h_text in enumerate(headers, start=1):
            c = ws.cell(row=2, column=col_idx, value=h_text)
            c.font = header_font
            c.fill = header_fill
            c.alignment = Alignment(horizontal='center', vertical='center')
            c.border = thin_border
        ws.row_dimensions[2].height = 24

        for r_idx, row_vals in enumerate(rows_data, start=3):
            for col_idx, val in enumerate(row_vals, start=1):
                c = ws.cell(row=r_idx, column=col_idx, value=val)
                c.font = cell_font
                c.border = thin_border
                c.alignment = Alignment(horizontal='right' if col_idx in (3, 5, 6) else 'center', vertical='center')

        for col in ws.columns:
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            max_len = max((len(str(cell.value or '')) for cell in col[1:]), default=10)
            ws.column_dimensions[col_letter].width = min(42, max(12, max_len + 5))

        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        resp = HttpResponse(
            buf.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        resp['Content-Disposition'] = f'attachment; filename="sanaa_housing_{report_type}_report.xlsx"'
        return resp

    return render(request, 'audit_reports/reports.html', {
        'report_type': report_type,
        'current_report_title': titles[report_type],
        'generation_time': timezone.now(),
        'today': timezone.localdate(),
        'current_year': current_year,
        'selected_year_id': selected_year_id,
        'selected_branch_id': selected_branch_id,
        'branches': branches_qs,
        'buildings': bldgs_qs,
        'academic_years': years_qs,
        'total_residencies_count': res_qs.count(),
        'active_residencies_count': res_qs.filter(status=Residence.Status.ACTIVE).count(),
        'residencies': res_qs[:150],
        'total_apps': total_apps,
        'accepted_apps': accepted_apps,
        'rejected_apps': rejected_apps,
        'avg_merit': round(float(avg_merit), 1),
        'apps_by_status': apps_by_status,
        'apps_by_branch': apps_by_branch,
        'applications': apps_qs[:150],
        'hafithas': vouchers_qs[:150],
        'vouchers': vouchers_qs[:150],
        'violations': violations_qs[:150],
        'total_attendance': total_attendance,
        'today_present': today_present,
        'today_absent': today_absent,
        'today_on_leave': today_on_leave,
        'appeals_total': appeals_qs.count(),
        'appeals_pending': appeals_qs.filter(status=Appeal.Status.PENDING).count(),
        'appeals_accepted': appeals_qs.filter(status=Appeal.Status.ACCEPTED).count(),
        'appeals_rejected': appeals_qs.filter(status=Appeal.Status.REJECTED).count(),
        'appeals_by_type': appeals_by_type,
        'leaves': LeaveRequest.objects.select_related('student', 'branch').all()[:100],
    })


@login_required
def global_search_view(request):
    scoped_br, _ = get_user_scope(request.user)
    q = (request.GET.get('q') or '').strip()
    apps_list, res_list, cards_list, vio_list, appeals_list = [], [], [], [], []
    if q:
        apps_qs = HousingApplication.objects.filter(
            Q(application_number__icontains=q)
            | Q(student__university_id__icontains=q)
            | Q(student__full_name__icontains=q)
        ).select_related('student', 'branch', 'academic_snapshot')
        res_qs = Residence.objects.filter(
            Q(student__university_id__icontains=q)
            | Q(student__full_name__icontains=q)
            | Q(room__room_number__icontains=q)
        ).select_related('student', 'branch', 'building', 'room', 'bed')
        cards_qs = HousingCard.objects.filter(
            Q(card_number__icontains=q)
            | Q(residency__student__university_id__icontains=q)
            | Q(residency__student__full_name__icontains=q)
        ).select_related('residency__student')
        vio_qs = Violation.objects.filter(
            Q(student__university_id__icontains=q) | Q(student__full_name__icontains=q)
        ).select_related('student')
        ap_qs = Appeal.objects.filter(
            Q(student__university_id__icontains=q) | Q(student__full_name__icontains=q)
        ).select_related('student')
        if scoped_br:
            apps_qs = apps_qs.filter(branch=scoped_br)
            res_qs = res_qs.filter(branch=scoped_br)
            cards_qs = cards_qs.filter(residency__branch=scoped_br)
            vio_qs = vio_qs.filter(branch=scoped_br)
            ap_qs = ap_qs.filter(student__eligible_branch=scoped_br)

        apps_list = list(apps_qs[:100])
        res_list = list(res_qs[:100])
        cards_list = list(cards_qs[:100])
        vio_list = list(vio_qs[:100])
        appeals_list = list(ap_qs[:100])

    results = {
        'applications': apps_list,
        'residencies': res_list,
        'cards': cards_list,
        'violations': vio_list,
        'appeals': appeals_list,
    }
    return render(request, 'audit_reports/search_results.html', {
        'query': q,
        'results': results,
        'applications': apps_list,
        'residencies': res_list,
        'total_results': sum(len(v) for v in results.values()),
    })


@login_required
def notifications_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'mark_all_read':
            Notification.objects.filter(is_read=False).update(is_read=True, read_at=timezone.now())
            messages.info(request, 'تم تعليم جميع الإشعارات كمقروءة.')
        elif act == 'mark_read':
            Notification.objects.filter(id=request.POST.get('notification_id') or 0).update(is_read=True, read_at=timezone.now())
        elif act == 'approve_password_reset':
            ident = (request.POST.get('identifier') or '').strip()
            from apps.accounts.views import _reset_account_password_to_default
            if ident:
                _reset_account_password_to_default(ident, request.user)
                messages.success(request, f'تمت إعادة تعيين كلمة المرور ({ident}) إلى (123456) ✓')
        return redirect('notifications')

    qs = Notification.objects.all()[:60]
    pwd_alerts = PasswordResetRequest.objects.filter(resolved=False)
    return render(request, 'audit_reports/notifications.html', {
        'notifications': qs,
        'total_count': qs.count(),
        'unread_count': Notification.objects.filter(is_read=False).count(),
        'deadline_alerts': pwd_alerts,
    })
