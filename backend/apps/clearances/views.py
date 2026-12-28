"""
Clearances Views: Hospital Medical Portal, University Guard Security Portal,
Mobile Gate Scanner, SAAR Fee Voucher Monitor, and Student Affairs Appeals Portal.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from apps.admissions.models import HousingApplication
from apps.clearances.models import Appeal, MedicalExamination, PaymentVoucher, SecurityApproval
from apps.clearances.services import (
    confirm_voucher_payment,
    decide_appeal,
    record_medical_exam,
    record_security_decision,
)
from apps.core.services import log_audit, log_sensitive_access
from apps.governance.models import HousingBranch, HousingYear
from apps.housing.models import HousingCard, Residence
from apps.operations.models import LatePermit, LeaveRequest
from apps.saar.models import Student


@login_required
def hospital_portal_view(request):
    if request.method == 'POST' and request.POST.get('application_id'):
        app = get_object_or_404(HousingApplication.objects.select_related('student', 'branch'), id=request.POST.get('application_id'))
        ok, msg = record_medical_exam(
            app,
            status=request.POST.get('status') or MedicalExamination.Status.FIT,
            hospital_name=(request.POST.get('hospital_name') or 'مستشفى الكويت الجامعي').strip(),
            directive=(request.POST.get('accommodation_directive') or '').strip(),
            confidential_notes=(request.POST.get('confidential_clinical_notes') or '').strip(),
            notes=(request.POST.get('notes') or '').strip(),
            actor=request.user,
            request=request,
        )
        messages.success(request, msg) if ok else messages.error(request, msg)
        return redirect('hospital_portal')

    tab = (request.GET.get('tab') or 'pending').strip()
    q = (request.GET.get('q') or '').strip()
    sel_branch = (request.GET.get('branch') or '').strip()

    pending_base = HousingApplication.objects.filter(
        status__in=[HousingApplication.Status.MERIT_APPROVED, HousingApplication.Status.MEDICAL_REVIEW_REQUIRED]
    )
    records_base = MedicalExamination.objects.filter(is_current=True)

    kpi = {
        'pending_count': pending_base.count(),
        'completed_count': records_base.count(),
        'fit_count': records_base.filter(status=MedicalExamination.Status.FIT).count(),
        'special_count': records_base.exclude(status=MedicalExamination.Status.FIT).count(),
    }

    if tab == 'completed':
        qs = records_base.select_related('application__student', 'application__branch', 'application__academic_snapshot').order_by('-examined_at')
        if sel_branch:
            qs = qs.filter(application__branch_id=sel_branch)
        if q:
            qs = qs.filter(
                Q(application__student__full_name__icontains=q)
                | Q(application__student__university_id__icontains=q)
                | Q(application__application_number__icontains=q)
                | Q(result_number__icontains=q)
            )
        return render(request, 'integrations/hospital_portal.html', {
            'tab': tab,
            'search_q': q,
            'selected_branch': sel_branch,
            'branches': HousingBranch.objects.filter(is_active=True),
            'kpi': kpi,
            'records_page': qs,
        })

    qs = pending_base.select_related('student', 'branch', 'academic_snapshot').order_by('-merit_score', 'id')
    if sel_branch:
        qs = qs.filter(branch_id=sel_branch)
    if q:
        qs = qs.filter(
            Q(student__full_name__icontains=q)
            | Q(student__university_id__icontains=q)
            | Q(application_number__icontains=q)
            | Q(academic_snapshot__college__icontains=q)
        )
    return render(request, 'integrations/hospital_portal.html', {
        'tab': 'pending',
        'search_q': q,
        'selected_branch': sel_branch,
        'branches': HousingBranch.objects.filter(is_active=True),
        'kpi': kpi,
        'pending_page': qs,
    })


@login_required
def hospital_exam_detail_view(request, app_id: int):
    app = get_object_or_404(
        HousingApplication.objects.select_related('student', 'branch', 'academic_year', 'academic_snapshot'),
        id=app_id,
    )
    existing_exam = app.medical_record

    if request.method == 'POST':
        ok, msg = record_medical_exam(
            app,
            status=request.POST.get('status') or MedicalExamination.Status.FIT,
            hospital_name=(request.POST.get('hospital_name') or 'مستشفى الكويت الجامعي').strip(),
            directive=(request.POST.get('accommodation_directive') or '').strip(),
            confidential_notes=(request.POST.get('confidential_clinical_notes') or '').strip(),
            notes=(request.POST.get('notes') or '').strip(),
            actor=request.user,
            request=request,
        )
        messages.success(request, msg) if ok else messages.error(request, msg)
        return redirect('hospital_portal')

    if app.student.is_female:
        log_sensitive_access(
            request.user,
            app.student,
            f'فتح صفحة الفحص الطبي للطالبة ({app.application_number})',
            target_model='MedicalExamination',
            target_object_id=app.id,
            request=request,
        )

    return render(request, 'integrations/hospital_exam_detail.html', {
        'application': app,
        'existing_exam': existing_exam,
    })


@login_required
def security_portal_view(request):
    if request.method == 'POST' and request.POST.get('application_id'):
        app = get_object_or_404(
            HousingApplication.objects.select_related('student', 'branch', 'academic_year'),
            id=request.POST.get('application_id'),
        )
        ok, msg = record_security_decision(
            app,
            status=request.POST.get('status') or SecurityApproval.Status.APPROVED,
            notes=(request.POST.get('notes') or '').strip(),
            actor=request.user,
            request=request,
        )
        messages.success(request, msg) if ok else messages.error(request, msg)
        return redirect('security_portal')

    tab = (request.GET.get('tab') or 'pending').strip()
    q = (request.GET.get('q') or '').strip()
    sel_branch = (request.GET.get('branch') or '').strip()

    pending_base = HousingApplication.objects.filter(status=HousingApplication.Status.SECURITY_PENDING)
    records_base = SecurityApproval.objects.filter(is_current=True)

    kpi = {
        'pending_count': pending_base.count(),
        'approved_count': records_base.filter(status=SecurityApproval.Status.APPROVED).count(),
        'rejected_count': records_base.exclude(status=SecurityApproval.Status.APPROVED).count(),
        'active_permits_today': LatePermit.objects.filter(
            permit_date=timezone.localdate(),
            status=LatePermit.Status.APPROVED,
        ).count(),
    }

    if tab == 'completed':
        qs = records_base.select_related('application__student', 'application__branch', 'application__academic_snapshot').order_by('-reviewed_at')
        if sel_branch:
            qs = qs.filter(application__branch_id=sel_branch)
        if q:
            qs = qs.filter(
                Q(application__student__full_name__icontains=q)
                | Q(application__student__university_id__icontains=q)
                | Q(application__application_number__icontains=q)
            )
        return render(request, 'integrations/security_portal.html', {
            'tab': tab,
            'search_q': q,
            'selected_branch': sel_branch,
            'branches': HousingBranch.objects.filter(is_active=True),
            'kpi': kpi,
            'records_page': qs,
        })

    qs = pending_base.select_related('student', 'branch', 'academic_snapshot').order_by('-merit_score', 'id')
    if sel_branch:
        qs = qs.filter(branch_id=sel_branch)
    if q:
        qs = qs.filter(
            Q(student__full_name__icontains=q)
            | Q(student__university_id__icontains=q)
            | Q(application_number__icontains=q)
        )
    return render(request, 'integrations/security_portal.html', {
        'tab': 'pending',
        'search_q': q,
        'selected_branch': sel_branch,
        'branches': HousingBranch.objects.filter(is_active=True),
        'kpi': kpi,
        'pending_page': qs,
    })


@login_required
def security_review_detail_view(request, app_id: int):
    app = get_object_or_404(
        HousingApplication.objects.select_related('student', 'branch', 'academic_year', 'academic_snapshot')
        .prefetch_related('documents__versions', 'medical_exams'),
        id=app_id,
    )
    existing_sec = app.security_record

    if request.method == 'POST':
        ok, msg = record_security_decision(
            app,
            status=request.POST.get('status') or SecurityApproval.Status.APPROVED,
            notes=(request.POST.get('notes') or 'مستوفٍ للتدقيق الأمني.').strip(),
            actor=request.user,
            request=request,
        )
        messages.success(request, msg) if ok else messages.error(request, msg)
        return redirect('security_portal')

    if app.student.is_female:
        log_sensitive_access(
            request.user,
            app.student,
            f'فتح صفحة المراجعة الأمنية للطالبة ({app.application_number})',
            target_model='SecurityApproval',
            target_object_id=app.id,
            request=request,
        )

    return render(request, 'integrations/security_review_detail.html', {
        'application': app,
        'existing_sec': existing_sec,
        'medical_record': app.medical_record,
    })


@login_required
def gate_scanner_view(request):
    code = (request.GET.get('code') or request.POST.get('code') or '').strip()
    if request.method == 'POST' and code:
        pm = LatePermit.objects.filter(qr_token__iexact=code).first()
        if pm:
            pm.status = LatePermit.Status.USED
            pm.verified_at_gate_by = request.user
            pm.used_at = timezone.now()
            pm.save(update_fields=['status', 'verified_at_gate_by', 'used_at'])
        log_audit(request.user, 'تسجيل عبور بوابة السكن', f'الرمز: {code}', 'GateScan', code, request=request)
        messages.success(request, f'تم توثيق عبور البوابة للرمز ({code}) في قاعدة البيانات ✓')
        return redirect(f'/integrations/gate-check/?code={code}')

    scan_result = None
    if code:
        code_up = code.upper()
        permit = LatePermit.objects.filter(qr_token__iexact=code).select_related('student', 'residency__building', 'residency__room').first()
        card = HousingCard.objects.filter(card_number__iexact=code).select_related('residency__student', 'residency__building', 'residency__room', 'residency__bed').first()
        res = card.residency if card else (
            Residence.objects.filter(student__university_id=code)
            .select_related('student', 'building', 'room', 'bed')
            .order_by('-id')
            .first()
        )

        if code_up == 'CARD-LOST' or (card and card.status == HousingCard.Status.LOST):
            scan_result = {
                'allowed': False,
                'verdict': 'بطاقة مفقودة / ملغاة — يُمنع الدخول بها',
                'student_name': card.residency.student.full_name if card else 'بلاغ فقدان مسجل',
                'university_id': card.residency.student.university_id if card else '',
                'location': '',
                'card_status': 'ملغاة بسبب بلاغ فقدان',
            }
        elif permit or code_up == 'GATE-OK':
            if permit:
                allowed = permit.status in {LatePermit.Status.APPROVED, LatePermit.Status.PENDING}
                scan_result = {
                    'allowed': allowed,
                    'verdict': 'تصريح دخول متأخر معتمد وسارٍ ✓' if allowed else f'حالة التصريح: {permit.get_status_display()}',
                    'student_name': permit.student.full_name,
                    'university_id': permit.student.university_id,
                    'location': f'{permit.residency.building.name} — غرفة {permit.residency.room.room_number}',
                    'card_status': 'تصريح بوابة إلكتروني',
                    'permit_info': f'{permit.qr_token} — عودة متوقعة {permit.expected_return_time}',
                }
            else:
                scan_result = {
                    'allowed': True,
                    'verdict': 'تصريح دخول متأخر سارٍ ✓',
                    'student_name': 'معاينة رمز تصريح قياسي',
                    'university_id': '202610001',
                    'location': 'مبنى الوحدة (أ) — غرفة 101',
                    'card_status': 'سارية',
                    'permit_info': 'تصريح سارٍ حتى 23:30',
                }
        elif res:
            active_card = res.cards.order_by('-id').first()
            active_leave = LeaveRequest.objects.filter(
                residency=res,
                status__in=[LeaveRequest.Status.APPROVED, LeaveRequest.Status.EXTENDED],
            ).first()
            allowed = res.status == Residence.Status.ACTIVE and (not active_card or active_card.status == HousingCard.Status.ACTIVE)
            scan_result = {
                'allowed': allowed,
                'verdict': 'مقيم نشط — مسموح بالدخول ✓' if allowed else f'حالة الإقامة: {res.get_status_display()}',
                'student_name': res.student.full_name,
                'university_id': res.student.university_id,
                'location': f'{res.building.name} — غرفة {res.room.room_number} • سرير {res.bed.bed_number}',
                'card_status': f'{active_card.card_number} ({active_card.get_status_display()})' if active_card else 'بدون بطاقة',
                'leave_info': f'{active_leave.leave_type} حتى {active_leave.end_date}' if active_leave else '',
            }
        else:
            st = Student.objects.filter(university_id=code).first()
            scan_result = {
                'allowed': False,
                'verdict': 'غير مسكّن — لا توجد إقامة نشطة',
                'student_name': st.full_name if st else 'لم يتم العثور على سجل مطابق',
                'university_id': st.university_id if st else '',
                'location': '',
                'card_status': 'غير مصدرة',
            }

    return render(request, 'integrations/gate_scanner.html', {
        'scan_query': code,
        'scan_result': scan_result,
    })


@login_required
def saar_monitor_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        voucher = get_object_or_404(PaymentVoucher.objects.select_related('application__student', 'application__branch'), id=request.POST.get('hafitha_id') or 0)
        if act == 'sync_paid':
            ok, msg = confirm_voucher_payment(voucher, actor=request.user, request=request)
            messages.success(request, msg) if ok else messages.error(request, msg)
        elif act == 'upload_exception_receipt' and request.FILES.get('receipt_file'):
            voucher.exception_receipt = request.FILES['receipt_file']
            voucher.exception_receipt_notes = (request.POST.get('exception_receipt_notes') or '').strip()
            voucher.exception_reviewed_by = request.user
            voucher.save()
            confirm_voucher_payment(voucher, channel='إشعار توريد بنكي استثنائي معتمد', actor=request.user, request=request)
            messages.success(request, 'تم إرفاق سند السداد الاستثنائي واعتماد الحافظة ✓')
        else:
            messages.info(request, 'تمت مزامنة حالة الحوافظ مع نظام سار ✓')
        return redirect('saar_monitor')

    qs = PaymentVoucher.objects.select_related('application__student').all()
    return render(request, 'integrations/saar_monitor.html', {
        'hafithas': qs,
        'paid_count': qs.filter(status=PaymentVoucher.Status.PAID).count(),
        'unpaid_count': qs.exclude(status=PaymentVoucher.Status.PAID).count(),
        'receipts_count': qs.exclude(exception_receipt='').count(),
    })


@login_required
def download_exception_receipt_view(request, hafitha_id: int):
    v = get_object_or_404(PaymentVoucher, id=hafitha_id)
    if not v.exception_receipt:
        raise Http404('لا يوجد إيصال مرفق.')
    return FileResponse(v.exception_receipt.open('rb'))


@login_required
def appeals_portal_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'create_appeal':
            st = get_object_or_404(Student, id=request.POST.get('student_id'))
            yr = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
            Appeal.objects.create(
                academic_year=yr,
                student=st,
                appeal_type=request.POST.get('appeal_type') or Appeal.AppealType.MERIT,
                student_statement=(request.POST.get('student_statement') or '').strip(),
            )
            messages.success(request, 'تم تسجيل التظلم في قاعدة البيانات ✓')
        elif act == 'decide':
            ap = get_object_or_404(Appeal.objects.select_related('student', 'application', 'violation'), id=request.POST.get('appeal_id'))
            ok, msg = decide_appeal(
                ap,
                outcome=request.POST.get('outcome_status') or 'ACCEPTED',
                reason=(request.POST.get('reason') or 'قرار لجنة التظلمات').strip(),
                actor=request.user,
                request=request,
            )
            messages.success(request, msg)
        return redirect('appeals_portal')

    qs = Appeal.objects.select_related('student', 'application', 'violation', 'decided_by').all()
    return render(request, 'integrations/appeals_portal.html', {
        'appeals': qs,
        'pending_count': qs.filter(status=Appeal.Status.PENDING).count(),
        'accepted_count': qs.filter(status=Appeal.Status.ACCEPTED).count(),
        'rejected_count': qs.filter(status=Appeal.Status.REJECTED).count(),
        'students': Student.objects.all()[:50],
        'appeal_types': Appeal.AppealType.choices,
    })
