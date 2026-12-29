"""
Housing, Daily Operations, and Student Self-Service Views — 100% SQLite/PostgreSQL Backed.
"""
from decimal import Decimal
import json
import secrets
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.admissions.models import Document, HousingApplication, WaitlistEntry
from apps.admissions.selectors import PIPELINE_STEPS
from apps.admissions.services import (
    create_renewal_application,
    next_application_number,
    upload_document_file,
)
from apps.clearances.models import PaymentVoucher
from apps.clearances.services import confirm_voucher_payment
from apps.core.models import IssuedOfficialDocument, Notification
from apps.core.permissions import get_user_scope
from apps.core.services import log_audit, notify_student
from apps.governance.models import HousingBranch, HousingYear
from apps.housing.models import (
    AllocationProposal,
    Asset,
    Bed,
    Building,
    CardThemeConfig,
    CustomCardTheme,
    HousingCard,
    Residence,
)
from apps.housing.services import (
    allocate_bed_atomic,
    complete_room_checkin_atomic,
    generate_bed_proposal,
    get_theme_catalog,
)
from apps.operations.models import (
    AttendanceRecord,
    EvictionClearance,
    FineSettlement,
    GuardianSummons,
    GuestHostingRequest,
    GuestResidentApproval,
    LatePermit,
    LeaveRequest,
    LeaveType,
    StudentPersonalItem,
    TransferRequest,
    Violation,
    ViolationType,
)
from apps.operations.services import (
    approve_leave_request,
    execute_eviction_clearance_atomic,
    execute_room_transfer_atomic,
    handle_student_portal_post,
)
from apps.saar.client import fetch_saar_student
from apps.saar.models import AcademicRecord, Guardian, Student


# ===========================================================================
# 1. Housing & Bed Allocation Views
# ===========================================================================
def _bed_allocation_context(user=None):
    scoped_br, scoped_bldg = get_user_scope(user) if user else (None, None)
    approved_apps = HousingApplication.objects.filter(
        status=HousingApplication.Status.FINAL_APPROVED
    ).select_related('student', 'branch', 'academic_snapshot')
    avail_beds = Bed.objects.filter(
        status=Bed.Status.AVAILABLE,
        room__status='AVAILABLE',
    ).select_related('room__building__branch', 'room__floor')
    residencies = (
        Residence.objects.select_related('student', 'branch', 'building', 'room', 'bed')
        .prefetch_related('personal_items')
        .order_by('-id')
    )
    if scoped_bldg:
        approved_apps = approved_apps.filter(branch=scoped_br)
        avail_beds = avail_beds.filter(room__building=scoped_bldg)
        residencies = residencies.filter(building=scoped_bldg)
    elif scoped_br:
        approved_apps = approved_apps.filter(branch=scoped_br)
        avail_beds = avail_beds.filter(room__building__branch=scoped_br)
        residencies = residencies.filter(branch=scoped_br)

    approved_list = list(approved_apps[:60])
    proposals_map = {
        p.application_id: p
        for p in AllocationProposal.objects.select_related('proposed_bed__room__building').filter(application__in=approved_list)
    }
    rows = [{'app': a, 'proposal': proposals_map.get(a.id)} for a in approved_list]
    return {
        'approved_apps': approved_list,
        'available_beds': avail_beds[:100],
        'residencies': residencies[:50],
        'apps_with_proposals': rows,
        'can_allocate': True,
    }


@login_required
def bed_allocation_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'generate_proposal':
            app = get_object_or_404(HousingApplication, id=request.POST.get('application_id'))
            ok, msg = generate_bed_proposal(app, actor=request.user)
            messages.success(request, msg) if ok else messages.warning(request, msg)
        elif act == 'allocate':
            app = get_object_or_404(HousingApplication.objects.select_related('student', 'branch', 'academic_year'), id=request.POST.get('application_id'))
            bed = get_object_or_404(Bed.objects.select_related('room__building'), id=request.POST.get('bed_id'))
            ok, msg = allocate_bed_atomic(app, bed, request.POST.get('override_reason', ''), actor=request.user, request=request)
            messages.success(request, msg) if ok else messages.error(request, msg)
        elif act == 'checkin':
            res = get_object_or_404(Residence.objects.select_related('student', 'room', 'branch'), id=request.POST.get('residency_id'))
            ok, msg = complete_room_checkin_atomic(res, request.POST.get('room_condition_notes', ''), actor=request.user, request=request)
            messages.success(request, msg)
            return redirect('residencies_list')
        elif act == 'add_personal_item':
            res = get_object_or_404(Residence, id=request.POST.get('residency_id'))
            StudentPersonalItem.objects.create(
                residency=res,
                item_name=(request.POST.get('personal_item_name') or '').strip(),
                serial_or_description=(request.POST.get('personal_item_serial') or '').strip(),
                recorded_by=request.user,
            )
            messages.success(request, 'تم حفظ المتعلق الشخصي ✓')
        return redirect('bed_allocation')

    return render(request, 'operations/bed_allocation.html', _bed_allocation_context(request.user))


