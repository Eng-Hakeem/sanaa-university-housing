"""
Daily Operations Services: Female Guardian-Verified Leaves, Atomic Room Transfers,
Custody-Checked Eviction Clearances, Violations/Fines, and Student Self-Service Actions.
"""
import secrets
from django.db import transaction
from django.utils import timezone

from apps.clearances.models import Appeal
from apps.core.services import log_audit, notify_staff, notify_student
from apps.governance.models import HousingYear
from apps.housing.models import Asset, Bed, BedAssignment, HousingCard, Residence
from apps.operations.models import (
    EvictionClearance,
    GuestHostingRequest,
    LatePermit,
    LeaveRequest,
    LeaveType,
    StudentPersonalItem,
    TransferRequest,
)
from apps.saar.models import Guardian, Student


@transaction.atomic
def approve_leave_request(leave: LeaveRequest, guardian_verified: bool = False, note: str = '', actor=None, request=None) -> tuple[bool, str]:
    requires_female_check = leave.student.is_female or leave.branch.branch_type == 'FEMALE'
    if requires_female_check and not (guardian_verified or leave.guardian_verified):
        return False, 'لا يمكن اعتماد إجازة طالبة قبل التحقق من موافقة ولي الأمر أو الوكيل المعتمد وتوثيقها.'

    if requires_female_check:
        leave.guardian_verified = True
        leave.guardian_verification_note = note or 'تم التحقق الهاتفي من موافقة ولي الأمر'
    leave.status = LeaveRequest.Status.APPROVED
    leave.approved_by = actor
    leave.save()
    notify_student(leave.student, 'تم اعتماد طلب الإجازة السكنية ✓', f'إجازتك إلى ({leave.destination}) معتمدة من {leave.start_date} إلى {leave.end_date}.')
    log_audit(actor, 'اعتماد إجازة سكنية', f'إجازة #{leave.id} للطالب {leave.student.full_name}', 'LeaveRequest', leave.id, branch=leave.branch, request=request)
    return True, f'تم اعتماد إجازة ({leave.student.full_name}) بنجاح ✓'


@transaction.atomic
def execute_room_transfer_atomic(transfer: TransferRequest, actor=None, request=None) -> tuple[bool, str]:
    res = transfer.residency
    new_bed = transfer.target_bed
    if new_bed.status != Bed.Status.AVAILABLE:
        return False, 'السرير المستهدف لم يعد شاغراً.'

    old_bed = res.bed
    old_bed.status = Bed.Status.AVAILABLE
    old_bed.save(update_fields=['status'])

    new_bed.status = Bed.Status.OCCUPIED
    new_bed.save(update_fields=['status'])

    res.bed_assignments.filter(is_current=True).update(is_current=False, assigned_until=timezone.now())
    BedAssignment.objects.create(
        residency=res,
        building=new_bed.room.building,
        room=new_bed.room,
        bed=new_bed,
        assignment_type='TRANSFER',
        is_current=True,
        assigned_by=actor,
    )
    res.building = new_bed.room.building
    res.room = new_bed.room
    res.bed = new_bed
    res.save(update_fields=['building', 'room', 'bed'])

    transfer.status = TransferRequest.Status.APPROVED
    transfer.approved_by = actor
    transfer.executed_at = timezone.now()
    transfer.save()
    notify_student(res.student, 'تم اعتماد وتنفيذ نقل الغرفة ✓', f'موقعك الجديد: {new_bed.room.building.name} — غرفة {new_bed.room.room_number} • سرير {new_bed.bed_number}.')
    log_audit(actor, 'تنفيذ مناقلة / نقل غرفة', f'{res.student.full_name} -> {new_bed}', 'TransferRequest', transfer.id, branch=res.branch, request=request)
    return True, f'تم نقل ({res.student.full_name}) إلى غرفة ({new_bed.room.room_number}) سرير ({new_bed.bed_number}) وتحرير سريره السابق ✓'


