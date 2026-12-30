"""
Governance & Facilities Views — 100% SQLite/PostgreSQL Database Queries & Mutations.
"""
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.core.models import SystemConfiguration
from apps.core.permissions import get_user_scope
from apps.core.services import log_audit
from apps.governance.models import (
    AdmissionPolicy,
    Announcement,
    ApplicationPeriod,
    CollegeScoringRule,
    EligibilityPolicy,
    GovernorateScoringRule,
    HousingBranch,
    HousingYear,
    HousingYearBranch,
    MeritBonusCriterion,
)
from apps.housing.models import Bed, Building, Floor, Room


def _build_branches_context():
    current_year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    branch_cards = []
    for b in HousingBranch.objects.all():
        bldgs_cnt = b.buildings.count()
        total_b = Bed.objects.filter(room__building__branch=b).count()
        avail_b = Bed.objects.filter(room__building__branch=b, status=Bed.Status.AVAILABLE).count()
        branch_cards.append({
            'branch': b,
            'buildings_count': bldgs_cnt,
            'total_beds': total_b,
            'available_beds': avail_b,
        })
    return {
        'branch_cards': branch_cards,
        'branches': HousingBranch.objects.all(),
        'academic_years': HousingYear.objects.all(),
        'current_year': current_year,
        'eligibility_policies': EligibilityPolicy.objects.select_related('branch', 'academic_year').all(),
        'can_manage': True,
    }


def _handle_branches_eligibility_post(request):
    act = request.POST.get('action', '')
    if act == 'update_branch':
        b = get_object_or_404(HousingBranch, id=request.POST.get('branch_id') or 0)
        b.name = (request.POST.get('name') or b.name).strip()
        b.capacity = int(request.POST.get('capacity') or b.capacity)
        b.location = (request.POST.get('location') or b.location).strip()
        b.save()
        log_audit(request.user, 'تحديث بيانات فرع سكني', b.name, 'HousingBranch', b.id, branch=b, request=request)
        messages.success(request, f'تم تحديث بيانات ({b.name}) في قاعدة البيانات ✓')
    elif act == 'toggle_branch_active':
        b = get_object_or_404(HousingBranch, id=request.POST.get('branch_id') or 0)
        b.is_active = not b.is_active
        b.save(update_fields=['is_active'])
        log_audit(request.user, 'تغيير حالة تفعيل فرع', b.name, 'HousingBranch', b.id, reason=request.POST.get('reason', ''), branch=b, request=request)
        messages.success(request, f'تم تحديث حالة تفعيل ({b.name}) ✓')
    elif act == 'create_eligibility_policy':
        yr = get_object_or_404(HousingYear, id=request.POST.get('academic_year_id'))
        br = get_object_or_404(HousingBranch, id=request.POST.get('branch_id'))
        ver = EligibilityPolicy.objects.filter(academic_year=yr, branch=br).count() + 1
        EligibilityPolicy.objects.create(
            academic_year=yr,
            branch=br,
            version=ver,
            is_frozen=bool(request.POST.get('is_frozen')),
            min_gpa=Decimal(str(request.POST.get('min_gpa') or '60')),
            excluded_governorates_csv=(request.POST.get('excluded_governorates_csv') or '').strip(),
            exclude_local_capital_residents=bool(request.POST.get('exclude_local_capital_residents')),
            require_regular_enrollment=bool(request.POST.get('require_regular_enrollment')),
            allow_parallel_system=bool(request.POST.get('allow_parallel_system')),
            created_by=request.user,
        )
        messages.success(request, 'تم إنشاء سياسة الأهلية وحفظها في قاعدة البيانات ✓')
    elif act == 'update_eligibility_policy':
        pol = get_object_or_404(EligibilityPolicy, id=request.POST.get('policy_id'))
        if not pol.is_frozen:
            pol.min_gpa = Decimal(str(request.POST.get('min_gpa') or pol.min_gpa))
            pol.excluded_governorates_csv = (request.POST.get('excluded_governorates_csv') or '').strip()
            pol.exclude_local_capital_residents = bool(request.POST.get('exclude_local_capital_residents'))
            pol.require_regular_enrollment = bool(request.POST.get('require_regular_enrollment'))
            pol.allow_parallel_system = bool(request.POST.get('allow_parallel_system'))
            pol.save()
            messages.success(request, 'تم تحديث سياسة الأهلية ✓')
    elif act == 'freeze_eligibility_policy':
        pol = get_object_or_404(EligibilityPolicy, id=request.POST.get('policy_id'))
        pol.is_frozen = True
        pol.save(update_fields=['is_frozen'])
        messages.success(request, f'تم اعتماد وتجميد سياسة الأهلية (v{pol.version}) ✓')
    elif act == 'clone_eligibility_policy':
        pol = get_object_or_404(EligibilityPolicy, id=request.POST.get('policy_id'))
        EligibilityPolicy.objects.create(
            academic_year=pol.academic_year,
            branch=pol.branch,
            version=pol.version + 1,
            is_frozen=False,
            min_gpa=pol.min_gpa,
            excluded_governorates_csv=pol.excluded_governorates_csv,
            exclude_local_capital_residents=pol.exclude_local_capital_residents,
            require_regular_enrollment=pol.require_regular_enrollment,
            allow_parallel_system=pol.allow_parallel_system,
            created_by=request.user,
        )
        messages.success(request, f'تم استنساخ إصدار جديد (v{pol.version + 1}) للتعديل ✓')