@login_required
def residencies_list_view(request):
    from django.db.models import Count
    from apps.admissions.services import get_replacement_candidates_for_branch
    scoped_br, scoped_bldg = get_user_scope(request.user)
    q = (request.GET.get('q') or '').strip()
    sel_status = (request.GET.get('status') or 'current').strip()
    sel_branch = str(scoped_br.id) if scoped_br else (request.GET.get('branch') or '').strip()

    qs = (
        Residence.objects.select_related('student', 'branch', 'building', 'room', 'bed', 'academic_year')
        .annotate(
            absent_days_count=Count(
                'student__attendance_records',
                filter=Q(student__attendance_records__status=AttendanceRecord.Status.ABSENT),
            )
        )
        .order_by('-absent_days_count', '-status', '-id')
    )
    if scoped_bldg:
        qs = qs.filter(building=scoped_bldg)
    elif scoped_br:
        qs = qs.filter(branch=scoped_br)
    elif sel_branch:
        qs = qs.filter(branch_id=sel_branch)

    if sel_status == 'current':
        qs = qs.filter(status__in=[Residence.Status.PENDING_CHECKIN, Residence.Status.ACTIVE])
    elif sel_status == 'absent_alert':
        qs = qs.filter(status__in=[Residence.Status.PENDING_CHECKIN, Residence.Status.ACTIVE], absent_days_count__gte=3)
    elif sel_status in {'PENDING_CHECKIN', 'ACTIVE', 'CLOSED', 'HISTORICAL'}:
        qs = qs.filter(status=sel_status)

    if q:
        qs = qs.filter(
            Q(student__full_name__icontains=q)
            | Q(student__university_id__icontains=q)
            | Q(room__room_number__icontains=q)
            | Q(building__name__icontains=q)
        )

    open_year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    branches_qs = HousingBranch.objects.filter(id=scoped_br.id) if scoped_br else HousingBranch.objects.filter(is_active=True)
    candidates_list = []
    for br in branches_qs:
        candidates_list.extend(get_replacement_candidates_for_branch(open_year, br, limit=150))

    return render(request, 'operations/residencies.html', {
        'residencies': qs,
        'total_residencies_count': qs.count(),
        'search_q': q,
        'selected_status': sel_status,
        'selected_branch': sel_branch,
        'branches': branches_qs,
        'replacement_candidates': candidates_list,
    })


@login_required
def housing_cards_view(request):
    cfg, _ = CardThemeConfig.objects.get_or_create(id=1)
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'update_global_theme':
            cfg.active_theme = request.POST.get('active_theme') or cfg.active_theme
            cfg.updated_by = request.user
            cfg.save()
            HousingCard.objects.filter(status=HousingCard.Status.ACTIVE).update(card_theme=cfg.active_theme)
            messages.success(request, f'تم اعتماد ثيم البطاقة ({cfg.active_theme}) في قاعدة البيانات ✓')
            return redirect('card_themes')
        elif act == 'import_custom_theme':
            payload_raw = (request.POST.get('json_payload') or '').strip()
            if payload_raw:
                try:
                    data = json.loads(payload_raw)
                    name = data.get('name', 'ثيم مخصص')
                    grad = data.get('gradient_css', 'linear-gradient(135deg, #1E1B4B 0%, #4338CA 100%)')
                except Exception:
                    name = 'ثيم مخصص'
                    grad = 'linear-gradient(135deg, #1E1B4B 0%, #4338CA 100%)'
            else:
                name = (request.POST.get('theme_name') or 'ثيم مخصص').strip()
                c1 = request.POST.get('color1') or '#1E1B4B'
                c2 = request.POST.get('color2') or '#312E81'
                c3 = request.POST.get('color3') or '#4338CA'
                grad = f'linear-gradient(135deg, {c1} 0%, {c2} 50%, {c3} 100%)'
            code = f'CUSTOM_{secrets.token_hex(2).upper()}'
            CustomCardTheme.objects.create(
                code=code,
                name=name,
                subtitle=(request.POST.get('theme_subtitle') or 'ثيم مخصص').strip(),
                gradient_css=grad,
                created_by=request.user,
            )
            cfg.active_theme = code
            cfg.save(update_fields=['active_theme'])
            messages.success(request, f'تم حفظ واعتماد الثيم المخصص ({name}) ✓')
            return redirect('card_themes')
        elif request.POST.get('card_id'):
            card = get_object_or_404(HousingCard.objects.select_related('residency__student', 'residency__academic_year'), id=request.POST['card_id'])
            if act == 'reprint':
                card.print_count += 1
                card.save(update_fields=['print_count'])
                messages.success(request, f'تم توثيق إعادة الطباعة للبطاقة ({card.card_number}) ✓')
            elif act in {'reissue_lost', 'reissue_damaged'}:
                card.status = HousingCard.Status.LOST if act == 'reissue_lost' else HousingCard.Status.DAMAGED
                card.cancellation_reason = request.POST.get('reason', 'إصدار بدل فاقد')
                card.cancelled_at = timezone.now()
                card.save()
                new_no = f'CARD-{card.residency.academic_year.name[:4]}-{card.residency.id:04d}-R{card.residency.cards.count()}'
                HousingCard.objects.create(
                    residency=card.residency,
                    card_number=new_no,
                    issue_type='REPLACEMENT',
                    card_theme=cfg.active_theme,
                    student_barcode=card.residency.student.university_id,
                    issued_by=request.user,
                )
                messages.success(request, f'تم إلغاء البطاقة السابقة وإصدار البطاقة البديلة ({new_no}) ✓')
        return redirect('housing_cards')

    scoped_br, scoped_bldg = get_user_scope(request.user)
    cards_qs = HousingCard.objects.select_related('residency__student', 'residency__branch', 'residency__building', 'residency__room').order_by('-id')
    if scoped_bldg:
        cards_qs = cards_qs.filter(residency__building=scoped_bldg)
    elif scoped_br:
        cards_qs = cards_qs.filter(residency__branch=scoped_br)
    cards = cards_qs[:80]
    return render(request, 'operations/housing_cards.html', {
        'cards': cards,
        'theme_config': cfg,
        'theme_catalog': get_theme_catalog(),
    })


