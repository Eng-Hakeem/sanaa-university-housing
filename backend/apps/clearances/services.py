"""
Medical, Security, SAAR Fee Voucher, and Appeals Services (Persisted in SQLite/PostgreSQL).
"""
import secrets
from django.db import transaction
from django.utils import timezone

from apps.admissions.models import ApplicationStatusHistory, HousingApplication
from apps.admissions.services import recompute_application_status
from apps.clearances.models import Appeal, MedicalExamination, PaymentVoucher, SecurityApproval
from apps.core.services import log_audit, notify_student


@transaction.atomic
def record_medical_exam(
    app: HousingApplication,
    status: str,
    hospital_name: str,
    directive: str = '',
    confidential_notes: str = '',
    notes: str = '',
    actor=None,
    request=None,
) -> tuple[bool, str]:
    if not (app.gate_status['docs_ok'] and app.gate_status['merit_ok']):
        return False, 'لا يمكن تسجيل الفحص الطبي قبل استيفاء تدقيق الهوية والمفاضلة.'

    app.medical_exams.filter(is_current=True).update(is_current=False)
    exam = MedicalExamination.objects.create(
        application=app,
        status=status,
        hospital_name=hospital_name or 'مستشفى الكويت الجامعي',
        doctor_name=actor.full_name if actor else 'د. عصام المجاهد',
        requires_special_accommodation=(status == MedicalExamination.Status.FIT_CONDITIONAL or bool(directive)),
        accommodation_directive=directive,
        confidential_clinical_notes=confidential_notes,
        notes=notes,
        is_current=True,
        recorded_by=actor,
    )
    prev = app.status
    if status == MedicalExamination.Status.UNFIT:
        app.status = HousingApplication.Status.REJECTED
        app.rejection_reason = f'قرار اللجنة الطبية ({exam.hospital_name}): غير لائق طبياً للسكن الجماعي.'
        app.save(update_fields=['status', 'rejection_reason'])
        notify_student(app.student, 'نتيجة الفحص الطبي', app.rejection_reason)
    elif status == MedicalExamination.Status.NEEDS_REVIEW:
        app.status = HousingApplication.Status.MEDICAL_REVIEW_REQUIRED
        app.save(update_fields=['status'])
        notify_student(app.student, 'مطلوب مراجعة مستشفى الجامعة', notes or 'يرجى مراجعة عيادة السكن لاستكمال الفحص.')
    else:
        recompute_application_status(app)
        notify_student(app.student, 'اجتزت الفحص الطبي بنجاح ✓', 'انتقل ملفك إلى المرحلة (5 من 8): المراجعة الأمنية لدى الحرس الجامعي.')

    ApplicationStatusHistory.objects.create(
        application=app,
        from_status=prev,
        to_status=app.status,
        actor=actor,
        actor_role='مستشفى الجامعة',
        reason=f'نتيجة الفحص الطبي: {exam.get_status_display()}',
    )
    log_audit(actor, 'اعتماد نتيجة الفحص الطبي', f'{app.application_number} — {exam.get_status_display()}', 'MedicalExamination', exam.id, branch=app.branch, request=request)
    return True, f'تم حفظ نتيجة الفحص الطبي ({exam.get_status_display()}) للطالب ({app.student.full_name}) ✓'