@login_required
def branches_list_view(request):
    if request.method == 'POST':
        _handle_branches_eligibility_post(request)
        return redirect('branches_list')
    return render(request, 'governance/branches.html', _build_branches_context())


@login_required
def eligibility_policies_view(request):
    if request.method == 'POST':
        _handle_branches_eligibility_post(request)
        return redirect('eligibility_policies')
    return render(request, 'governance/eligibility_policies.html', _build_branches_context())


@login_required
def academic_years_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'create_year':
            name = (request.POST.get('name') or '').strip()
            if name and not HousingYear.objects.filter(name=name).exists():
                yr = HousingYear.objects.create(
                    name=name,
                    status=request.POST.get('status') or HousingYear.Status.OPEN,
                    start_date=request.POST.get('start_date') or timezone.localdate(),
                    end_date=request.POST.get('end_date') or timezone.localdate(),
                    freshmen_fee_amount=Decimal(str(request.POST.get('freshmen_fee_amount') or '15000')),
                    renewal_fee_amount=Decimal(str(request.POST.get('renewal_fee_amount') or '12000')),
                    created_by=request.user,
                )
                for br in HousingBranch.objects.filter(is_active=True):
                    HousingYearBranch.objects.get_or_create(academic_year=yr, branch=br, defaults={'total_capacity': br.capacity})
                messages.success(request, f'تم إنشاء العام السكني ({yr.name}) في قاعدة البيانات ✓')
        elif request.POST.get('year_id'):
            yr = get_object_or_404(HousingYear, id=request.POST['year_id'])
            if act == 'set_open':
                yr.status = HousingYear.Status.OPEN
            elif act == 'set_closed':
                yr.status = HousingYear.Status.CLOSED
                yr.closed_at = timezone.now()
            elif act == 'set_archived':
                yr.status = HousingYear.Status.ARCHIVED
            elif act == 'toggle_freshmen_portal':
                yr.freshmen_portal_open = not yr.freshmen_portal_open
            elif act == 'toggle_renewal_portal':
                yr.renewal_portal_open = not yr.renewal_portal_open
            elif act == 'toggle_digital_card':
                yr.digital_card_enabled = not yr.digital_card_enabled
            elif act == 'edit_year_dates':
                if request.POST.get('start_date'):
                    yr.start_date = request.POST['start_date']
                if request.POST.get('end_date'):
                    yr.end_date = request.POST['end_date']
            yr.save()
            messages.success(request, f'تم تحديث إعدادات العام السكني ({yr.name}) ✓')
        elif act == 'update_branch_config' and request.POST.get('config_id'):
            cfg = get_object_or_404(HousingYearBranch, id=request.POST['config_id'])
            cfg.freshmen_capacity = int(request.POST.get('freshmen_capacity') or cfg.freshmen_capacity)
            cfg.renewal_capacity = int(request.POST.get('renewal_capacity') or cfg.renewal_capacity)
            cfg.total_capacity = cfg.freshmen_capacity + cfg.renewal_capacity
            cfg.save()
            messages.success(request, 'تم تحديث حصص الفرع السنوية ✓')
        return redirect('academic_years')

    years = HousingYear.objects.prefetch_related('branch_configs__branch').all()
    return render(request, 'governance/academic_years.html', {
        'years': years,
        'branches': HousingBranch.objects.all(),
        'can_manage_years': True,
    })