@login_required
def card_themes_view(request):
    cfg, _ = CardThemeConfig.objects.get_or_create(id=1)
    return render(request, 'operations/card_themes.html', {
        'theme_config': cfg,
        'theme_catalog': get_theme_catalog(),
    })


@login_required
def print_housing_card_view(request, card_id: int):
    card = get_object_or_404(
        HousingCard.objects.select_related(
            'residency__student', 'residency__branch', 'residency__building', 'residency__room', 'residency__bed', 'residency__academic_year'
        ),
        id=card_id,
    )
    cfg, _ = CardThemeConfig.objects.get_or_create(id=1)
    catalog = get_theme_catalog()
    theme = next((t for t in catalog if t['code'] == card.card_theme), catalog[0])
    return render(request, 'operations/print_card.html', {
        'card': card,
        'residency': card.residency,
        'student': card.residency.student,
        'theme': theme,
        'theme_config': cfg,
    })


# ===========================================================================
# 2. Daily Field Operations Views
# ===========================================================================
@login_required
def attendance_log_view(request):
    sel_date = request.GET.get('date') or timezone.localdate().strftime('%Y-%m-%d')
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'generate_sheet':
            bldg = Building.objects.filter(id=request.POST.get('building_id') or 0).first() or Building.objects.first()
            if bldg:
                for res in Residence.objects.filter(building=bldg, status=Residence.Status.ACTIVE).select_related('student'):
                    on_lv = res.leaves.filter(status=LeaveRequest.Status.APPROVED, start_date__lte=sel_date, end_date__gte=sel_date).exists()
                    AttendanceRecord.objects.get_or_create(
                        residency=res,
                        date=sel_date,
                        defaults={
                            'student': res.student,
                            'building': bldg,
                            'status': AttendanceRecord.Status.ON_LEAVE if on_lv else AttendanceRecord.Status.PRESENT,
                            'supervisor': request.user,
                        },
                    )
                messages.success(request, f'تم توليد وتحديث كشف التحضير لمبنى ({bldg.name}) ✓')
        elif act == 'update_status' and request.POST.get('record_id'):
            rec = get_object_or_404(AttendanceRecord, id=request.POST['record_id'])
            rec.status = request.POST.get('status') or rec.status
            rec.notes = (request.POST.get('notes') or rec.notes).strip()
            rec.supervisor = request.user
            rec.save()
            messages.success(request, 'تم تحديث حالة التحضير في قاعدة البيانات ✓')
        return redirect('attendance_log')

    scoped_br, scoped_bldg = get_user_scope(request.user)
    base_qs = AttendanceRecord.objects.select_related('student', 'building', 'residency__room').all()
    bldgs_qs = Building.objects.all()
    if scoped_bldg:
        base_qs = base_qs.filter(building=scoped_bldg)
        bldgs_qs = bldgs_qs.filter(id=scoped_bldg.id)
    elif scoped_br:
        base_qs = base_qs.filter(building__branch=scoped_br)
        bldgs_qs = bldgs_qs.filter(branch=scoped_br)
    return render(request, 'operations/attendance.html', {
        'records': base_qs[:60],
        'buildings': bldgs_qs,
        'status_choices': AttendanceRecord.Status.choices,
        'present_count': base_qs.filter(status=AttendanceRecord.Status.PRESENT).count(),
        'absent_count': base_qs.filter(status=AttendanceRecord.Status.ABSENT).count(),
        'on_leave_count': base_qs.filter(status=AttendanceRecord.Status.ON_LEAVE).count(),
        'late_permitted_count': base_qs.filter(status=AttendanceRecord.Status.LATE_PERMITTED).count(),
        'today': timezone.localdate(),
    })


@login_required
def leaves_management_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'create_leave':
            res = get_object_or_404(Residence.objects.select_related('student', 'branch'), id=request.POST.get('residency_id'))
            lt = LeaveType.objects.filter(id=request.POST.get('leave_type_id') or 0).first()
            LeaveRequest.objects.create(
                residency=res,
                student=res.student,
                branch=res.branch,
                leave_type_ref=lt,
                leave_type=lt.name if lt else 'إجازة سكنية',
                start_date=request.POST.get('start_date') or timezone.localdate(),
                end_date=request.POST.get('end_date') or timezone.localdate(),
                destination=(request.POST.get('destination') or '').strip(),
                emergency_contact_phone=(request.POST.get('emergency_contact_phone') or '').strip(),
                reason=(request.POST.get('reason') or '').strip(),
            )
            messages.success(request, 'تم تسجيل طلب الإجازة في قاعدة البيانات ✓')
        elif request.POST.get('leave_id'):
            lv = get_object_or_404(LeaveRequest.objects.select_related('student', 'branch'), id=request.POST['leave_id'])
            if act == 'approve':
                ok, msg = approve_leave_request(
                    lv,
                    guardian_verified=(request.POST.get('guardian_verified') == '1'),
                    note=(request.POST.get('guardian_verification_note') or '').strip(),
                    actor=request.user,
                    request=request,
                )
                messages.success(request, msg) if ok else messages.error(request, msg)
            elif act == 'reject':
                lv.status = LeaveRequest.Status.REJECTED
                lv.reject_reason = (request.POST.get('reject_reason') or '').strip()
                lv.approved_by = request.user
                lv.save()
                messages.warning(request, 'تم رفض طلب الإجازة وتوثيق السبب ✓')
            elif act == 'extend' and request.POST.get('new_end_date'):
                lv.end_date = request.POST['new_end_date']
                lv.status = LeaveRequest.Status.EXTENDED
                lv.save(update_fields=['end_date', 'status'])
                messages.success(request, 'تم تمديد الإجازة ✓')
            elif act == 'cut':
                lv.actual_return_date = timezone.localdate()
                lv.status = LeaveRequest.Status.CUT_SHORT
                lv.save(update_fields=['actual_return_date', 'status'])
                messages.info(request, 'تم توثيق العودة المبكرة وقطع الإجازة ✓')
        return redirect('leaves_management')

    scoped_br, scoped_bldg = get_user_scope(request.user)
    leaves_qs = LeaveRequest.objects.select_related('student', 'branch', 'leave_type_ref', 'residency__building', 'residency__room', 'approved_by')
    act_res_qs = Residence.objects.filter(status=Residence.Status.ACTIVE).select_related('student', 'building', 'room')
    if scoped_bldg:
        leaves_qs = leaves_qs.filter(residency__building=scoped_bldg)
        act_res_qs = act_res_qs.filter(building=scoped_bldg)
    elif scoped_br:
        leaves_qs = leaves_qs.filter(branch=scoped_br)
        act_res_qs = act_res_qs.filter(branch=scoped_br)
    return render(request, 'operations/leaves_management.html', {
        'leaves': leaves_qs[:80],
        'active_residencies': act_res_qs[:100],
        'leave_types': LeaveType.objects.filter(is_active=True),
        'today': timezone.localdate(),
    })