@transaction.atomic
def record_security_decision(
    app: HousingApplication,
    status: str,
    notes: str = '',
    actor=None,
    request=None,
) -> tuple[bool, str]:
    if not app.gate_status['med_ok']:
        return False, 'لا يمكن تسجيل القرار الأمني قبل اجتياز الفحص الطبي أولاً.'

    app.security_approvals.filter(is_current=True).update(is_current=False)
    sec = SecurityApproval.objects.create(
        application=app,
        status=status,
        officer_name=actor.full_name if actor else 'م. ناصر الزبيري',
        reason_and_notes=notes,
        is_current=True,
        recorded_by=actor,
    )
    prev = app.status
    if status == SecurityApproval.Status.REJECTED:
        app.status = HousingApplication.Status.REJECTED
        app.rejection_reason = f'قرار المراجعة الأمنية: {notes or "تعذر منح الموافقة الأمنية."}'
        app.save(update_fields=['status', 'rejection_reason'])
        notify_student(app.student, 'قرار المراجعة الأمنية', app.rejection_reason)
    elif status == SecurityApproval.Status.RETURNED:
        notify_student(app.student, 'ملاحظة استكمال من المراجعة الأمنية', notes or 'يرجى استكمال البيان المطلوب.')
    else:
        # Auto-issue SAAR Payment Voucher if none exists!
        voucher = app.hafitha_record
        if not voucher:
            fee = app.academic_year.renewal_fee_amount if app.application_type == HousingApplication.AppType.RENEWAL else app.academic_year.freshmen_fee_amount
            purpose = PaymentVoucher.Purpose.RENEWAL_FEE if app.application_type == HousingApplication.AppType.RENEWAL else PaymentVoucher.Purpose.FRESHMAN_FEE
            haf_no = f'SAAR-HAF-{app.academic_year.name[:4]}-{app.id:04d}'
            voucher = PaymentVoucher.objects.create(
                application=app,
                voucher_purpose=purpose,
                hafitha_number=haf_no,
                amount=fee,
                status=PaymentVoucher.Status.UNPAID,
                expires_at=timezone.now() + timezone.timedelta(hours=72),
            )
        recompute_application_status(app)
        notify_student(
            app.student,
            f'صدرت حافظة رسوم السكن عبر سار ({voucher.hafitha_number})',
            f'تم اعتماد الموافقة الأمنية وإصدار حافظة الرسوم بمبلغ ({voucher.amount} ر.ي). يرجى السداد خلال 72 ساعة.',
        )

    ApplicationStatusHistory.objects.create(
        application=app,
        from_status=prev,
        to_status=app.status,
        actor=actor,
        actor_role='الحرس الجامعي',
        reason=f'قرار الموافقة الأمنية: {sec.get_status_display()}',
    )
    log_audit(actor, 'اعتماد قرار المراجعة الأمنية', f'{app.application_number} — {sec.get_status_display()}', 'SecurityApproval', sec.id, branch=app.branch, request=request)
    return True, f'تم حفظ القرار الأمني ({sec.get_status_display()}) للطالب ({app.student.full_name}) ✓'


@transaction.atomic
def confirm_voucher_payment(voucher: PaymentVoucher, channel: str = 'مزامنة سار الإلكترونية', actor=None, request=None) -> tuple[bool, str]:
    app = voucher.application
    if voucher.status == PaymentVoucher.Status.PAID:
        return True, 'الحافظة مسددة ومؤكدة مسبقاً.'
    voucher.status = PaymentVoucher.Status.PAID
    voucher.payment_channel = channel
    voucher.saar_transaction_ref = f'SAAR-PAY-{secrets.token_hex(3).upper()}'
    voucher.paid_at = timezone.now()
    voucher.save()

    recompute_application_status(app)
    ApplicationStatusHistory.objects.create(
        application=app,
        from_status=HousingApplication.Status.PAYMENT_PENDING,
        to_status=app.status,
        actor=actor,
        actor_role=actor.get_roles_display() if actor else 'نظام سار المالي',
        reason=f'تأكيد سداد الحافظة ({voucher.hafitha_number}) برقم مرجعي ({voucher.saar_transaction_ref}).',
    )
    notify_student(app.student, 'تم تأكيد سداد حافظة سار بنجاح ✓', 'انتقل طلبك للمرحلة (7 من 8): بانتظار اعتماد القبول النهائي.')
    log_audit(actor, 'تأكيد سداد حافظة سار', f'{voucher.hafitha_number} ({voucher.amount} ر.ي)', 'PaymentVoucher', voucher.id, branch=app.branch, request=request)
    return True, f'تم تأكيد سداد الحافظة ({voucher.hafitha_number}) من نظام سار بنجاح ✓'


@transaction.atomic
def decide_appeal(appeal: Appeal, outcome: str, reason: str, actor=None, request=None) -> tuple[bool, str]:
    appeal.status = Appeal.Status.ACCEPTED if outcome == 'ACCEPTED' else Appeal.Status.REJECTED
    appeal.decision_reason = reason
    appeal.decided_by = actor
    appeal.decided_at = timezone.now()
    appeal.save()

    if appeal.status == Appeal.Status.ACCEPTED:
        if appeal.violation:
            appeal.violation.settlement_status = 'CANCELLED'
            appeal.violation.workflow_status = 'CANCELLED'
            appeal.violation.save(update_fields=['settlement_status', 'workflow_status'])
        elif appeal.application and appeal.application.status in {HousingApplication.Status.REJECTED, HousingApplication.Status.INELIGIBLE}:
            appeal.application.status = HousingApplication.Status.SUBMITTED
            appeal.application.rejection_reason = ''
            appeal.application.save(update_fields=['status', 'rejection_reason'])
            recompute_application_status(appeal.application)

    notify_student(appeal.student, f'نتيجة البت في التظلم: {appeal.get_status_display()}', reason)
    log_audit(actor, 'البت في تظلم طالب', f'تظلم #{appeal.id} — {appeal.get_status_display()}', 'Appeal', appeal.id, reason=reason, request=request)
    return True, f'تم اعتماد القرار في التظلم ({appeal.get_status_display()}) ✓'