@login_required
def application_periods_view(request):
    current_year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'create_period':
            yr = HousingYear.objects.filter(id=request.POST.get('academic_year_id')).first() or current_year
            br = HousingBranch.objects.filter(id=request.POST.get('branch_id') or 0).first()
            ApplicationPeriod.objects.create(
                academic_year=yr,
                branch=br,
                title=(request.POST.get('title') or 'فترة تقديم جديدة').strip(),
                target_audience=request.POST.get('target_audience') or ApplicationPeriod.Audience.FRESHMEN,
                start_date=request.POST.get('start_date') or timezone.localdate(),
                end_date=request.POST.get('end_date') or timezone.localdate(),
                instructions=(request.POST.get('instructions') or '').strip(),
                created_by=request.user,
            )
            messages.success(request, 'تم إنشاء فترة التقديم وحفظها في قاعدة البيانات ✓')
        elif request.POST.get('period_id'):
            p = get_object_or_404(ApplicationPeriod, id=request.POST['period_id'])
            if act == 'set_active':
                p.status = ApplicationPeriod.Status.ACTIVE
            elif act == 'set_paused':
                p.status = ApplicationPeriod.Status.PAUSED
            elif act == 'set_closed':
                p.status = ApplicationPeriod.Status.CLOSED
            p.save(update_fields=['status'])
            messages.success(request, f'تم تحديث حالة الفترة ({p.title}) ✓')
        return redirect('application_periods')

    return render(request, 'governance/application_periods.html', {
        'periods': ApplicationPeriod.objects.select_related('academic_year', 'branch').all(),
        'academic_years': HousingYear.objects.all(),
        'branches': HousingBranch.objects.all(),
        'current_year': current_year,
    })


@login_required
def admission_policies_view(request):
    current_year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'create_policy':
            yr = HousingYear.objects.filter(id=request.POST.get('academic_year_id')).first() or current_year
            br = get_object_or_404(HousingBranch, id=request.POST.get('branch_id'))
            ver = AdmissionPolicy.objects.filter(academic_year=yr, branch=br).count() + 1
            AdmissionPolicy.objects.create(
                academic_year=yr,
                branch=br,
                version=ver,
                weight_distance=int(request.POST.get('weight_distance') or 40),
                weight_gpa=int(request.POST.get('weight_gpa') or 35),
                weight_college_priority=int(request.POST.get('weight_college_priority') or 15),
                weight_system=int(request.POST.get('weight_system') or 10),
                prioritize_general_system=bool(request.POST.get('prioritize_general_system')),
                created_by=request.user,
            )
            messages.success(request, 'تم إنشاء سياسة المفاضلة والأوزان ✓')
        elif request.POST.get('policy_id'):
            pol = get_object_or_404(AdmissionPolicy, id=request.POST['policy_id'])
            if act == 'update_weights' and not pol.is_frozen:
                pol.weight_distance = int(request.POST.get('weight_distance') or pol.weight_distance)
                pol.weight_gpa = int(request.POST.get('weight_gpa') or pol.weight_gpa)
                pol.weight_college_priority = int(request.POST.get('weight_college_priority') or pol.weight_college_priority)
                pol.weight_system = int(request.POST.get('weight_system') or pol.weight_system)
                pol.save()
                messages.success(request, 'تم تحديث أوزان المفاضلة ✓')
            elif act == 'freeze':
                pol.is_frozen = True
                pol.frozen_at = timezone.now()
                pol.frozen_by = request.user
                pol.save()
                messages.success(request, f'تم تجميد واعتماد سياسة المفاضلة (v{pol.version}) ✓')
            elif act == 'clone_new_version':
                AdmissionPolicy.objects.create(
                    academic_year=pol.academic_year,
                    branch=pol.branch,
                    version=pol.version + 1,
                    weight_distance=pol.weight_distance,
                    weight_gpa=pol.weight_gpa,
                    weight_college_priority=pol.weight_college_priority,
                    weight_system=pol.weight_system,
                    prioritize_general_system=pol.prioritize_general_system,
                    college_priority_order=pol.college_priority_order,
                    tie_breaker_order=pol.tie_breaker_order,
                    created_by=request.user,
                )
                messages.success(request, f'تم استنساخ إصدار جديد (v{pol.version + 1}) ✓')
        return redirect('admission_policies')

    return render(request, 'governance/admission_policies.html', {
        'policies': AdmissionPolicy.objects.select_related('branch', 'academic_year').all(),
        'branches': HousingBranch.objects.all(),
        'academic_years': HousingYear.objects.all(),
        'current_year': current_year,
        'can_edit_policy': True,
    })