@login_required
def late_permits_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'create':
            res = get_object_or_404(Residence.objects.select_related('student', 'branch', 'building'), id=request.POST.get('residency_id'))
            LatePermit.objects.create(
                residency=res,
                student=res.student,
                branch=res.branch,
                building=res.building,
                permit_date=request.POST.get('permit_date') or timezone.localdate(),
                expected_return_time=(request.POST.get('expected_return_time') or '23:00').strip(),
                reason=(request.POST.get('reason') or '').strip(),
                qr_token=f'GATE-{secrets.token_hex(3).upper()}',
                status=LatePermit.Status.APPROVED,
                approved_by=request.user,
            )
            messages.success(request, 'تم إصدار تصريح الدخول المتأخر وتوليد رمز البوابة ✓')
        elif request.POST.get('permit_id'):
            pm = get_object_or_404(LatePermit, id=request.POST['permit_id'])
            if act == 'approve':
                pm.status = LatePermit.Status.APPROVED
                pm.approved_by = request.user
            elif act == 'reject':
                pm.status = LatePermit.Status.REJECTED
                pm.reject_reason = request.POST.get('reject_reason', '')
            elif act == 'verify_gate':
                pm.status = LatePermit.Status.USED
                pm.verified_at_gate_by = request.user
                pm.used_at = timezone.now()
            pm.save()
            messages.success(request, 'تم تحديث حالة التصريح في قاعدة البيانات ✓')
        return redirect('late_permits')

    scoped_br, scoped_bldg = get_user_scope(request.user)
    permits_qs = LatePermit.objects.select_related('student', 'building', 'residency__room', 'approved_by')
    act_res_qs = Residence.objects.filter(status=Residence.Status.ACTIVE).select_related('student', 'building', 'room')
    if scoped_bldg:
        permits_qs = permits_qs.filter(building=scoped_bldg)
        act_res_qs = act_res_qs.filter(building=scoped_bldg)
    elif scoped_br:
        permits_qs = permits_qs.filter(branch=scoped_br)
        act_res_qs = act_res_qs.filter(branch=scoped_br)
    return render(request, 'operations/late_permits.html', {
        'permits': permits_qs[:80],
        'active_residencies': act_res_qs[:100],
        'today': timezone.localdate(),
    })


@login_required
def room_transfers_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'create_transfer':
            res = get_object_or_404(Residence.objects.select_related('building', 'room', 'bed'), id=request.POST.get('residency_id'))
            t_bed = get_object_or_404(Bed.objects.select_related('room__building'), id=request.POST.get('target_bed_id'))
            tr = TransferRequest.objects.create(
                residency=res,
                source_building=res.building,
                source_room=res.room,
                source_bed=res.bed,
                target_building=t_bed.room.building,
                target_room=t_bed.room,
                target_bed=t_bed,
                reason=(request.POST.get('reason') or 'مناقلة إدارية').strip(),
                requested_by=request.user,
            )
            ok, msg = execute_room_transfer_atomic(tr, actor=request.user, request=request)
            messages.success(request, msg) if ok else messages.error(request, msg)
        elif request.POST.get('transfer_id'):
            tr = get_object_or_404(TransferRequest.objects.select_related('residency__student', 'residency__bed', 'target_bed__room__building'), id=request.POST['transfer_id'])
            if act == 'approve':
                ok, msg = execute_room_transfer_atomic(tr, actor=request.user, request=request)
                messages.success(request, msg) if ok else messages.error(request, msg)
            elif act == 'reject':
                tr.status = TransferRequest.Status.REJECTED
                tr.reject_reason = request.POST.get('reject_reason', '')
                tr.save(update_fields=['status', 'reject_reason'])
                messages.warning(request, 'تم رفض طلب المناقلة.')
        return redirect('room_transfers')

    scoped_br, scoped_bldg = get_user_scope(request.user)
    tr_qs = TransferRequest.objects.select_related(
        'residency__student', 'source_building', 'source_room', 'source_bed', 'target_building', 'target_room', 'target_bed'
    )
    act_res_qs = Residence.objects.filter(status=Residence.Status.ACTIVE).select_related('student', 'building', 'room', 'bed')
    avail_qs = Bed.objects.filter(status=Bed.Status.AVAILABLE).select_related('room__building')
    if scoped_br:
        tr_qs = tr_qs.filter(residency__branch=scoped_br)
        act_res_qs = act_res_qs.filter(branch=scoped_br)
        avail_qs = avail_qs.filter(room__building__branch=scoped_br)
    return render(request, 'operations/room_transfers.html', {
        'transfers': tr_qs[:60],
        'active_residencies': act_res_qs[:100],
        'available_beds': avail_qs[:100],
    })


