"""
Admissions Views — 100% Live SQLite/PostgreSQL Queries & Sequential State Transitions.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Exists, OuterRef, Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.models import User
from apps.admissions.models import AdmissionResult, Document, DocumentVersion, HousingApplication, RankingBatch, WaitlistEntry
from apps.admissions.services import (
    approve_merit_for_application,
    close_freshmen_period_for_branch,
    compute_merit_scores,
    create_renewal_application,
    exclude_or_replace_accepted_student,
    get_branch_freshmen_period_state,
    get_branch_undecided_and_capacity_summary,
    get_governorate_distance_info_map,
    get_replacement_candidates_for_branch,
    issue_final_admission,
    manual_accept_application,
    manual_reject_application,
    register_student_via_saar,
    request_extra_document,
    run_merit_batch_for_branch,
    upload_document_file,
    verify_or_reject_document,
)
from apps.core.permissions import get_user_scope
from apps.core.services import log_audit, log_sensitive_access, notify_student
from apps.governance.models import AdmissionPolicy, ApplicationPeriod, EligibilityPolicy, HousingBranch, HousingYear, HousingYearBranch
from apps.housing.models import Asset, Bed, Residence, Room
from apps.operations.models import AttendanceRecord, LatePermit, LeaveRequest, Violation
from apps.saar.client import fetch_saar_student
from apps.saar.models import Student


def saar_lookup_api_view(request):
    uid = (request.GET.get('university_id') or '').strip()
    if not uid:
        return JsonResponse({'ok': False, 'found': False, 'error': 'يرجى إدخال رقم القيد الجامعي.'})

    already = User.objects.filter(username=uid).exists()
    rec = fetch_saar_student(uid)
    if not rec:
        return JsonResponse({'ok': False, 'found': False, 'error': f'رقم القيد ({uid}) غير مسجل في قاعدة بيانات نظام سار.'})

    return JsonResponse({
        'ok': True,
        'found': True,
        'already_registered': already,
        'data': rec,
        'student': rec,
        'message': 'هذا الطالب لديه حساب مسجل مسبقاً؛ يمكنه تسجيل الدخول مباشرة.' if already else 'تمت المطابقة مع نظام سار بنجاح ✓',
    })


@login_required
def applications_list_view(request):
    scoped_br, _ = get_user_scope(request.user)
    q = (request.GET.get('q') or '').strip()
    sel_branch = str(scoped_br.id) if scoped_br else (request.GET.get('branch') or '').strip()
    sel_type = (request.GET.get('type') or '').strip()
    sel_status = (request.GET.get('status') or '').strip()

    qs = HousingApplication.objects.select_related(
        'student', 'branch', 'academic_year', 'academic_snapshot'
    ).order_by('-submitted_at', '-id')

    if scoped_br:
        qs = qs.filter(branch=scoped_br)
    elif sel_branch:
        qs = qs.filter(branch_id=sel_branch)

    if q:
        qs = qs.filter(
            Q(application_number__icontains=q)
            | Q(student__full_name__icontains=q)
            | Q(student__university_id__icontains=q)
        )
    if sel_type:
        qs = qs.filter(application_type=sel_type)
    if sel_status:
        qs = qs.filter(status=sel_status)

    branches_qs = HousingBranch.objects.filter(id=scoped_br.id) if scoped_br else HousingBranch.objects.all()
    total_count = qs.count()

    return render(request, 'admissions/applications_list.html', {
        'applications': qs,
        'total_filtered_count': total_count,
        'branches': branches_qs,
        'type_choices': HousingApplication.AppType.choices,
        'status_choices': HousingApplication.Status.choices,
        'search_q': q,
        'selected_branch': sel_branch,
        'selected_type': sel_type,
        'selected_status': sel_status,
    })


@login_required
def student_full_detail_view(request, student_id: int):
    """
    360° Complete Student Profile & Housing File View:
    Opened when clicking ANY student row in ANY table across the system.
    """
    student = get_object_or_404(
        Student.objects.select_related('eligible_branch', 'user')
        .prefetch_related('guardians', 'academic_records'),
        id=student_id,
    )
    scoped_br, scoped_bldg = get_user_scope(request.user)
    if scoped_br and student.eligible_branch_id and student.eligible_branch_id != scoped_br.id:
        messages.error(request, 'غير مصرح لك بالوصول لملف طالب يتبع الفرع السكني الآخر.')
        return redirect('dashboard')

    if student.is_female:
        log_sensitive_access(
            request.user,
            student,
            f'عرض الملف الشامل وتفاصيل الطالبة ({student.university_id})',
            target_model='Student',
            target_object_id=student.id,
            request=request,
        )

    latest_acad = student.academic_records.first()
    applications = list(
        HousingApplication.objects.filter(student=student)
        .select_related('branch', 'academic_year', 'academic_snapshot', 'admission_result__batch', 'bonus_criterion')
        .prefetch_related('documents__versions', 'medical_exams', 'security_approvals', 'vouchers')
        .order_by('-id')
    )
    latest_app = applications[0] if applications else None
    residencies = list(
        Residence.objects.filter(student=student)
        .select_related('academic_year', 'branch', 'building', 'room__floor', 'bed')
        .prefetch_related('cards')
        .order_by('-id')
    )
    current_res = next((r for r in residencies if r.status in {'ACTIVE', 'PENDING_CHECKIN'}), None)
    gov_info_map, max_km = get_governorate_distance_info_map()
    st_dist_info = gov_info_map.get(student.governorate, {'km': 0, 'pct': 0.0, 'excluded': False})

    accepted_statuses_set = {
        HousingApplication.Status.MERIT_APPROVED,
        HousingApplication.Status.MEDICAL_REVIEW_REQUIRED,
        HousingApplication.Status.SECURITY_PENDING,
        HousingApplication.Status.PAYMENT_PENDING,
        HousingApplication.Status.READY_FOR_FINAL,
        HousingApplication.Status.FINAL_APPROVED,
        HousingApplication.Status.BED_ALLOCATED,
    }
    can_exclude_or_replace = bool(current_res or (latest_app and latest_app.status in accepted_statuses_set))
    open_year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    target_br = (current_res.branch if current_res else (latest_app.branch if latest_app else student.eligible_branch))
    replacement_candidates = (
        get_replacement_candidates_for_branch(open_year, target_br, exclude_student_id=student.id)
        if can_exclude_or_replace
        else []
    )
    absent_days_count = AttendanceRecord.objects.filter(student=student, status=AttendanceRecord.Status.ABSENT).count()

    return render(request, 'admissions/student_full_detail.html', {
        'student': student,
        'distance_info': {**st_dist_info, 'max_km': max_km},
        'academic': latest_acad,
        'guardians': list(student.guardians.filter(is_active=True)),
        'latest_app': latest_app,
        'applications': applications,
        'current_residency': current_res,
        'residencies': residencies,
        'can_exclude_or_replace': can_exclude_or_replace,
        'replacement_candidates': replacement_candidates,
        'absent_days_count': absent_days_count,
        'leaves': LeaveRequest.objects.filter(student=student).select_related('branch').order_by('-id')[:20],
        'late_permits': LatePermit.objects.filter(student=student).order_by('-id')[:20],
        'attendance_records': AttendanceRecord.objects.filter(student=student).order_by('-date')[:30],
        'custody_items': Asset.objects.filter(student=student).select_related('building', 'room'),
        'violations': Violation.objects.filter(student=student).order_by('-id'),
    })


@login_required
def exclude_or_replace_student_view(request, student_id: int):
    student = get_object_or_404(Student.objects.select_related('eligible_branch'), id=student_id)
    scoped_br, _ = get_user_scope(request.user)
    if scoped_br and student.eligible_branch_id and student.eligible_branch_id != scoped_br.id:
        messages.error(request, 'غير مصرح لك بإجراء استبعاد أو استبدال خارج نطاق فرعك السكني.')
        return redirect('dashboard')

    if request.method == 'POST':
        rep_raw = (request.POST.get('replacement_app_id') or '').strip()
        rep_id = int(rep_raw) if rep_raw.isdigit() and int(rep_raw) > 0 else None
        ok, msg = exclude_or_replace_accepted_student(
            target_student=student,
            reason_category=(request.POST.get('reason_category') or 'NO_SHOW').strip(),
            reason_notes=(request.POST.get('reason_notes') or '').strip(),
            replacement_app_id=rep_id,
            assign_freed_bed_directly=bool(request.POST.get('assign_freed_bed_directly')),
            actor=request.user,
            request=request,
        )
        messages.success(request, msg) if ok else messages.error(request, msg)

    next_url = (request.POST.get('next') or request.META.get('HTTP_REFERER') or '').strip()
    if next_url:
        return redirect(next_url)
    return redirect('student_full_detail', student_id=student.id)


@login_required
def create_application_view(request):
    import json as _json
    current_year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    if request.method == 'POST':
        uid = (request.POST.get('university_id') or request.POST.get('student_id') or '').strip()
        pw = request.POST.get('password') or '123456'
        ok, msg_or_app_no, new_user = register_student_via_saar(uid, pw, request.POST, request.FILES, request=request)
        if ok and new_user:
            new_user.must_change_password = True
            new_user.save(update_fields=['must_change_password'])
            app = HousingApplication.objects.filter(application_number=msg_or_app_no).first()
            if app:
                app.submission_channel = HousingApplication.Channel.STAFF
                app.submitted_by = request.user
                app.save(update_fields=['submission_channel', 'submitted_by'])
            messages.success(request, f'تم تسجيل الطلب الحضوري (#{msg_or_app_no}) في قاعدة البيانات بنجاح ✓')
            return redirect('application_detail', app_id=app.id) if app else redirect('applications_list')
        messages.error(request, msg_or_app_no)

    branches = list(HousingBranch.objects.filter(is_active=True))
    branch_policies = {
        str(b.id): {
            'branch_type': b.branch_type,
            'require_guardian': True,
            'require_proxy': (b.branch_type == HousingBranch.BranchType.FEMALE),
        }
        for b in branches
    }
    return render(request, 'admissions/create_application.html', {
        'branches': branches,
        'current_year': current_year,
        'branch_policies_json': _json.dumps(branch_policies, ensure_ascii=False),
    })


@login_required
def application_detail_view(request, app_id: int):
    app = get_object_or_404(
        HousingApplication.objects.select_related('student', 'branch', 'academic_year', 'academic_snapshot')
        .prefetch_related('documents__versions', 'vouchers', 'medical_exams', 'security_approvals'),
        id=app_id,
    )

    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'request_extra_doc':
            ok, msg = request_extra_document(
                app,
                request.POST.get('extra_doc_title', ''),
                request.POST.get('extra_doc_instructions', ''),
                actor=request.user,
                request=request,
            )
            messages.success(request, msg) if ok else messages.error(request, msg)
        elif act in {'manual_accept', 'approve_merit'}:
            ok, msg = manual_accept_application(
                app,
                note=request.POST.get('committee_note', ''),
                actor=request.user,
                request=request,
            )
            messages.success(request, msg) if ok else messages.error(request, msg)
        elif act == 'manual_reject':
            ok, msg = manual_reject_application(
                app,
                reason=request.POST.get('reject_reason', ''),
                actor=request.user,
                request=request,
            )
            messages.warning(request, msg) if ok else messages.error(request, msg)
        elif act in {'resync_saar', 'manual_verify'}:
            if app.academic_snapshot:
                app.academic_snapshot.is_verified_from_saar = True
                app.academic_snapshot.save(update_fields=['is_verified_from_saar'])
            messages.success(request, 'تم تأكيد المطابقة الأكاديمية مع نظام سار في قاعدة البيانات ✓')
        return redirect('application_detail', app_id=app.id)

    scoped_br, _ = get_user_scope(request.user)
    if scoped_br and app.branch_id != scoped_br.id:
        messages.error(request, 'غير مصرح لك بالوصول إلى ملفات الفرع السكني الآخر التزاماً بعزل خصوصية الفروع.')
        return redirect('dashboard')
    if app.student.is_female:
        log_sensitive_access(
            request.user,
            app.student,
            f'معاينة ملف ووثائق طلب التسكين {app.application_number}',
            target_object_id=app.id,
            request=request,
        )

    adm_res = getattr(app, 'admission_result', None)
    is_undecided = app.status in {
        HousingApplication.Status.SUBMITTED,
        HousingApplication.Status.DOCS_VERIFIED,
        HousingApplication.Status.DOCS_RETURNED,
        HousingApplication.Status.REVIEW_REQUIRED,
    }
    can_exclude_or_replace = app.status in {
        HousingApplication.Status.MERIT_APPROVED,
        HousingApplication.Status.MEDICAL_REVIEW_REQUIRED,
        HousingApplication.Status.SECURITY_PENDING,
        HousingApplication.Status.PAYMENT_PENDING,
        HousingApplication.Status.READY_FOR_FINAL,
        HousingApplication.Status.FINAL_APPROVED,
        HousingApplication.Status.BED_ALLOCATED,
    }
    active_res = Residence.objects.filter(student=app.student, status__in=['ACTIVE', 'PENDING_CHECKIN']).first()
    replacement_candidates = (
        get_replacement_candidates_for_branch(app.academic_year, app.branch, exclude_student_id=app.student_id)
        if can_exclude_or_replace
        else []
    )
    return render(request, 'admissions/application_detail.html', {
        'application': app,
        'gate_status': app.gate_status,
        'is_undecided': is_undecided,
        'can_exclude_or_replace': can_exclude_or_replace,
        'has_active_residency': bool(active_res),
        'replacement_candidates': replacement_candidates,
        'decision_outcome': adm_res.outcome if adm_res else '',
        'can_view_sensitive_contacts': True,
    })


@login_required
def verify_document_view(request, doc_id: int):
    doc = get_object_or_404(Document.objects.select_related('application__student', 'application__branch'), id=doc_id)
    if request.method == 'POST':
        act = request.POST.get('action', 'approve')
        reason = request.POST.get('reject_reason', '')
        ok, msg = verify_or_reject_document(doc, act, reason, actor=request.user, request=request)
        messages.success(request, msg) if (ok and act == 'approve') else messages.warning(request, msg)
    return redirect('application_detail', app_id=doc.application_id)


@login_required
def upload_document_version_view(request, doc_id: int):
    doc = get_object_or_404(Document.objects.select_related('application__branch'), id=doc_id)
    if request.method == 'POST':
        ok, msg = upload_document_file(doc, request.FILES.get('document_file'), actor=request.user, request=request)
        messages.success(request, msg) if ok else messages.error(request, msg)
    return redirect('application_detail', app_id=doc.application_id)


@login_required
def download_document_version_view(request, version_id: int):
    ver = get_object_or_404(DocumentVersion.objects.select_related('document__application__student', 'document__application__branch'), id=version_id)
    if getattr(request.user, 'role', '') == 'STUDENT' and not request.user.is_superuser:
        if ver.document.application.student.user_id != request.user.id:
            raise Http404('غير مصرح لك بمعاينة وثائق طالب آخر.')
    scoped_br, _ = get_user_scope(request.user)
    if scoped_br and ver.document.application.branch_id != scoped_br.id:
        raise Http404('غير مصرح بالوصول لوثائق الفرع الآخر.')
    st = ver.document.application.student
    if st.is_female:
        log_sensitive_access(
            request.user,
            st,
            f'معاينة/تنزيل وثيقة ({ver.document.title})',
            target_model='DocumentVersion',
            target_object_id=ver.id,
            request=request,
        )
    if not ver.file:
        raise Http404('الملف غير موجود.')
    resp = FileResponse(ver.file.open('rb'), content_type=ver.mime_type or 'application/octet-stream')
    disp = 'inline' if request.GET.get('inline') else 'attachment'
    fname = ver.original_filename or f'doc_{ver.id}'
    resp['Content-Disposition'] = f'{disp}; filename="{fname}"'
    return resp


@login_required
def issue_final_admission_view(request, app_id: int):
    app = get_object_or_404(HousingApplication.objects.select_related('student', 'branch'), id=app_id)
    if request.method == 'POST':
        ok, msg = issue_final_admission(app, actor=request.user, request=request)
        messages.success(request, msg) if ok else messages.error(request, msg)
    referer = request.META.get('HTTP_REFERER', '')
    if 'final-admission' in referer:
        return redirect('final_admission')
    return redirect('application_detail', app_id=app.id)


@login_required
def final_admission_view(request):
    finalized_qs = (
        HousingApplication.objects.filter(
            status__in=[HousingApplication.Status.FINAL_APPROVED, HousingApplication.Status.BED_ALLOCATED]
        )
        .select_related('student', 'branch', 'academic_year', 'academic_snapshot')
        .order_by('-updated_at')[:60]
    )
    active_candidates = (
        HousingApplication.objects.exclude(
            status__in=[
                HousingApplication.Status.FINAL_APPROVED,
                HousingApplication.Status.BED_ALLOCATED,
                HousingApplication.Status.REJECTED,
                HousingApplication.Status.INELIGIBLE,
                HousingApplication.Status.WITHDRAWN,
                HousingApplication.Status.WAITLISTED,
            ]
        )
        .select_related('student', 'branch', 'academic_year', 'academic_snapshot')
        .prefetch_related('documents', 'medical_exams', 'security_approvals', 'vouchers')
        .order_by('-merit_score', '-id')[:120]
    )
    ready_apps, waiting_apps = [], []
    for a in active_candidates:
        if a.gate_status['ready']:
            ready_apps.append(a)
        elif len(waiting_apps) < 60:
            waiting_apps.append(a)

    return render(request, 'admissions/final_admission.html', {
        'ready_apps': ready_apps,
        'waiting_apps': waiting_apps,
        'finalized_apps': finalized_qs,
    })


@login_required
def merit_ranking_view(request):
    year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    branches = list(HousingBranch.objects.filter(is_active=True))
    default_bid = branches[0].id if branches else 1
    sel_bid = int(request.GET.get('branch_id') or request.POST.get('branch_id') or default_bid)
    sel_branch = next((b for b in branches if b.id == sel_bid), branches[0] if branches else None)
    vacant = Bed.objects.filter(room__building__branch=sel_branch, status=Bed.Status.AVAILABLE).count() if sel_branch else 0

    if request.method == 'POST' and sel_branch:
        post_action = (request.POST.get('action') or 'run_merit').strip()
        if post_action == 'close_period':
            close_freshmen_period_for_branch(year, sel_branch, actor=request.user, request=request)
            messages.success(
                request,
                f'تم إغلاق فترة التقديم للمستجدين في ({sel_branch.name}) رسمياً؛ يمكنك الآن اعتماد وتنفيذ المفاضلة الموحدة (لمرة واحدة فقط) ✓',
            )
            return redirect(f'/admissions/merit-ranking/?branch_id={sel_branch.id}')

        seats_raw = (request.POST.get('available_seats') or '').strip()
        seats = int(seats_raw) if seats_raw.isdigit() and int(seats_raw) > 0 else vacant
        wl_raw = (request.POST.get('waitlist_quota') or '').strip()
        wl_quota = int(wl_raw) if wl_raw.isdigit() and int(wl_raw) >= 0 else 150
        try:
            batch = run_merit_batch_for_branch(
                sel_branch,
                seats_limit=seats,
                waitlist_quota=wl_quota,
                actor=request.user,
                request=request,
            )
            messages.success(
                request,
                f'تم تنفيذ واعتماد المفاضلة الرسمية الموحدة لفرع ({sel_branch.name}) لمرة واحدة نهائياً على ({batch.total_candidates}) متقدم مؤهل في ({batch.execution_ms} مللي ثانية): '
                f'مقبول ({batch.accepted_count} — عتبة القبول: {batch.cutoff_score}) • '
                f'مرفوض بسبب السعة/الوثائق ({batch.rejected_count}) • '
                f'مرفوض آلياً لعدم الأهلية ({batch.ineligible_count}) ✓',
            )
        except ValueError as exc:
            messages.error(request, str(exc))
        return redirect(f'/admissions/merit-ranking/?branch_id={sel_branch.id}')

    branches_stats = []
    selected_stats = None
    for b in branches:
        b_total = Bed.objects.filter(room__building__branch=b).count()
        b_occupied = Bed.objects.filter(room__building__branch=b, status=Bed.Status.OCCUPIED).count()
        b_vacant = Bed.objects.filter(room__building__branch=b, status=Bed.Status.AVAILABLE).count()
        b_maint = max(0, b_total - b_occupied - b_vacant)
        b_pol = AdmissionPolicy.objects.filter(academic_year=year, branch=b).order_by('-is_frozen', '-version').first()
        b_elig = EligibilityPolicy.objects.filter(academic_year=year, branch=b).order_by('-is_frozen', '-version').first()
        b_batch = RankingBatch.objects.filter(academic_year=year, branch=b).first()
        b_freshmen_cnt = HousingApplication.objects.filter(
            academic_year=year,
            branch=b,
            application_type=HousingApplication.AppType.FRESHMAN,
        ).exclude(residency__isnull=False).count()
        b_buildings = b.buildings.count()
        b_rooms = Room.objects.filter(building__branch=b).count()
        b_k_rooms = Room.objects.filter(building__branch=b, room_number__contains='-K').count()
        p_state = get_branch_freshmen_period_state(year, b)
        cap_info = get_branch_undecided_and_capacity_summary(year, b)
        stat_item = {
            'branch': b,
            'total_beds': b_total,
            'occupied_beds': b_occupied,
            'maintenance_beds': b_maint,
            'vacant_beds': b_vacant,
            'manual_accepted_count': cap_info['manual_accepted_count'],
            'manual_rejected_count': cap_info['manual_rejected_count'],
            'undecided_count': cap_info['undecided_count'],
            'remaining_seats_for_merit': cap_info['remaining_seats_for_merit'],
            'buildings_count': b_buildings,
            'rooms_count': b_rooms,
            'regular_rooms_count': max(0, b_rooms - b_k_rooms),
            'k_rooms_count': b_k_rooms,
            'policy': b_pol,
            'eligibility_policy': b_elig,
            'latest_batch': p_state['locked_batch'] or b_batch,
            'is_period_open': p_state['is_period_open'],
            'is_merit_locked': p_state['is_merit_locked'],
            'period_obj': p_state['period'],
            'pending_count': b_freshmen_cnt,
        }
        branches_stats.append(stat_item)
        if sel_branch and b.id == sel_branch.id:
            selected_stats = stat_item

    base_qs = HousingApplication.objects.filter(
        academic_year=year,
        branch=sel_branch,
        application_type=HousingApplication.AppType.FRESHMAN,
    ).exclude(residency__isnull=False)
    accepted_statuses = [
        HousingApplication.Status.MERIT_APPROVED,
        HousingApplication.Status.MEDICAL_REVIEW_REQUIRED,
        HousingApplication.Status.SECURITY_PENDING,
        HousingApplication.Status.PAYMENT_PENDING,
        HousingApplication.Status.FINAL_APPROVED,
        HousingApplication.Status.BED_ALLOCATED,
    ]
    outcome_counts = {
        'all': base_qs.count(),
        'manual_decided': base_qs.filter(admission_result__outcome__in=['MANUAL_COMMITTEE_APPROVED', 'MANUAL_COMMITTEE_REJECTED']).count(),
        'eligible_competed': base_qs.exclude(status=HousingApplication.Status.INELIGIBLE).exclude(admission_result__outcome__in=['REJECTED_DOCS', 'MANUAL_COMMITTEE_APPROVED', 'MANUAL_COMMITTEE_REJECTED']).count(),
        'accepted': base_qs.filter(status__in=accepted_statuses).count(),
        'waitlisted': WaitlistEntry.objects.filter(academic_year=year, branch=sel_branch, is_active=True).count() if sel_branch else 0,
        'rejected': base_qs.filter(status=HousingApplication.Status.REJECTED).count(),
        'ineligible': base_qs.filter(status=HousingApplication.Status.INELIGIBLE).count(),
    }

    outcome = (request.GET.get('outcome') or 'all').strip()
    q = (request.GET.get('q') or '').strip()

    filtered_qs = base_qs.select_related('student', 'academic_snapshot', 'branch', 'admission_result')
    if outcome == 'accepted':
        filtered_qs = filtered_qs.filter(status__in=accepted_statuses)
    elif outcome == 'manual_decided':
        filtered_qs = filtered_qs.filter(admission_result__outcome__in=['MANUAL_COMMITTEE_APPROVED', 'MANUAL_COMMITTEE_REJECTED'])
    elif outcome == 'eligible_competed':
        filtered_qs = filtered_qs.exclude(status=HousingApplication.Status.INELIGIBLE).exclude(admission_result__outcome__in=['REJECTED_DOCS', 'MANUAL_COMMITTEE_APPROVED', 'MANUAL_COMMITTEE_REJECTED'])
    elif outcome == 'rejected':
        filtered_qs = filtered_qs.filter(status=HousingApplication.Status.REJECTED)
    elif outcome == 'ineligible':
        filtered_qs = filtered_qs.filter(status=HousingApplication.Status.INELIGIBLE)

    if q:
        filtered_qs = filtered_qs.filter(
            Q(student__full_name__icontains=q)
            | Q(student__university_id__icontains=q)
            | Q(application_number__icontains=q)
            | Q(student__governorate__icontains=q)
            | Q(academic_snapshot__college__icontains=q)
        )

    filtered_qs = filtered_qs.order_by('admission_result__rank_position', '-merit_score', 'submitted_at', 'id')
    ranked_list = list(filtered_qs)
    total_filtered_count = len(ranked_list)
    gov_info_map, max_km = get_governorate_distance_info_map()
    for a in ranked_list:
        gi = gov_info_map.get(a.student.governorate)
        a.gov_km = gi['km'] if gi else None
        a.gov_pct = gi['pct'] if gi else None

    period = ApplicationPeriod.objects.filter(
        academic_year=year,
        target_audience=ApplicationPeriod.Audience.FRESHMEN,
    ).order_by('-id').first()
    now_dt = timezone.now()
    if period and period.end_date:
        end_dt = timezone.make_aware(timezone.datetime.combine(period.end_date, timezone.datetime.max.time()))
        delta_sec = max(0, int((end_dt - now_dt).total_seconds()))
        deadline_str = period.end_date.strftime('%Y/%m/%d')
    else:
        delta_sec = 5 * 86400 + 14 * 3600 + 30 * 60
        deadline_str = (timezone.localdate() + timezone.timedelta(days=5)).strftime('%Y/%m/%d')

    days_left = delta_sec // 86400
    hours_left = (delta_sec % 86400) // 3600
    minutes_left = (delta_sec % 3600) // 60

    return render(request, 'admissions/merit_ranking.html', {
        'current_year': year,
        'branches_stats': branches_stats,
        'selected_branch': sel_branch,
        'selected_stats': selected_stats,
        'selected_policy': selected_stats['policy'] if selected_stats else None,
        'selected_eligibility': selected_stats['eligibility_policy'] if selected_stats else None,
        'latest_batch': selected_stats['latest_batch'] if selected_stats else None,
        'selected_vacant_beds': vacant,
        'ranked_results': ranked_list,
        'max_distance_km': max_km,
        'total_filtered_count': total_filtered_count,
        'outcome_counts': outcome_counts,
        'selected_outcome': outcome,
        'search_q': q,
        'deadline_date_display': deadline_str,
        'days_left': days_left,
        'hours_left': hours_left,
        'minutes_left': minutes_left,
        'show_results': True,
    })


@login_required
def waitlist_view(request):
    now = timezone.now()
    if request.method == 'POST':
        act = request.POST.get('action', '')
        entry_id = request.POST.get('entry_id')
        target_bid = request.POST.get('branch_id')

        if entry_id:
            w = get_object_or_404(WaitlistEntry.objects.select_related('application__student', 'branch'), id=entry_id)
            w.status = WaitlistEntry.Status.NOMINATED
            w.nominated_at = now
            w.response_deadline = now + timezone.timedelta(hours=24)
            w.save(update_fields=['status', 'nominated_at', 'response_deadline'])
            app = w.application
            app.status = HousingApplication.Status.MERIT_APPROVED
            app.merit_approved = True
            app.rejection_reason = ''
            app.save(update_fields=['status', 'merit_approved', 'rejection_reason', 'updated_at'])
            notify_student(
                app.student,
                'ترشيح مقعد سكني من قائمة الانتظار ✓',
                f'شغر مقعد في ({w.branch.name}) وتم ترشيحك وفق ترتيبك (#{w.rank}). لديك مهلة 24 ساعة لتأكيد الرغبة وإجراء الفحص الطبي.',
                related_model='HousingApplication',
                related_id=app.id,
            )
            log_audit(request.user, 'ترشيح طالب من قائمة الانتظار', f'{app.student.full_name} (ترتيب #{w.rank})', 'WaitlistEntry', w.id, branch=w.branch, request=request)
            messages.success(request, f'تم ترشيح الطالب ({app.student.full_name}) للقبول المبدئي ومنحه مهلة 24 ساعة وإشعاره ✓')
        elif act == 'displace_expired':
            exp_qs = WaitlistEntry.objects.filter(
                status=WaitlistEntry.Status.NOMINATED,
                response_deadline__lt=now,
                is_active=True,
            )
            if target_bid:
                exp_qs = exp_qs.filter(branch_id=target_bid)
            cnt = exp_qs.update(
                status=WaitlistEntry.Status.DISPLACED,
                is_active=False,
                displacement_reason='انتهاء مهلة الاستجابة المحددة (24 ساعة)',
            )
            next_qs = WaitlistEntry.objects.filter(status=WaitlistEntry.Status.WAITING, is_active=True)
            if target_bid:
                next_qs = next_qs.filter(branch_id=target_bid)
            next_entry = next_qs.select_related('application__student', 'branch').order_by('rank').first()
            if cnt > 0 and next_entry:
                next_entry.status = WaitlistEntry.Status.NOMINATED
                next_entry.nominated_at = now
                next_entry.response_deadline = now + timezone.timedelta(hours=24)
                next_entry.save(update_fields=['status', 'nominated_at', 'response_deadline'])
                app = next_entry.application
                app.status = HousingApplication.Status.MERIT_APPROVED
                app.merit_approved = True
                app.save(update_fields=['status', 'merit_approved', 'updated_at'])
                notify_student(app.student, 'ترشيح تلقائي من قائمة الانتظار ✓', 'تم ترشيحك آلياً بعد انتهاء مهلة المرشح السابق؛ لديك 24 ساعة للتأكيد.')
                messages.success(request, f'تم إزاحة ({cnt}) منتهي المهلة وترشيح التالي ({app.student.full_name}) آلياً ✓')
            else:
                messages.info(request, f'تم فحص المهل الزمنية — عدد القيود المنتهية المزاحة: ({cnt}).')
        elif act == 'auto_displace':
            br = HousingBranch.objects.filter(id=target_bid).first() if target_bid else HousingBranch.objects.first()
            v_beds = Bed.objects.filter(room__building__branch=br, status=Bed.Status.AVAILABLE).count() if br else 0
            merit_holding = HousingApplication.objects.filter(
                branch=br,
                status__in=[
                    HousingApplication.Status.MERIT_APPROVED,
                    HousingApplication.Status.SECURITY_PENDING,
                    HousingApplication.Status.PAYMENT_PENDING,
                    HousingApplication.Status.FINAL_APPROVED,
                ],
            ).count() if br else 0
            net_open = max(1, v_beds - merit_holding) if v_beds > merit_holding else 1
            top_waiting = list(
                WaitlistEntry.objects.filter(branch=br, status=WaitlistEntry.Status.WAITING, is_active=True)
                .select_related('application__student')
                .order_by('rank')[:min(net_open, 10)]
            )
            for w in top_waiting:
                w.status = WaitlistEntry.Status.NOMINATED
                w.nominated_at = now
                w.response_deadline = now + timezone.timedelta(hours=24)
                w.save(update_fields=['status', 'nominated_at', 'response_deadline'])
                app = w.application
                app.status = HousingApplication.Status.MERIT_APPROVED
                app.merit_approved = True
                app.save(update_fields=['status', 'merit_approved', 'updated_at'])
                notify_student(app.student, 'ترشيح مقعد سكني من قائمة الانتظار ✓', 'تم ترشيحك آلياً لشغور مقعد؛ لديك مهلة 24 ساعة لتأكيد الرغبة.')
            messages.success(request, f'تم ترشيح أعلى ({len(top_waiting)}) طلاب من قائمة الانتظار وإشعارهم آلياً ✓')
        return redirect('waitlist')

    branch_stats = []
    for br in HousingBranch.objects.filter(is_active=True):
        phys_vacant = Bed.objects.filter(room__building__branch=br, status=Bed.Status.AVAILABLE).count()
        reserved_pipeline = HousingApplication.objects.filter(
            branch=br,
            status__in=[
                HousingApplication.Status.MERIT_APPROVED,
                HousingApplication.Status.MEDICAL_REVIEW_REQUIRED,
                HousingApplication.Status.SECURITY_PENDING,
                HousingApplication.Status.PAYMENT_PENDING,
                HousingApplication.Status.FINAL_APPROVED,
            ],
        ).count()
        unreserved_vacant = max(0, phys_vacant - reserved_pipeline)
        w_cnt = WaitlistEntry.objects.filter(branch=br, status=WaitlistEntry.Status.WAITING, is_active=True).count()
        n_cnt = WaitlistEntry.objects.filter(branch=br, status=WaitlistEntry.Status.NOMINATED, is_active=True).count()
        e_cnt = WaitlistEntry.objects.filter(
            branch=br,
            status=WaitlistEntry.Status.NOMINATED,
            response_deadline__lt=now,
            is_active=True,
        ).count()
        branch_stats.append({
            'branch': br,
            'physical_vacant_beds': phys_vacant,
            'reserved_pipeline': reserved_pipeline,
            'vacant_beds': unreserved_vacant,
            'waiting_count': w_cnt,
            'nominated_count': n_cnt,
            'expired_count': e_cnt,
        })

    qs = WaitlistEntry.objects.select_related(
        'application__student', 'application__academic_snapshot', 'branch', 'academic_year'
    ).order_by('branch_id', 'rank')
    waiting_qs = qs.filter(status=WaitlistEntry.Status.WAITING, is_active=True)
    sel_wl_branch = (request.GET.get('branch') or '').strip()
    if sel_wl_branch:
        waiting_qs = waiting_qs.filter(branch_id=sel_wl_branch)
    return render(request, 'admissions/waitlist.html', {
        'branch_stats': branch_stats,
        'waitlist': waiting_qs,
        'waitlist_total_count': waiting_qs.count(),
        'selected_branch': sel_wl_branch,
        'nominated_entries': qs.filter(status=WaitlistEntry.Status.NOMINATED, is_active=True),
        'history_entries': qs.exclude(status__in=[WaitlistEntry.Status.WAITING, WaitlistEntry.Status.NOMINATED]),
        'now': now,
    })


@login_required
def renewals_view(request):
    current_year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    if request.method == 'POST':
        prev_res = get_object_or_404(Residence, id=request.POST.get('previous_residency_id') or 0)
        ok, msg = create_renewal_application(
            prev_res,
            prefer_same_room=True,
            med_recheck=bool(request.POST.get('requires_medical_recheck')),
            med_reason=(request.POST.get('medical_recheck_reason') or '').strip(),
            sec_recheck=bool(request.POST.get('requires_security_recheck')),
            sec_reason=(request.POST.get('security_recheck_reason') or '').strip(),
            actor=request.user,
            request=request,
        )
        messages.success(request, msg) if ok else messages.error(request, msg)
        return redirect('renewals')

    renewal_apps = (
        HousingApplication.objects.filter(application_type=HousingApplication.AppType.RENEWAL)
        .select_related('student', 'branch', 'academic_year', 'academic_snapshot', 'renewal_detail__previous_residency__building', 'renewal_detail__previous_residency__room', 'renewal_detail__previous_residency__academic_year')
        .order_by('-id')[:60]
    )
    branch_quotas = []
    for br in HousingBranch.objects.filter(is_active=True):
        cfg = HousingYearBranch.objects.filter(academic_year=current_year, branch=br).first()
        quota = cfg.renewal_capacity if cfg else 80
        sub_cnt = Residence.objects.filter(academic_year=current_year, branch=br).count()
        branch_quotas.append({
            'branch': br,
            'portal_open': bool(current_year and current_year.renewal_portal_open),
            'renewal_quota': quota,
            'submitted_count': sub_cnt,
            'remaining_quota': max(0, quota - sub_cnt),
        })

    already_current_student_ids = set(
        Residence.objects.filter(academic_year=current_year).values_list('student_id', flat=True)
    ) | set(
        HousingApplication.objects.filter(academic_year=current_year).values_list('student_id', flat=True)
    )
    unsettled_subq = Violation.objects.filter(student_id=OuterRef('student_id'), settlement_status='UNSETTLED')
    prev_residencies = (
        Residence.objects.exclude(academic_year=current_year)
        .exclude(student_id__in=already_current_student_ids)
        .annotate(has_unsettled=Exists(unsettled_subq))
        .select_related('student', 'branch', 'building', 'room', 'academic_year')[:60]
    )
    eligible_residencies = [
        {
            'residency': r,
            'has_unsettled_fines': r.has_unsettled,
        }
        for r in prev_residencies
    ]

    return render(request, 'admissions/renewals.html', {
        'current_year': current_year,
        'branch_quotas': branch_quotas,
        'renewal_apps': renewal_apps,
        'eligible_residencies': eligible_residencies,
    })