def _handle_facilities_post(request):
    act = request.POST.get('action', '')
    if act == 'create_building':
        br = get_object_or_404(HousingBranch, id=request.POST.get('branch_id'))
        code = (request.POST.get('code') or '').strip()
        if code and not Building.objects.filter(code=code).exists():
            sup = User.objects.filter(id=request.POST.get('supervisor_id') or 0).first()
            floors_cnt = int(request.POST.get('floors_count') or 4)
            bldg = Building.objects.create(
                branch=br,
                name=(request.POST.get('name') or code).strip(),
                code=code,
                floors_count=floors_cnt,
                supervisor=sup,
            )
            for fn in range(1, floors_cnt + 1):
                Floor.objects.create(building=bldg, floor_number=fn, name=f'الطابق {fn}')
            log_audit(request.user, 'إضافة مبنى سكني جديد', bldg.name, 'Building', bldg.id, branch=br, request=request)
            messages.success(request, f'تم إضافة المبنى ({bldg.name}) وتوليد طوابقه في قاعدة البيانات ✓')
        else:
            messages.error(request, 'رمز المبنى مستخدم مسبقاً.')
    elif act == 'create_room':
        bldg = get_object_or_404(Building, id=request.POST.get('building_id'))
        fn = int(request.POST.get('floor_number') or 1)
        fl, _ = Floor.objects.get_or_create(building=bldg, floor_number=fn, defaults={'name': f'الطابق {fn}'})
        rno = (request.POST.get('room_number') or '').strip()
        cap = int(request.POST.get('capacity') or 4)
        if rno and not Room.objects.filter(building=bldg, room_number=rno).exists():
            rm = Room.objects.create(building=bldg, floor=fl, room_number=rno, capacity=cap)
            for bi in range(1, cap + 1):
                Bed.objects.create(room=rm, bed_number=f'B{bi}', status=Bed.Status.AVAILABLE)
            messages.success(request, f'تم إنشاء الغرفة ({rno}) وتوليد ({cap}) أسرة في قاعدة البيانات ✓')
        else:
            messages.error(request, 'رقم الغرفة موجود مسبقاً في هذا المبنى.')
    elif act == 'change_room_status':
        rm = get_object_or_404(Room, id=request.POST.get('room_id'))
        rm.status = request.POST.get('new_status') or rm.status
        rm.notes = (request.POST.get('reason') or '').strip()
        rm.save()
        messages.success(request, f'تم تحديث حالة غرفة ({rm.room_number}) ✓')
    elif act == 'change_bed_status':
        bd = get_object_or_404(Bed, id=request.POST.get('bed_id'))
        if bd.status != Bed.Status.OCCUPIED:
            bd.status = request.POST.get('new_status') or bd.status
            bd.save(update_fields=['status'])
            messages.success(request, f'تم تحديث حالة السرير ({bd.bed_number}) ✓')


def _build_facilities_context(request, paginate_rooms=False):
    scoped_br, scoped_bldg = get_user_scope(request.user)
    sel_branch = str(scoped_br.id) if scoped_br else (request.GET.get('branch') or '').strip()
    sel_building = str(scoped_bldg.id) if scoped_bldg else (request.GET.get('building') or '').strip()
    q = (request.GET.get('q') or '').strip()

    bldgs = Building.objects.select_related('branch', 'supervisor').all()
    beds_qs = Bed.objects.all()
    if scoped_bldg:
        bldgs = bldgs.filter(id=scoped_bldg.id)
        beds_qs = beds_qs.filter(room__building=scoped_bldg)
    elif sel_branch:
        bldgs = bldgs.filter(branch_id=sel_branch)
        beds_qs = beds_qs.filter(room__building__branch_id=sel_branch)

    if sel_building:
        beds_qs = beds_qs.filter(room__building_id=sel_building)

    ctx = {
        'buildings': bldgs,
        'branches': HousingBranch.objects.filter(id=scoped_br.id) if scoped_br else HousingBranch.objects.all(),
        'selected_branch': sel_branch,
        'selected_building': sel_building,
        'search_q': q,
        'supervisors': User.objects.filter(role=Role.Code.BUILDING_SUPERVISOR),
        'available_beds': beds_qs.filter(status=Bed.Status.AVAILABLE).count(),
        'occupied_beds': beds_qs.filter(status=Bed.Status.OCCUPIED).count(),
        'maintenance_beds': beds_qs.exclude(status__in=[Bed.Status.AVAILABLE, Bed.Status.OCCUPIED]).count(),
        'total_beds': beds_qs.count(),
        'room_status_choices': Room.Status.choices,
        'bed_status_choices': [c for c in Bed.Status.choices if c[0] != Bed.Status.OCCUPIED],
        'can_edit_facilities': True,
    }

    if paginate_rooms:
        rooms_qs = (
            Room.objects.select_related('building__branch', 'floor')
            .prefetch_related('beds')
            .annotate(
                occ_beds_annotated=Count('beds', filter=Q(beds__status=Bed.Status.OCCUPIED)),
                free_beds_annotated=Count('beds', filter=Q(beds__status=Bed.Status.AVAILABLE)),
            )
            .order_by('building_id', 'room_number')
        )
        if scoped_bldg:
            rooms_qs = rooms_qs.filter(building=scoped_bldg)
        elif sel_branch:
            rooms_qs = rooms_qs.filter(building__branch_id=sel_branch)
        if sel_building:
            rooms_qs = rooms_qs.filter(building_id=sel_building)
        if q:
            rooms_qs = rooms_qs.filter(Q(room_number__icontains=q) | Q(notes__icontains=q))

        ctx['rooms_page'] = rooms_qs
        ctx['total_rooms_count'] = rooms_qs.count()
    else:
        ctx['buildings'] = bldgs.annotate(rooms_total=Count('rooms'))

    return ctx