@login_required
def eviction_clearances_view(request):
    if request.method == 'POST':
        res = get_object_or_404(Residence.objects.select_related('student', 'bed', 'branch'), id=request.POST.get('residency_id'))
        ok, msg = execute_eviction_clearance_atomic(
            res,
            eviction_type=request.POST.get('eviction_type') or EvictionClearance.EvictionType.END_OF_YEAR,
            keys_returned=bool(request.POST.get('keys_returned')),
            custody_intact=bool(request.POST.get('custody_intact')),
            notes=(request.POST.get('inspection_notes') or '').strip(),
            has_exception=bool(request.POST.get('has_exception')),
            exception_reason=(request.POST.get('exception_reason') or '').strip(),
            actor=request.user,
            request=request,
        )
        messages.success(request, msg) if ok else messages.error(request, msg)
        return redirect('eviction_clearances')

    scoped_br, scoped_bldg = get_user_scope(request.user)
    clr_qs = EvictionClearance.objects.select_related('residency__student', 'residency__building', 'residency__room', 'inspector')
    act_res_qs = Residence.objects.filter(status=Residence.Status.ACTIVE).select_related('student', 'building', 'room', 'bed')
    if scoped_bldg:
        clr_qs = clr_qs.filter(residency__building=scoped_bldg)
        act_res_qs = act_res_qs.filter(building=scoped_bldg)
    elif scoped_br:
        clr_qs = clr_qs.filter(residency__branch=scoped_br)
        act_res_qs = act_res_qs.filter(branch=scoped_br)
    return render(request, 'operations/eviction_clearances.html', {
        'clearances': clr_qs[:60],
        'active_residencies': act_res_qs[:100],
        'eviction_types': EvictionClearance.EvictionType.choices,
    })


@login_required
def guardian_contacts_view(request):
    if request.method == 'POST':
        res = get_object_or_404(Residence.objects.select_related('student', 'branch'), id=request.POST.get('residency_id'))
        GuardianSummons.objects.create(
            residency=res,
            student=res.student,
            branch=res.branch,
            guardian_name=(request.POST.get('guardian_name') or '').strip(),
            guardian_phone=(request.POST.get('guardian_phone') or '').strip(),
            reason=request.POST.get('reason') or GuardianSummons.Reason.DISCIPLINARY,
            summons_date=request.POST.get('summons_date') or None,
            summary=(request.POST.get('summary') or '').strip(),
            logged_by=request.user,
        )
        log_audit(request.user, 'توثيق استدعاء / تواصل ولي أمر', res.student.full_name, 'GuardianSummons', res.id, branch=res.branch, request=request)
        messages.success(request, 'تم توثيق استدعاء / تواصل ولي الأمر في قاعدة البيانات ✓')
        return redirect('guardian_contacts')

    scoped_br, scoped_bldg = get_user_scope(request.user)
    logs_qs = GuardianSummons.objects.select_related('student', 'branch', 'logged_by')
    act_res_qs = Residence.objects.filter(status=Residence.Status.ACTIVE).select_related('student', 'branch', 'building')
    if scoped_br:
        logs_qs = logs_qs.filter(branch=scoped_br)
        act_res_qs = act_res_qs.filter(branch=scoped_br)
    return render(request, 'operations/guardian_contacts.html', {
        'logs': logs_qs[:60],
        'active_residencies': act_res_qs[:100],
        'reason_choices': GuardianSummons.Reason.choices,
    })


def _violations_custody_context(user=None):
    scoped_br, scoped_bldg = get_user_scope(user) if user else (None, None)
    v_qs = Violation.objects.select_related('student', 'building', 'branch').prefetch_related('settlements')
    a_qs = Asset.objects.select_related('building', 'room', 'student')
    r_qs = Residence.objects.filter(status=Residence.Status.ACTIVE).select_related('student', 'building', 'room', 'branch')
    if scoped_bldg:
        v_qs = v_qs.filter(building=scoped_bldg)
        a_qs = a_qs.filter(building=scoped_bldg)
        r_qs = r_qs.filter(building=scoped_bldg)
    elif scoped_br:
        v_qs = v_qs.filter(branch=scoped_br)
        a_qs = a_qs.filter(building__branch=scoped_br)
        r_qs = r_qs.filter(branch=scoped_br)
    return {
        'violations': v_qs[:80],
        'custody_items': a_qs[:80],
        'active_residencies': r_qs[:100],
        'violation_types': ViolationType.objects.filter(is_active=True),
        'severity_choices': ViolationType.Severity.choices,
        'can_approve_violation': True,
        'can_manage_violation_pricing': True,
    }