@transaction.atomic
def execute_eviction_clearance_atomic(
    res: Residence,
    eviction_type: str,
    keys_returned: bool,
    custody_intact: bool,
    notes: str = '',
    has_exception: bool = False,
    exception_reason: str = '',
    actor=None,
    request=None,
) -> tuple[bool, str]:
    unsettled = res.student.violations.filter(settlement_status='UNSETTLED').exists()
    unreturned_assets = Asset.objects.filter(residency=res, status=Asset.Status.ASSIGNED_STUDENT)
    if (unsettled or not keys_returned or not custody_intact) and not has_exception:
        return False, 'لا يمكن إخلاء الطرف قبل تسليم المفتاح وجرد العهد وتسوية الغرامات (أو تدوين استثناء مسبب).'

    unreturned_assets.update(status=Asset.Status.IN_STORE, returned_at=timezone.now())
    old_bed = res.bed
    old_bed.status = Bed.Status.AVAILABLE
    old_bed.save(update_fields=['status'])

    res.status = Residence.Status.CLOSED
    res.closed_at = timezone.now()
    res.end_date = timezone.localdate()
    res.save()
    res.cards.filter(status=HousingCard.Status.ACTIVE).update(
        status=HousingCard.Status.CANCELLED,
        cancellation_reason='إغلاق الإقامة وإخلاء الطرف الرسمي',
        cancelled_at=timezone.now(),
    )

    cert_no = f'SU-CLR-{timezone.localdate().year}-{EvictionClearance.objects.count() + 101:04d}'
    ev = EvictionClearance.objects.create(
        residency=res,
        eviction_type=eviction_type,
        keys_returned=keys_returned,
        custody_intact=custody_intact,
        fines_settled=not unsettled,
        has_exception=has_exception,
        exception_reason=exception_reason,
        certificate_number=cert_no,
        status=EvictionClearance.Status.CLEARED,
        inspection_notes=notes,
        inspector=actor,
        cleared_at=timezone.now(),
    )
    notify_student(res.student, f'تم اعتماد براءة الذمة وإخلاء الطرف ({cert_no})', 'تم استلام العهد وإغلاق الإقامة وتحرير السرير رسمياً.')
    log_audit(actor, 'اعتماد إخلاء طرف وبراءة ذمة', f'{res.student.full_name} — سند {cert_no}', 'EvictionClearance', ev.id, branch=res.branch, request=request)
    return True, f'تم إصدار سند براءة الذمة ({cert_no}) وتحرير السرير ({old_bed.bed_number}) ✓'