@login_required
def buildings_list_view(request):
    if request.method == 'POST':
        _handle_facilities_post(request)
        return redirect('buildings_list')
    return render(request, 'governance/buildings.html', _build_facilities_context(request, paginate_rooms=False))


@login_required
def rooms_beds_list_view(request):
    if request.method == 'POST':
        _handle_facilities_post(request)
        return redirect('rooms_beds_list')
    return render(request, 'governance/rooms_beds.html', _build_facilities_context(request, paginate_rooms=True))


@login_required
def announcements_view(request):
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'create':
            Announcement.objects.create(
                title=(request.POST.get('title') or '').strip(),
                content=(request.POST.get('content') or '').strip(),
                target_scope=request.POST.get('target_scope') or Announcement.Scope.ALL,
                target_branch=HousingBranch.objects.filter(id=request.POST.get('target_branch_id') or 0).first(),
                target_building=Building.objects.filter(id=request.POST.get('target_building_id') or 0).first(),
                priority=bool(request.POST.get('priority')),
                status=Announcement.Status.PUBLISHED,
                created_by=request.user,
            )
            messages.success(request, 'تم نشر التعميم وحفظه في قاعدة البيانات ✓')
        elif request.POST.get('announcement_id'):
            ann = get_object_or_404(Announcement, id=request.POST['announcement_id'])
            ann.status = Announcement.Status.PUBLISHED if act == 'publish' else Announcement.Status.ARCHIVED
            ann.save(update_fields=['status'])
            messages.success(request, 'تم تحديث حالة الإعلان ✓')
        return redirect('announcements')

    qs = Announcement.objects.select_related('target_branch', 'target_building', 'created_by').all()
    return render(request, 'governance/announcements.html', {
        'announcements': qs,
        'total_announcements_count': qs.count(),
        'published_announcements_count': qs.filter(status=Announcement.Status.PUBLISHED).count(),
        'urgent_announcements_count': qs.filter(priority=True).count(),
        'branches': HousingBranch.objects.all(),
        'buildings': Building.objects.all(),
    })