def _handle_violations_custody_post(request):
    act = request.POST.get('action', '')
    if act == 'create_violation':
        res = get_object_or_404(Residence.objects.select_related('student', 'branch', 'building'), id=request.POST.get('residency_id'))
        vt = ViolationType.objects.filter(id=request.POST.get('violation_type_ref_id') or 0).first()
        fine = Decimal(str(request.POST.get('fine_amount') or (vt.default_fine_amount if vt else 0)))
        Violation.objects.create(
            residency=res,
            student=res.student,
            branch=res.branch,
            building=res.building,
            violation_type_ref=vt,
            violation_type=(request.POST.get('violation_type') or (vt.name if vt else 'مخالفة سكنية')).strip(),
            severity=request.POST.get('severity') or (vt.severity if vt else ViolationType.Severity.MEDIUM),
            description=(request.POST.get('description') or 'مخالفة مسجلة').strip(),
            fine_amount=fine,
            settlement_status=Violation.SettlementStatus.NO_FINE if fine <= 0 else Violation.SettlementStatus.UNSETTLED,
            reported_by=request.user,
        )
        messages.success(request, 'تم تسجيل المخالفة في قاعدة البيانات ✓')
    elif act == 'approve_violation':
        v = get_object_or_404(Violation, id=request.POST.get('violation_id'))
        v.workflow_status = Violation.WorkflowStatus.APPROVED
        v.approved_by = request.user
        v.save(update_fields=['workflow_status', 'approved_by'])
        messages.success(request, 'تم اعتماد المخالفة ✓')
    elif act == 'settle':
        v = get_object_or_404(Violation, id=request.POST.get('violation_id'))
        FineSettlement.objects.create(
            violation=v,
            amount_settled=v.fine_amount,
            settlement_method=request.POST.get('settlement_method') or FineSettlement.Method.RECEIPT,
            reference_number=(request.POST.get('reference_number') or f'REC-{v.id:04d}').strip(),
            notes=(request.POST.get('settlement_notes') or '').strip(),
            settled_by=request.user,
        )
        v.settlement_status = Violation.SettlementStatus.SETTLED
        v.settled_by = request.user
        v.settled_at = timezone.now()
        v.save(update_fields=['settlement_status', 'settled_by', 'settled_at'])
        messages.success(request, 'تمت تسوية الغرامة وحفظ السند في قاعدة البيانات ✓')
    elif act == 'add_violation_type':
        code = f'VT_{secrets.token_hex(2).upper()}'
        ViolationType.objects.create(
            code=code,
            name=(request.POST.get('name') or 'مخالفة جديدة').strip(),
            severity=request.POST.get('severity') or ViolationType.Severity.MEDIUM,
            default_fine_amount=Decimal(str(request.POST.get('default_fine_amount') or '2000')),
        )
        messages.success(request, 'تمت إضافة بند المخالفة للائحة ✓')
    elif act == 'create_custody':
        res = get_object_or_404(Residence.objects.select_related('student', 'building', 'room'), id=request.POST.get('residency_id'))
        code = (request.POST.get('item_code') or f'AST-{secrets.token_hex(2).upper()}').strip()
        if Asset.objects.filter(item_code=code).exists():
            code = f'{code}-{secrets.token_hex(1).upper()}'
        Asset.objects.create(
            building=res.building,
            room=res.room,
            student=res.student,
            residency=res,
            item_name=(request.POST.get('item_name') or 'عهدة غرفة').strip(),
            item_code=code,
            category=(request.POST.get('category') or 'أثاث غرفة').strip(),
            condition=(request.POST.get('condition') or 'جيدة').strip(),
            status=Asset.Status.ASSIGNED_STUDENT,
        )
        messages.success(request, 'تم إسناد العهدة وحفظها في قاعدة البيانات ✓')
    elif act == 'return_custody':
        ast = get_object_or_404(Asset, id=request.POST.get('custody_id'))
        ast.status = Asset.Status.IN_STORE
        ast.returned_at = timezone.now()
        ast.save(update_fields=['status', 'returned_at'])
        messages.success(request, f'تم استرداد العهدة ({ast.item_name}) وتوثيق جردها ✓')


@login_required
def violations_fines_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        _handle_violations_custody_post(request)
        if act in {'create_custody', 'return_custody'}:
            return redirect('custody_assets')
        return redirect('violations_fines')
    return render(request, 'operations/violations_fines.html', _violations_custody_context(request.user))


@login_required
def custody_assets_view(request):
    if request.method == 'POST':
        _handle_violations_custody_post(request)
        return redirect('custody_assets')
    return render(request, 'operations/custody_assets.html', _violations_custody_context(request.user))


@login_required
def guest_hosting_view(request):
    year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'create_hosting':
            res = get_object_or_404(Residence.objects.select_related('branch', 'room'), id=request.POST.get('host_residency_id'))
            GuestHostingRequest.objects.create(
                academic_year=year,
                branch=res.branch,
                host_residency=res,
                room=res.room,
                guest_full_name=(request.POST.get('guest_full_name') or '').strip(),
                guest_university_id=(request.POST.get('guest_university_id') or '').strip(),
                guest_phone=(request.POST.get('guest_phone') or '').strip(),
                justification=(request.POST.get('justification') or '').strip(),
            )
            messages.success(request, 'تم تسجيل طلب الاستضافة ✓')
        elif request.POST.get('hosting_id'):
            hr = get_object_or_404(GuestHostingRequest, id=request.POST['hosting_id'])
            if act == 'occupant_decision':
                hr.status = GuestHostingRequest.Status.PENDING_ADMIN
            elif act == 'convert_to_application':
                hr.status = GuestHostingRequest.Status.APPROVED
                hr.reviewed_by = request.user
            hr.save()
            messages.success(request, 'تم تحديث حالة طلب الاستضافة ✓')
        return redirect('guest_hosting')

    qs = GuestHostingRequest.objects.select_related('host_residency__student', 'room__building', 'branch').all()
    return render(request, 'operations/guest_hosting.html', {
        'hosting_requests': qs,
        'pending_residents_count': qs.filter(status=GuestHostingRequest.Status.PENDING_RESIDENTS).count(),
        'pending_admin_count': qs.filter(status=GuestHostingRequest.Status.PENDING_ADMIN).count(),
        'converted_count': qs.filter(status=GuestHostingRequest.Status.APPROVED).count(),
        'active_residencies': Residence.objects.filter(status=Residence.Status.ACTIVE).select_related('student', 'building', 'room'),
    })


