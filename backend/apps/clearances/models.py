from django.conf import settings
from django.db import models


class MedicalExamination(models.Model):
    class Status(models.TextChoices):
        FIT = 'FIT', 'لائق طبياً للسكن الجماعي'
        FIT_CONDITIONAL = 'FIT_CONDITIONAL', 'لائق بشروط ومراعاة مكانية'
        NEEDS_REVIEW = 'NEEDS_REVIEW', 'يحتاج مراجعة وفحوصات إضافية'
        UNFIT = 'UNFIT', 'غير لائق طبياً للسكن الجماعي'

    application = models.ForeignKey(
        'admissions.HousingApplication',
        on_delete=models.CASCADE,
        related_name='medical_exams',
    )
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.FIT)
    hospital_name = models.CharField(max_length=140, default='مستشفى الكويت الجامعي')
    doctor_name = models.CharField(max_length=140, default='د. عصام المجاهد')
    requires_special_accommodation = models.BooleanField(default=False)
    accommodation_directive = models.CharField(max_length=200, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    # Strictly confidential inside hospital portal only (never exposed to housing staff)
    confidential_clinical_notes = models.TextField(blank=True)
    is_current = models.BooleanField(default=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    examined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-examined_at', '-id']

    @property
    def result_number(self) -> int:
        return self.id or 1

    @property
    def medical_case(self):
        return self


class SecurityApproval(models.Model):
    class Status(models.TextChoices):
        APPROVED = 'APPROVED', 'موافقة أمنية معتمدة'
        RETURNED = 'RETURNED', 'معاد لاستكمال التحقق والوثائق'
        REJECTED = 'REJECTED', 'رفض أمني مسبب'

    application = models.ForeignKey(
        'admissions.HousingApplication',
        on_delete=models.CASCADE,
        related_name='security_approvals',
    )
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.APPROVED)
    officer_name = models.CharField(max_length=140, default='م. ناصر الزبيري')
    reason_and_notes = models.TextField(blank=True)
    is_current = models.BooleanField(default=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    reviewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-reviewed_at', '-id']

    @property
    def decision_number(self) -> int:
        return self.id or 1


class PaymentVoucher(models.Model):
    class Purpose(models.TextChoices):
        FRESHMAN_FEE = 'FRESHMAN_FEE', 'رسوم تسكين مستجد'
        RENEWAL_FEE = 'RENEWAL_FEE', 'رسوم تجديد سنوي'

    class Status(models.TextChoices):
        UNPAID = 'UNPAID', 'بانتظار السداد عبر سار'
        PAID = 'PAID', 'مسددة ومؤكدة من سار'
        EXPIRED = 'EXPIRED', 'منتهية الصلاحية'

    application = models.ForeignKey(
        'admissions.HousingApplication',
        on_delete=models.CASCADE,
        related_name='vouchers',
    )
    voucher_purpose = models.CharField(max_length=25, choices=Purpose.choices, default=Purpose.FRESHMAN_FEE)
    hafitha_number = models.CharField(max_length=50, unique=True, db_index=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=15000)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UNPAID)
    payment_channel = models.CharField(max_length=120, blank=True)
    saar_transaction_ref = models.CharField(max_length=80, blank=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    last_synced_at = models.DateTimeField(auto_now=True)
    exception_receipt = models.FileField(upload_to='voucher_receipts/', null=True, blank=True)
    exception_receipt_notes = models.CharField(max_length=255, blank=True)
    exception_reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ['-issued_at', '-id']

    @property
    def exception_receipt_path(self) -> str:
        return self.exception_receipt.url if self.exception_receipt else ''


class Appeal(models.Model):
    class AppealType(models.TextChoices):
        ELIGIBILITY = 'ELIGIBILITY', 'تظلم من الرفض الآلي للأهلية (الإقامة / قريب درجة أولى)'
        DOCUMENTS = 'DOCUMENTS', 'تظلم من الرفض لعدم استيفاء الوثائق'
        MERIT = 'MERIT', 'تظلم من عدم القبول في المفاضلة / اكتمال السعة'
        MEDICAL = 'MEDICAL', 'تظلم من قرار الفحص الطبي'
        SECURITY = 'SECURITY', 'تظلم من القرار الأمني'
        VIOLATION = 'VIOLATION', 'تظلم من مخالفة أو غرامة إدارية'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'قيد النظر لدى شؤون الطلاب'
        ACCEPTED = 'ACCEPTED', 'مقبول'
        REJECTED = 'REJECTED', 'مرفوض'

    academic_year = models.ForeignKey('governance.HousingYear', on_delete=models.CASCADE)
    student = models.ForeignKey('saar.Student', on_delete=models.CASCADE, related_name='appeals')
    application = models.ForeignKey(
        'admissions.HousingApplication',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appeals',
    )
    violation = models.ForeignKey(
        'operations.Violation',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appeals',
    )
    appeal_type = models.CharField(max_length=25, choices=AppealType.choices, default=AppealType.MERIT)
    student_statement = models.TextField()
    attachment = models.FileField(upload_to='appeals/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    decision_reason = models.TextField(blank=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-submitted_at', '-id']