@login_required
def data_import_view(request):
    import csv
    from io import BytesIO, StringIO
    from django.db import transaction
    from django.http import HttpResponse
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from apps.housing.models import Asset
    from apps.saar.models import AcademicRecord, Student

    tpl_type = (request.GET.get('download_template') or '').strip().lower()
    if tpl_type in {'students', 'facilities', 'custody'}:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.sheet_view.rightToLeft = True
        ws.title = tpl_type

        templates_spec = {
            'students': (
                ['الرقم الجامعي', 'الاسم الرباعي', 'الجنس', 'الكلية', 'التخصص', 'المعدل', 'المحافظة', 'الهاتف'],
                [
                    ['26169901', 'عبدالله محمد صالح الريمي', 'ذكر', 'كلية الحاسوب وتكنولوجيا المعلومات', 'علوم الحاسوب', 89.5, 'تعز', '777123456'],
                    ['26169902', 'آمنة خالد علي الحميري', 'أنثى', 'كلية الطب والعلوم الصحية', 'طب عام وجراحة', 94.2, 'إب', '771654321'],
                ],
            ),
            'facilities': (
                ['رمز الفرع', 'رمز المبنى', 'اسم المبنى', 'رقم الطابق', 'رقم الغرفة', 'سعة الأسرة'],
                [
                    ['BR-MALE', 'BLD-A', 'مبنى A', 1, 'A199', 2],
                    ['BR-FEMALE', 'BLD-F1', 'مبنى الزهراء - طالبات', 1, 'Z199', 2],
                ],
            ),
            'custody': (
                ['رمز العهدة', 'اسم العهدة', 'رمز المبنى', 'رقم الغرفة'],
                [
                    ['AST-2026-901', 'سرير حديدي مفرد مع مرتبة طبية', 'BLD-A', 'A101'],
                    ['AST-2026-902', 'مكتب دراسي خشبي مع كرسي', 'BLD-A', 'A101'],
                ],
            ),
        }
        headers, sample_rows = templates_spec[tpl_type]
        hfill = PatternFill(start_color='0D5C3A', end_color='0D5C3A', fill_type='solid')
        hfont = Font(name='Cairo', size=11, bold=True, color='FFFFFF')
        cfont = Font(name='Cairo', size=11)

        for idx, h in enumerate(headers, start=1):
            c = ws.cell(row=1, column=idx, value=h)
            c.fill = hfill
            c.font = hfont
            c.alignment = Alignment(horizontal='center', vertical='center')
            ws.column_dimensions[openpyxl.utils.get_column_letter(idx)].width = 24

        for r_idx, row in enumerate(sample_rows, start=2):
            for c_idx, val in enumerate(row, start=1):
                cell = ws.cell(row=r_idx, column=c_idx, value=val)
                cell.font = cfont
                cell.alignment = Alignment(horizontal='center', vertical='center')

        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        resp = HttpResponse(
            buf.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        resp['Content-Disposition'] = f'attachment; filename="sanaa_housing_{tpl_type}_template.xlsx"'
        return resp

    preview_data = []
    preview_job = None

    if request.method == 'POST':
        act = (request.POST.get('action') or 'preview').strip()
        if act == 'preview':
            imp_type = (request.POST.get('import_type') or 'students').strip()
            up_file = request.FILES.get('excel_file')
            if not up_file:
                messages.error(request, 'يرجى اختيار ملف Excel (.xlsx) أو (.csv) أولاً.')
                return redirect('data_import')

            raw_rows = []
            fname = (up_file.name or '').lower()
            try:
                if fname.endswith('.csv'):
                    decoded = up_file.read().decode('utf-8-sig', errors='replace')
                    reader = list(csv.reader(StringIO(decoded)))
                    raw_rows = reader[1:] if len(reader) > 1 else []
                else:
                    wb = openpyxl.load_workbook(up_file, data_only=True)
                    ws = wb.active
                    all_r = list(ws.iter_rows(values_only=True))
                    raw_rows = all_r[1:] if len(all_r) > 1 else []
            except Exception as exc:
                messages.error(request, f'تعذر قراءة الملف المرفوع؛ تأكد من سلامة صيغة Excel/CSV ({exc}).')
                return redirect('data_import')

            valid_records = []
            for idx, r in enumerate(raw_rows[:200], start=2):
                vals = [str(v).strip() if v is not None else '' for v in r]
                if not any(vals):
                    continue
                if imp_type == 'students':
                    uid = vals[0] if len(vals) > 0 else ''
                    name = vals[1] if len(vals) > 1 else ''
                    exists = Student.objects.filter(university_id=uid).exists() if uid else False
                    is_ok = bool(uid and name and not exists)
                    summary = f'قيد: {uid} | الاسم: {name} | الكلية: {vals[3] if len(vals) > 3 else "-"}'
                    if exists:
                        summary += ' (مكرر مسبقاً)'
                elif imp_type == 'facilities':
                    b_code = vals[1] if len(vals) > 1 else ''
                    r_no = vals[4] if len(vals) > 4 else ''
                    is_ok = bool(b_code and r_no)
                    summary = f'مبنى: {b_code} | غرفة: {r_no} | السعة: {vals[5] if len(vals) > 5 else "2"}'
                else:
                    a_code = vals[0] if len(vals) > 0 else ''
                    a_name = vals[1] if len(vals) > 1 else ''
                    exists = Asset.objects.filter(item_code=a_code).exists() if a_code else False
                    is_ok = bool(a_code and a_name and not exists)
                    summary = f'رمز العهدة: {a_code} | الصنف: {a_name}'
                    if exists:
                        summary += ' (رمز مسجل مسبقاً)'

                preview_data.append({
                    'row': idx,
                    'data': summary,
                    'status': 'valid' if is_ok else 'error',
                })
                if is_ok:
                    valid_records.append(vals)

            request.session['pending_excel_import'] = {
                'import_type': imp_type,
                'records': valid_records,
            }
            preview_job = {'id': 1, 'valid_rows': len(valid_records)}
            messages.info(request, f'تم فحص ({len(preview_data)}) صفاً: ({len(valid_records)}) صالح للإدراج.')
            return render(request, 'governance/data_import.html', {
                'preview_data': preview_data,
                'preview_job': preview_job,
                'import_jobs': [],
            })

        elif act == 'confirm_import':
            payload = request.session.pop('pending_excel_import', None)
            if not payload or not payload.get('records'):
                messages.warning(request, 'لا توجد بيانات معاينة معلقة للإدراج.')
                return redirect('data_import')

            imp_type = payload['import_type']
            recs = payload['records']
            inserted = 0
            open_year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()

            with transaction.atomic():
                if imp_type == 'students':
                    male_br = HousingBranch.objects.filter(branch_type=HousingBranch.BranchType.MALE).first()
                    fem_br = HousingBranch.objects.filter(branch_type=HousingBranch.BranchType.FEMALE).first() or male_br
                    for vals in recs:
                        uid, name = vals[0], vals[1]
                        if Student.objects.filter(university_id=uid).exists():
                            continue
                        is_fem = (len(vals) > 2 and vals[2] in {'أنثى', 'FEMALE', 'F'})
                        st = Student.objects.create(
                            university_id=uid,
                            full_name=name,
                            gender=Student.Gender.FEMALE if is_fem else Student.Gender.MALE,
                            governorate=vals[6] if len(vals) > 6 and vals[6] else 'تعز',
                            phone=vals[7] if len(vals) > 7 else '',
                            eligible_branch=fem_br if is_fem else male_br,
                        )
                        if open_year:
                            gpa_raw = vals[5] if len(vals) > 5 and vals[5] else '80'
                            try:
                                gpa_dec = Decimal(str(gpa_raw))
                            except Exception:
                                gpa_dec = Decimal('80.00')
                            AcademicRecord.objects.create(
                                student=st,
                                academic_year=open_year,
                                college=vals[3] if len(vals) > 3 and vals[3] else 'كلية الحاسوب وتكنولوجيا المعلومات',
                                major=vals[4] if len(vals) > 4 and vals[4] else 'علوم الحاسوب',
                                gpa=gpa_dec,
                            )
                        inserted += 1
                elif imp_type == 'facilities':
                    for vals in recs:
                        br = HousingBranch.objects.filter(code=vals[0]).first() or HousingBranch.objects.first()
                        b_code, b_name = vals[1], (vals[2] if len(vals) > 2 and vals[2] else vals[1])
                        fl_no = int(vals[3]) if (len(vals) > 3 and vals[3].isdigit()) else 1
                        r_no = vals[4]
                        cap = int(vals[5]) if (len(vals) > 5 and vals[5].isdigit()) else 2
                        bldg, _ = Building.objects.get_or_create(code=b_code, defaults={'branch': br, 'name': b_name, 'floors_count': max(3, fl_no)})
                        fl, _ = Floor.objects.get_or_create(building=bldg, floor_number=fl_no, defaults={'name': f'الطابق {fl_no}'})
                        if not Room.objects.filter(building=bldg, room_number=r_no).exists():
                            rm = Room.objects.create(building=bldg, floor=fl, room_number=r_no, capacity=cap)
                            for bi in range(1, cap + 1):
                                Bed.objects.create(room=rm, bed_number=f'B{bi}', status=Bed.Status.AVAILABLE)
                            inserted += 1
                else:
                    default_bldg = Building.objects.first()
                    for vals in recs:
                        a_code, a_name = vals[0], vals[1]
                        if Asset.objects.filter(item_code=a_code).exists():
                            continue
                        bldg = Building.objects.filter(code=vals[2]).first() if len(vals) > 2 else default_bldg
                        bldg = bldg or default_bldg
                        rm = Room.objects.filter(building=bldg, room_number=vals[3]).first() if (bldg and len(vals) > 3) else None
                        if bldg:
                            Asset.objects.create(
                                item_code=a_code,
                                item_name=a_name,
                                building=bldg,
                                room=rm,
                                status=Asset.Status.IN_STORE,
                            )
                            inserted += 1

            log_audit(request.user, 'استيراد بيانات جماعي من Excel', f'النوع: {imp_type} | السجلات المدرجة: {inserted}', 'DataImport', inserted, request=request)
            messages.success(request, f'تم إدراج ({inserted}) سجلاً صالحاً في قاعدة البيانات وتوثيق العملية رقابياً ✓')
            return redirect('data_import')

    return render(request, 'governance/data_import.html', {'import_jobs': []})


@login_required
def scoring_rules_view(request):
    sys_cfg = SystemConfiguration.get_solo()
    if request.method == 'POST':
        act = request.POST.get('action', '')
        if act == 'update_res_cert_timing':
            sys_cfg.residence_cert_timing = request.POST.get('residence_cert_timing') or sys_cfg.residence_cert_timing
            sys_cfg.host_city_name = (request.POST.get('host_city_name') or sys_cfg.host_city_name).strip()
            sys_cfg.save(update_fields=['residence_cert_timing', 'host_city_name', 'updated_at'])
            log_audit(request.user, 'تحديث سياسة إفادة السكن والمدينة المستضيفة', sys_cfg.get_residence_cert_timing_display(), 'SystemConfiguration', 1, request=request)
            messages.success(request, 'تم حفظ سياسة توقيت إفادة السكن الحالي والمدينة المستضيفة ✓')
        elif act == 'save_governorate':
            gid = request.POST.get('gov_id')
            name = (request.POST.get('name') or '').strip()
            km = max(0, int(request.POST.get('distance_km') or 0))
            is_excl = bool(request.POST.get('is_local_excluded'))
            if is_excl:
                km = 0
            if gid:
                g = get_object_or_404(GovernorateScoringRule, id=gid)
                g.distance_km = km
                g.is_local_excluded = is_excl
                g.save(update_fields=['distance_km', 'is_local_excluded'])
                max_km = GovernorateScoringRule.sync_distance_percentages()
                g.refresh_from_db()
                pct = round((g.distance_km / max_km) * 100, 2) if (max_km > 0 and not g.is_local_excluded) else 0
                messages.success(request, f'تم تحديث المسافة لمحافظة ({g.name}: {km} كم) واحتساب نسبة البعد تلقائياً ({pct}%) ✓')
            elif name:
                g, _ = GovernorateScoringRule.objects.update_or_create(
                    name=name,
                    defaults={'distance_km': km, 'is_local_excluded': is_excl},
                )
                max_km = GovernorateScoringRule.sync_distance_percentages()
                g.refresh_from_db()
                pct = round((g.distance_km / max_km) * 100, 2) if (max_km > 0 and not g.is_local_excluded) else 0
                messages.success(request, f'تمت إضافة/تحديث ({name}: {km} كم) بنسبة بعد تلقائية ({pct}%) ✓')
        elif act == 'recalc_all_distances':
            max_km = GovernorateScoringRule.sync_distance_percentages()
            messages.success(request, f'تمت إعادة احتساب نسب ونقاط البعد الجغرافي لجميع المحافظات تلقائياً قياساً لأبعد محافظة ({max_km} كم = 100%) ✓')
        elif act == 'delete_governorate' and request.POST.get('gov_id'):
            GovernorateScoringRule.objects.filter(id=request.POST['gov_id']).delete()
            GovernorateScoringRule.sync_distance_percentages()
            messages.info(request, 'تم حذف المحافظة وإعادة موازنة نسب البعد تلقائياً.')
        elif act == 'save_college':
            cid = request.POST.get('college_id')
            name = (request.POST.get('name') or '').strip()
            kw = (request.POST.get('keyword') or name).strip()
            pts = max(0, min(100, int(request.POST.get('priority_points') or 75)))
            nat = (request.POST.get('study_nature') or 'تطبيقي / عملي').strip()
            if cid:
                c = get_object_or_404(CollegeScoringRule, id=cid)
                c.priority_points = pts
                c.keyword = kw
                c.study_nature = nat
                c.save()
                messages.success(request, f'تم تحديث نقاط أولوية ({c.name}) إلى ({pts} نقطة) ✓')
            elif name:
                CollegeScoringRule.objects.update_or_create(
                    name=name,
                    defaults={'keyword': kw, 'priority_points': pts, 'study_nature': nat},
                )
                messages.success(request, f'تمت إضافة الكلية ({name} — {pts} نقطة) ✓')
        elif act == 'delete_college' and request.POST.get('college_id'):
            CollegeScoringRule.objects.filter(id=request.POST['college_id']).delete()
            messages.info(request, 'تم حذف الكلية من جدول الأولوية.')
        elif act == 'save_bonus':
            bid = request.POST.get('bonus_id')
            code = (request.POST.get('code') or '').strip().upper()
            name = (request.POST.get('name') or '').strip()
            pts = Decimal(str(request.POST.get('bonus_points') or '5.00'))
            req_doc = bool(request.POST.get('requires_document'))
            if bid:
                b = get_object_or_404(MeritBonusCriterion, id=bid)
                b.name = name or b.name
                b.bonus_points = pts
                b.requires_document = req_doc
                b.is_active = bool(request.POST.get('is_active', True))
                b.save()
                messages.success(request, f'تم تحديث معيار الأولوية ({b.name}: +{pts} نقطة) ✓')
            elif code and name:
                MeritBonusCriterion.objects.update_or_create(
                    code=code,
                    defaults={'name': name, 'bonus_points': pts, 'requires_document': req_doc, 'is_active': True},
                )
                messages.success(request, f'تمت إضافة معيار الأولوية الإضافي ({name}: +{pts} نقطة) ✓')
        elif act == 'delete_bonus' and request.POST.get('bonus_id'):
            MeritBonusCriterion.objects.filter(id=request.POST['bonus_id']).delete()
            messages.info(request, 'تم حذف معيار الأولوية الإضافي.')
        return redirect('scoring_rules')

    gov_list = list(GovernorateScoringRule.objects.all())
    valid_govs = [g for g in gov_list if g.is_active and not g.is_local_excluded and g.distance_km > 0]
    max_km = max((g.distance_km for g in valid_govs), default=0)
    farthest_gov = max(valid_govs, key=lambda x: x.distance_km) if valid_govs else None
    active_pol = AdmissionPolicy.objects.order_by('-is_frozen', '-version').first()
    w_dist = active_pol.weight_distance if active_pol else 40

    for g in gov_list:
        if g.is_local_excluded or g.distance_km <= 0 or max_km <= 0:
            g.computed_pct = 0.0
        else:
            g.computed_pct = round((g.distance_km / max_km) * 100.0, 2)
        g.computed_weighted_pts = round(g.computed_pct * (w_dist / 100.0), 2)

    return render(request, 'governance/scoring_rules.html', {
        'sys_config': sys_cfg,
        'res_cert_choices': SystemConfiguration.ResidenceCertTiming.choices,
        'governorates': gov_list,
        'max_distance_km': max_km,
        'farthest_gov_name': farthest_gov.name if farthest_gov else '—',
        'default_distance_weight': w_dist,
        'colleges': CollegeScoringRule.objects.all(),
        'bonus_criteria': MeritBonusCriterion.objects.all(),
    })