@login_required
def document_generator_view(request):
    doc_type = request.GET.get('type') or 'admission'
    sel_res = Residence.objects.select_related('student', 'building', 'room', 'bed', 'academic_year', 'branch').first()
    if request.GET.get('residency_id'):
        sel_res = Residence.objects.filter(id=request.GET['residency_id']).select_related('student', 'building', 'room', 'bed', 'academic_year', 'branch').first() or sel_res

    if request.method == 'POST' and sel_res:
        ref = f'SU-DOC-{timezone.localdate().year}-{IssuedOfficialDocument.objects.count() + 101:04d}'
        IssuedOfficialDocument.objects.create(
            reference_number=ref,
            doc_category=request.POST.get('doc_category') or doc_type,
            student=sel_res.student,
            residency=sel_res,
            issued_by=request.user,
        )
        messages.success(request, f'تم إصدار وتوثيق الإفادة الرسمية برقم مرجعي ({ref}) ✓')
        return redirect('document_generator')

    return render(request, 'operations/document_generator.html', {
        'doc_type': doc_type,
        'selected_residency': sel_res,
        'residencies': Residence.objects.select_related('student', 'building', 'room').all(),
        'recent_issued_docs': IssuedOfficialDocument.objects.select_related('student', 'issued_by').all()[:20],
        'today': timezone.localdate(),
    })


# ===========================================================================
# 3. Student Self-Service Portal Views
# ===========================================================================
@login_required
def student_dashboard_view(request):
    student = Student.objects.filter(user=request.user).first()
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'mark_all_notifs_read' and student:
            Notification.objects.filter(student=student, is_read=False).update(is_read=True, read_at=timezone.now())
        elif act == 'mark_notif_read':
            Notification.objects.filter(id=request.POST.get('notification_id') or 0).update(is_read=True, read_at=timezone.now())
        elif act == 'withdraw_application' and student:
            app = student.applications.order_by('-id').first()
            if app and app.status not in {HousingApplication.Status.BED_ALLOCATED, HousingApplication.Status.WITHDRAWN}:
                app.status = HousingApplication.Status.WITHDRAWN
                app.rejection_reason = 'تم الانسحاب بناءً على رغبة الطالب.'
                app.save(update_fields=['status', 'rejection_reason'])
                messages.info(request, 'تم تسجيل انسحابك من طلب التسكين.')
        elif act in {'confirm_waitlist_seat', 'decline_waitlist_seat'} and student:
            wl = WaitlistEntry.objects.filter(application__student=student, is_active=True).first()
            if wl:
                if act == 'confirm_waitlist_seat':
                    wl.status = WaitlistEntry.Status.CONFIRMED
                    wl.responded_at = timezone.now()
                    wl.save()
                    wl.application.merit_approved = True
                    wl.application.status = HousingApplication.Status.MERIT_APPROVED
                    wl.application.save(update_fields=['merit_approved', 'status'])
                    messages.success(request, 'تم تأكيد رغبتك بالمقعد الشاغر وتحويل ملفك للفحص الطبي ✓')
                else:
                    wl.status = WaitlistEntry.Status.DISPLACED
                    wl.is_active = False
                    wl.save()
                    messages.info(request, 'تم تسجيل اعتذارك وترشيح الطالب التالي.')
        return redirect('student_portal_dashboard')

    return render(request, 'student/dashboard.html', {'pipeline_steps': PIPELINE_STEPS})