@transaction.atomic
def handle_student_portal_post(user, action: str, post_data, files_dict=None, request=None) -> tuple[bool, str]:
    student = Student.objects.filter(user=user).first() or Student.objects.filter(university_id=user.username).first()
    if not student:
        return False, 'لم يتم العثور على ملف الطالب.'
    year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    res = Residence.objects.filter(student=student, academic_year=year).order_by('-id').first()

    if action == 'create_leave' and res:
        lt = LeaveType.objects.first()
        lv_name = (post_data.get('leave_type_name') or (lt.name if lt else 'إجازة سكنية')).strip()
        base_reason = (post_data.get('reason') or 'زيارة عائلية').strip()
        mahram_name = (post_data.get('mahram_name') or '').strip()
        mahram_rel = (post_data.get('mahram_relation') or '').strip()
        if student.is_female and mahram_name:
            base_reason = f'{base_reason} | المحرم المرافق: {mahram_name} ({mahram_rel or "ولي أمر"})'
        LeaveRequest.objects.create(
            residency=res,
            student=student,
            branch=res.branch,
            leave_type_ref=lt,
            leave_type=lv_name,
            start_date=post_data.get('start_date') or timezone.localdate(),
            end_date=post_data.get('end_date') or timezone.localdate(),
            destination=(post_data.get('destination') or 'منزل الأسرة').strip(),
            emergency_contact_phone=(post_data.get('emergency_contact_phone') or student.phone).strip(),
            reason=base_reason,
        )
        if student.is_female:
            return True, 'تم رفع طلب الإجازة لمديرة فرع الطالبات للتحقق من موافقة ولي الأمر والمحرم المعتمد ✓'
        return True, 'تم حفظ وإرسال طلب الإجازة السكنية إلى مدير الفرع ✓'

    if action == 'cancel_leave':
        LeaveRequest.objects.filter(id=post_data.get('leave_id') or 0, student=student, status=LeaveRequest.Status.PENDING).update(status=LeaveRequest.Status.CANCELLED)
        return True, 'تم إلغاء طلب الإجازة المعلق.'

    if action == 'create_late_permit' and res:
        LatePermit.objects.create(
            residency=res,
            student=student,
            branch=res.branch,
            building=res.building,
            permit_date=post_data.get('permit_date') or timezone.localdate(),
            expected_return_time=(post_data.get('expected_return_time') or '23:00').strip(),
            reason=(post_data.get('reason') or 'ظرف أكاديمي').strip(),
            qr_token=f'GATE-{secrets.token_hex(3).upper()}',
        )
        return True, 'تم حفظ وإرسال طلب تصريح التأخير ✓'

    if action == 'cancel_late_permit':
        LatePermit.objects.filter(id=post_data.get('permit_id') or 0, student=student, status=LatePermit.Status.PENDING).update(status=LatePermit.Status.CANCELLED)
        return True, 'تم إلغاء طلب التصريح المعلق.'

    if action == 'report_card_loss' and res:
        card = res.cards.filter(status=HousingCard.Status.ACTIVE).first()
        if card:
            card.status = HousingCard.Status.LOST
            card.cancellation_reason = (post_data.get('reason') or 'بلاغ فقدان من بوابة الطالب').strip()
            card.cancelled_at = timezone.now()
            card.save()
        notify_staff('بلاغ فقدان بطاقة سكن', f'أبلغ الطالب {student.full_name} ({student.university_id}) عن فقدان بطاقته.')
        return True, 'تم توثيق بلاغ فقدان البطاقة وإيقافها فوراً لحين إصدار بدل فاقد ✓'

    if action == 'add_personal_item' and res:
        StudentPersonalItem.objects.create(
            residency=res,
            item_name=(post_data.get('item_name') or '').strip(),
            serial_or_description=(post_data.get('serial_or_description') or '').strip(),
            recorded_by=user,
        )
        return True, 'تم حفظ الغرض الشخصي في قاعدة البيانات ✓'

    if action == 'delete_personal_item' and res:
        StudentPersonalItem.objects.filter(id=post_data.get('item_id') or 0, residency=res).delete()
        return True, 'تم حذف الغرض الشخصي.'

    if action == 'create_hosting' and res:
        guest_uid = (post_data.get('guest_university_id') or '').strip()
        if student.is_female and guest_uid:
            from apps.saar.client import fetch_saar_student
            g_existing = Student.objects.filter(university_id=guest_uid).first()
            if g_existing and not g_existing.is_female:
                return False, 'ضوابط فرع الطالبات تمنع استضافة غير الطالبات المقيدات في الجامعة.'
            g_saar = fetch_saar_student(guest_uid)
            if g_saar and not (g_saar.get('is_female') or g_saar.get('gender') == 'أنثى'):
                return False, 'ضوابط فرع الطالبات تمنع استضافة غير الطالبات المقيدات في الجامعة.'
        GuestHostingRequest.objects.create(
            academic_year=year,
            branch=res.branch,
            host_residency=res,
            room=res.room,
            guest_full_name=(post_data.get('guest_full_name') or '').strip(),
            guest_university_id=guest_uid,
            guest_phone=(post_data.get('guest_phone') or '').strip(),
            justification=(post_data.get('justification') or '').strip(),
        )
        return True, 'تم حفظ وإرسال طلب استضافة الضيف ✓'

    if action == 'cancel_hosting' and res:
        GuestHostingRequest.objects.filter(id=post_data.get('hosting_id') or 0, host_residency=res).delete()
        return True, 'تم إلغاء طلب الاستضافة.'

    if action == 'create_transfer' and res:
        target_bed = Bed.objects.filter(status=Bed.Status.AVAILABLE, room__building__branch=res.branch).exclude(id=res.bed_id).select_related('room__building').first()
        if not target_bed:
            return False, 'لا يوجد سرير شاغر متاح في الفرع حالياً للنقل.'
        TransferRequest.objects.create(
            residency=res,
            source_building=res.building,
            source_room=res.room,
            source_bed=res.bed,
            target_building=target_bed.room.building,
            target_room=target_bed.room,
            target_bed=target_bed,
            reason=(post_data.get('reason') or 'طلب نقل غرفة').strip(),
            requested_by=user,
        )
        return True, 'تم حفظ طلب نقل الغرفة وإرساله للمراجعة ✓'

    if action == 'cancel_transfer' and res:
        TransferRequest.objects.filter(id=post_data.get('transfer_id') or 0, residency=res, status=TransferRequest.Status.PENDING).update(status=TransferRequest.Status.CANCELLED)
        return True, 'تم إلغاء طلب النقل.'

    if action == 'request_eviction' and res:
        cert_no = f'SU-REQ-{timezone.localdate().year}-{EvictionClearance.objects.count() + 201:04d}'
        EvictionClearance.objects.create(
            residency=res,
            eviction_type=post_data.get('eviction_type') or EvictionClearance.EvictionType.VOLUNTARY,
            keys_returned=False,
            custody_intact=False,
            fines_settled=not student.violations.filter(settlement_status='UNSETTLED').exists(),
            certificate_number=cert_no,
            status=EvictionClearance.Status.PENDING,
            inspection_notes=(post_data.get('reason') or '').strip(),
        )
        notify_staff('طلب إخلاء طرف وجرد عهدة', f'تقدم الطالب {student.full_name} ({student.university_id}) بطلب إخلاء طرف.')
        return True, 'تم تسجيل طلب إخلاء الطرف وجدولة جرد العهد لدى مشرف المبنى ✓'

    if action == 'submit_appeal':
        cur_app = student.applications.filter(academic_year=year).order_by('-id').first()
        has_violations = student.violations.exists()
        has_rejected_docs = bool(
            cur_app and (
                cur_app.status == 'DOCS_RETURNED'
                or cur_app.documents.filter(status__in=['REJECTED', 'REQUIRED_EXTRA']).exists()
            )
        )
        is_app_rejected = bool(cur_app and cur_app.status in {'REJECTED', 'INELIGIBLE'})
        if not (is_app_rejected or has_rejected_docs or has_violations):
            return False, 'التظلم متاح حصرياً للطلبات المرفوضة (بسبب عدم الأهلية أو عدم استيفاء الوثائق أو اكتمال السعة) أو للمخالفات الإدارية.'

        raw_type = (post_data.get('appeal_type') or '').strip()
        valid_codes = {c[0] for c in Appeal.AppealType.choices}
        if raw_type in valid_codes:
            ap_type = raw_type
        elif cur_app and cur_app.status == 'INELIGIBLE':
            ap_type = Appeal.AppealType.ELIGIBILITY
        elif has_rejected_docs or (cur_app and 'وثائق' in (cur_app.rejection_reason or '')):
            ap_type = Appeal.AppealType.DOCUMENTS
        elif post_data.get('violation_id'):
            ap_type = Appeal.AppealType.VIOLATION
        else:
            ap_type = Appeal.AppealType.MERIT

        vio_id = (post_data.get('violation_id') or '').strip()
        Appeal.objects.create(
            academic_year=year,
            student=student,
            application=cur_app,
            violation_id=int(vio_id) if vio_id.isdigit() else None,
            appeal_type=ap_type,
            student_statement=(post_data.get('statement') or 'تظلم رسمي مرفوع من بوابة الطالب').strip(),
            attachment=files_dict.get('attachment') if files_dict else None,
        )
        return True, 'تم حفظ ورفع التظلم رسمياً إلى نيابة شؤون الطلاب للمراجعة والبت ✓'

    if action == 'update_student_profile':
        student.phone = (post_data.get('phone') or student.phone).strip()
        student.governorate = (post_data.get('governorate') or student.governorate).strip()
        student.permanent_address = (post_data.get('address') or student.permanent_address).strip()
        student.blood_type = (post_data.get('blood_type') or student.blood_type).strip()
        student.special_needs_notes = (post_data.get('special_needs_notes') or '').strip()
        student.has_special_medical_needs = bool(student.special_needs_notes)
        if post_data.get('email') is not None:
            student.email = (post_data.get('email') or '').strip()
            user.email = student.email
            user.phone_number = student.phone
            user.save(update_fields=['email', 'phone_number'])
        if files_dict and files_dict.get('avatar_file'):
            student.avatar = files_dict['avatar_file']
        student.save()
        return True, 'تم حفظ بيانات ملفك الشخصي في قاعدة البيانات ✓'

    if action == 'update_student_guardian':
        if student.is_female and res:
            student.pending_guardian_update = True
            student.save(update_fields=['pending_guardian_update'])
            notify_staff('طلب تحديث وكيل لطالبة مقيمة', f'رفعت الطالبة {student.full_name} ({student.university_id}) طلباً لتحديث بيانات الوكيل.')
            return True, 'تم رفع طلب تحديث بيانات الوكيل إلى إدارة الفرع للاعتماد ✓'
        g, _ = Guardian.objects.get_or_create(
            student=student,
            role_type=Guardian.RoleType.GUARDIAN,
            defaults={'full_name': post_data.get('guardian_name', ''), 'phone': post_data.get('guardian_phone', '')},
        )
        g.full_name = (post_data.get('guardian_name') or g.full_name).strip()
        g.phone = (post_data.get('guardian_phone') or g.phone).strip()
        g.save()
        pname = (post_data.get('proxy_name') or '').strip()
        if pname:
            px, _ = Guardian.objects.get_or_create(
                student=student,
                role_type=Guardian.RoleType.PROXY,
                defaults={'full_name': pname, 'phone': post_data.get('proxy_phone', g.phone)},
            )
            px.full_name = pname
            px.phone = (post_data.get('proxy_phone') or px.phone).strip()
            px.save()
        return True, 'تم حفظ بيانات ولي الأمر والوكيل في قاعدة البيانات ✓'

    return True, 'تم تنفيذ وحفظ الإجراء بنجاح ✓'