@login_required
def student_apply_view(request):
    student = Student.objects.filter(user=request.user).select_related('eligible_branch').first()
    year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first()
    if request.method == 'POST' and student and year:
        act = request.POST.get('action', 'submit_freshmen')
        if act == 'submit_renewal':
            prev_res = Residence.objects.filter(student=student).exclude(academic_year=year).order_by('-id').first()
            if prev_res:
                ok, msg = create_renewal_application(prev_res, prefer_same_room=bool(request.POST.get('prefer_same_room')), actor=request.user, request=request)
                messages.success(request, msg) if ok else messages.error(request, msg)
                return redirect('student_portal_dashboard')
        elif not HousingApplication.objects.filter(student=student, academic_year=year).exclude(status=HousingApplication.Status.WITHDRAWN).exists():
            from apps.admissions.models import AdmissionResult, ApplicationStatusHistory
            from apps.admissions.services import evaluate_automatic_eligibility
            has_local_rel = str(request.POST.get('has_local_first_degree_relative') or '').strip().lower() in {'1', 'true', 'yes', 'on'}
            student.phone = (request.POST.get('phone') or student.phone).strip()
            student.governorate = (request.POST.get('governorate') or student.governorate).strip()
            student.permanent_address = (request.POST.get('address') or student.permanent_address).strip()
            student.blood_type = (request.POST.get('blood_type') or student.blood_type).strip()
            student.has_local_first_degree_relative = has_local_rel
            student.local_relative_details = (request.POST.get('local_relative_details') or '').strip() if has_local_rel else ''
            student.save()
            Guardian.objects.update_or_create(
                student=student,
                role_type=Guardian.RoleType.GUARDIAN,
                defaults={
                    'full_name': (request.POST.get('guardian_name') or 'ولي الأمر').strip(),
                    'relationship': (request.POST.get('guardian_relationship') or 'أب').strip(),
                    'phone': (request.POST.get('guardian_phone') or '').strip(),
                },
            )
            saar = fetch_saar_student(student.university_id) or {}
            acad = student.academic_records.first() or AcademicRecord.objects.create(
                student=student,
                academic_year=year,
                college=saar.get('college', 'كلية الحاسوب وتكنولوجيا المعلومات'),
                major=saar.get('major', 'علوم الحاسوب'),
                gpa=Decimal(str(saar.get('gpa', 85))),
            )
            app = HousingApplication.objects.create(
                application_number=next_application_number(year),
                application_type=HousingApplication.AppType.FRESHMAN,
                academic_year=year,
                branch=student.eligible_branch or HousingBranch.objects.first(),
                student=student,
                academic_snapshot=acad,
                submitted_by=request.user,
            )
            for code, title in [
                ('ID_FRONT', 'البطاقة الشخصية — الوجه الأمامي'),
                ('ID_BACK', 'البطاقة الشخصية — الوجه الخلفي'),
                ('ID_SELFIE', 'صورة سيلفي مع البطاقة'),
            ]:
                Document.objects.create(application=app, doc_type=code, title=title, status=Document.Status.PENDING)

            elig_reasons = evaluate_automatic_eligibility(app)
            if elig_reasons:
                app.status = HousingApplication.Status.INELIGIBLE
                app.merit_approved = False
                app.rejection_reason = 'رفض آلي لعدم استيفاء شروط الأهلية للسكن الجامعي: ' + '؛ '.join(elig_reasons) + '. يحق لك تقديم تظلم رسمي خلال 5 أيام.'
                app.save(update_fields=['status', 'merit_approved', 'rejection_reason'])
                AdmissionResult.objects.update_or_create(
                    application=app,
                    defaults={'is_eligible': False, 'rank_position': 9999, 'total_score': Decimal('0.00'), 'outcome': 'INELIGIBLE'},
                )
                ApplicationStatusHistory.objects.create(
                    application=app,
                    from_status=HousingApplication.Status.SUBMITTED,
                    to_status=HousingApplication.Status.INELIGIBLE,
                    actor_role='محرك الأهلية الآلي',
                    reason=app.rejection_reason,
                )
                messages.warning(request, app.rejection_reason)
            else:
                messages.success(request, f'تم تقديم طلب التسكين ({app.application_number}) بنجاح ✓')
            return redirect('student_portal_dashboard')

    return render(request, 'student/apply.html')


@login_required
def student_clearance_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'upload_document':
            doc = get_object_or_404(Document, id=request.POST.get('doc_id') or 0)
            ok, msg = upload_document_file(doc, request.FILES.get('document_file'), actor=request.user, request=request)
            messages.success(request, msg) if ok else messages.error(request, msg)
        elif act == 'upload_residence_cert':
            student = Student.objects.filter(user=request.user).first()
            app = HousingApplication.objects.filter(student=student).order_by('-id').first() if student else None
            if app and request.FILES.get('document_file'):
                doc, _ = Document.objects.get_or_create(
                    application=app,
                    doc_type='RESIDENCE_CERT',
                    defaults={
                        'title': 'إفادة السكن الحالي المعتمدة (من عاقل الحارة / المجلس المحلي)',
                        'status': Document.Status.PENDING,
                    },
                )
                ok, msg = upload_document_file(doc, request.FILES.get('document_file'), actor=request.user, request=request)
                messages.success(request, 'تم إرفاق إفادة السكن الحالي بنجاح وهي قيد المراجعة والاعتماد ✓') if ok else messages.error(request, msg)
            else:
                messages.error(request, 'يرجى اختيار ملف إفادة السكن الحالي.')
            if request.POST.get('next') == 'dashboard':
                return redirect('student_portal_dashboard')
        return redirect('student_portal_clearance')
    return render(request, 'student/clearance.html')


def make_student_task_view(template_name: str):
    @login_required
    def _view(request):
        if request.method == 'POST':
            act = request.POST.get('action', '')
            if act in {'pay_and_sync_voucher', 'sync_voucher'}:
                v = get_object_or_404(PaymentVoucher, id=request.POST.get('hafitha_id') or 0)
                ok, msg = confirm_voucher_payment(v, channel='سداد إلكتروني عبر تطبيق الطالب ومزامنة سار', actor=request.user, request=request)
                messages.success(request, msg) if ok else messages.error(request, msg)
            elif act == 'upload_exception_receipt' and request.FILES.get('receipt_file'):
                v = get_object_or_404(PaymentVoucher, id=request.POST.get('hafitha_id') or 0)
                v.exception_receipt = request.FILES['receipt_file']
                v.exception_receipt_notes = (request.POST.get('exception_receipt_notes') or '').strip()
                v.save()
                confirm_voucher_payment(v, channel='إيصال سداد مرفق من الطالب', actor=request.user, request=request)
                messages.success(request, 'تم رفع إيصال السداد وتأكيد الحافظة ✓')
            else:
                ok, msg = handle_student_portal_post(request.user, act, request.POST, request.FILES, request=request)
                messages.success(request, msg) if ok else messages.error(request, msg)
            return redirect(request.path)
        return render(request, template_name)
    return _view
