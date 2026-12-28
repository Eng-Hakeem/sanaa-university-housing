from django.conf import settings
from django.db import models


class LeaveType(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=100)
    max_days = models.PositiveSmallIntegerField(default=14)
    requires_guardian_verification_for_female = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class LeaveRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'بانتظار اعتماد مدير الفرع'
        APPROVED = 'APPROVED', 'معتمدة وسارية'
        EXTENDED = 'EXTENDED', 'ممددة'
        CUT_SHORT = 'CUT_SHORT', 'مقطوعة بعودة مبكرة'
        COMPLETED = 'COMPLETED', 'منتهية'
        REJECTED = 'REJECTED', 'مرفوضة'
        CANCELLED = 'CANCELLED', 'ملغاة من الطالب'

    residency = models.ForeignKey('housing.Residence', on_delete=models.CASCADE, related_name='leaves')
    student = models.ForeignKey('saar.Student', on_delete=models.CASCADE, related_name='leaves')
    branch = models.ForeignKey('governance.HousingBranch', on_delete=models.CASCADE, related_name='leaves')
    leave_type_ref = models.ForeignKey(LeaveType, on_delete=models.SET_NULL, null=True, blank=True)
    leave_type = models.CharField(max_length=100, default='إجازة سكنية')
    start_date = models.DateField()
    end_date = models.DateField()
    actual_return_date = models.DateField(null=True, blank=True)
    destination = models.CharField(max_length=200)
    emergency_contact_phone = models.CharField(max_length=30, blank=True)
    reason = models.TextField()
    # Mandatory female student guardian/proxy verification (UC #32 & Fig 8)
    guardian_verified = models.BooleanField(default=False)
    guardian_verification_note = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    reject_reason = models.CharField(max_length=255, blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-submitted_at', '-id']

    @property
    def student_name(self) -> str:
        return self.student.full_name

    @property
    def student_university_id(self) -> str:
        return self.student.university_id

    @property
    def student_gender(self) -> str:
        return self.student.gender


class LatePermit(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'بانتظار الاعتماد'
        APPROVED = 'APPROVED', 'معتمد وسارٍ'
        USED = 'USED', 'تم العبور عبر البوابة'
        REJECTED = 'REJECTED', 'مرفوض'
        CANCELLED = 'CANCELLED', 'ملغي من الطالب'

    residency = models.ForeignKey('housing.Residence', on_delete=models.CASCADE, related_name='late_permits')
    student = models.ForeignKey('saar.Student', on_delete=models.CASCADE, related_name='late_permits')
    branch = models.ForeignKey('governance.HousingBranch', on_delete=models.CASCADE)
    building = models.ForeignKey('housing.Building', on_delete=models.CASCADE)
    permit_category = models.CharField(max_length=40, default='LATE_RETURN')
    permit_date = models.DateField()
    expected_return_time = models.CharField(max_length=30, default='23:00')
    reason = models.CharField(max_length=255)
    qr_token = models.CharField(max_length=40, unique=True, db_index=True)
    supervisor_review_status = models.CharField(max_length=30, default='RECOMMENDED')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    reject_reason = models.CharField(max_length=255, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_late_permits',
    )
    verified_at_gate_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gate_verified_permits',
    )
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-permit_date', '-id']

    @property
    def student_name(self) -> str:
        return self.student.full_name

    @property
    def student_university_id(self) -> str:
        return self.student.university_id


class TransferRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'بانتظار الاعتماد وفحص العهد'
        APPROVED = 'APPROVED', 'منفذ ومعتمد'
        REJECTED = 'REJECTED', 'مرفوض'
        CANCELLED = 'CANCELLED', 'ملغي'

    residency = models.ForeignKey('housing.Residence', on_delete=models.CASCADE, related_name='transfers')
    transfer_type = models.CharField(max_length=30, default='ROOM_CHANGE')
    source_building = models.ForeignKey('housing.Building', on_delete=models.CASCADE, related_name='outgoing_transfers')
    source_room = models.ForeignKey('housing.Room', on_delete=models.CASCADE, related_name='outgoing_transfers')
    source_bed = models.ForeignKey('housing.Bed', on_delete=models.CASCADE, related_name='outgoing_transfers')
    target_building = models.ForeignKey('housing.Building', on_delete=models.CASCADE, related_name='incoming_transfers')
    target_room = models.ForeignKey('housing.Room', on_delete=models.CASCADE, related_name='incoming_transfers')
    target_bed = models.ForeignKey('housing.Bed', on_delete=models.CASCADE, related_name='incoming_transfers')
    custody_checked = models.BooleanField(default=True)
    reason = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    reject_reason = models.CharField(max_length=255, blank=True)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='requested_transfers',
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_transfers',
    )
    requested_at = models.DateTimeField(auto_now_add=True)
    executed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-requested_at', '-id']


class EvictionClearance(models.Model):
    class EvictionType(models.TextChoices):
        END_OF_YEAR = 'END_OF_YEAR', 'انتهاء العام السكني'
        VOLUNTARY = 'VOLUNTARY', 'إخلاء طوعي بطلب الطالب'
        GRADUATION = 'GRADUATION', 'تخرج'
        DISCIPLINARY = 'DISCIPLINARY', 'إخلاء إداري / تأديبي'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'بانتظار جرد العهد'
        CLEARED = 'CLEARED', 'مخلى الطرف ومعتمدة براءة الذمة'

    residency = models.ForeignKey('housing.Residence', on_delete=models.CASCADE, related_name='evictions')
    eviction_type = models.CharField(max_length=25, choices=EvictionType.choices, default=EvictionType.END_OF_YEAR)
    keys_returned = models.BooleanField(default=True)
    custody_intact = models.BooleanField(default=True)
    fines_settled = models.BooleanField(default=True)
    has_exception = models.BooleanField(default=False)
    exception_reason = models.CharField(max_length=255, blank=True)
    certificate_number = models.CharField(max_length=50, unique=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CLEARED)
    inspection_notes = models.TextField(blank=True)
    inspector = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    cleared_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']


class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'PRESENT', 'حاضر'
        ABSENT = 'ABSENT', 'غائب'
        ON_LEAVE = 'ON_LEAVE', 'في إجازة معتمدة'
        LATE_PERMITTED = 'LATE_PERMITTED', 'مصرح بتأخره'

    residency = models.ForeignKey('housing.Residence', on_delete=models.CASCADE, related_name='attendance_records')
    student = models.ForeignKey('saar.Student', on_delete=models.CASCADE, related_name='attendance_records')
    building = models.ForeignKey('housing.Building', on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField(db_index=True)
    shift_name = models.CharField(max_length=50, default='التفقد المسائي')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PRESENT)
    notes = models.CharField(max_length=200, blank=True)
    supervisor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    recorded_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('residency', 'date')
        ordering = ['-date', 'residency_id']


class ViolationType(models.Model):
    class Severity(models.TextChoices):
        LOW = 'LOW', 'تنبيهية بسيطة'
        MEDIUM = 'MEDIUM', 'متوسطة'
        HIGH = 'HIGH', 'جسيمة'

    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=140)
    severity = models.CharField(max_length=15, choices=Severity.choices, default=Severity.MEDIUM)
    default_fine_amount = models.DecimalField(max_digits=10, decimal_places=2, default=2000)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Violation(models.Model):
    class WorkflowStatus(models.TextChoices):
        DRAFT = 'DRAFT', 'بلاغ مبدئي'
        APPROVED = 'APPROVED', 'معتمدة'
        UNDER_APPEAL = 'UNDER_APPEAL', 'قيد التظلم'
        CANCELLED = 'CANCELLED', 'ملغاة'

    class SettlementStatus(models.TextChoices):
        UNSETTLED = 'UNSETTLED', 'غير مسواة'
        SETTLED = 'SETTLED', 'مسواة بالكامل'
        NO_FINE = 'NO_FINE', 'إنذار بدون غرامة'
        CANCELLED = 'CANCELLED', 'ملغاة'

    residency = models.ForeignKey('housing.Residence', on_delete=models.CASCADE, related_name='violations')
    student = models.ForeignKey('saar.Student', on_delete=models.CASCADE, related_name='violations')
    branch = models.ForeignKey('governance.HousingBranch', on_delete=models.CASCADE)
    building = models.ForeignKey('housing.Building', on_delete=models.CASCADE)
    violation_type_ref = models.ForeignKey(ViolationType, on_delete=models.SET_NULL, null=True, blank=True)
    violation_type = models.CharField(max_length=140)
    severity = models.CharField(max_length=15, choices=ViolationType.Severity.choices, default=ViolationType.Severity.MEDIUM)
    workflow_status = models.CharField(max_length=20, choices=WorkflowStatus.choices, default=WorkflowStatus.APPROVED)
    penalty_action = models.CharField(max_length=120, default='إنذار كتابي وغرامة')
    description = models.TextField()
    fine_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    settlement_status = models.CharField(max_length=20, choices=SettlementStatus.choices, default=SettlementStatus.UNSETTLED)
    settlement_notes = models.CharField(max_length=255, blank=True)
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reported_violations',
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_violations',
    )
    settled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='settled_violations',
    )
    settled_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    @property
    def student_name(self) -> str:
        return self.student.full_name

    @property
    def student_university_id(self) -> str:
        return self.student.university_id

    def get_violation_type_display(self) -> str:
        return self.violation_type


class FineSettlement(models.Model):
    class Method(models.TextChoices):
        RECEIPT = 'RECEIPT', 'سند تحصيل رسمي'
        WAIVER = 'WAIVER', 'إعفاء إداري مسبب'

    violation = models.ForeignKey(Violation, on_delete=models.CASCADE, related_name='settlements')
    amount_settled = models.DecimalField(max_digits=10, decimal_places=2)
    settlement_method = models.CharField(max_length=25, choices=Method.choices, default=Method.RECEIPT)
    reference_number = models.CharField(max_length=60)
    notes = models.CharField(max_length=255, blank=True)
    settled_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    settled_at = models.DateTimeField(auto_now_add=True)


class GuardianSummons(models.Model):
    class Reason(models.TextChoices):
        REPEATED_ABSENCE = 'REPEATED_ABSENCE', 'غياب متكرر دون عذر'
        DISCIPLINARY = 'DISCIPLINARY', 'استدعاء انضباطي / مخالفة سلوكية'
        MEDICAL_EMERGENCY = 'MEDICAL_EMERGENCY', 'حالة صحية طارئة'
        LEAVE_CONFIRMATION = 'LEAVE_CONFIRMATION', 'تأكيد موافقة إجازة'

    residency = models.ForeignKey('housing.Residence', on_delete=models.CASCADE, related_name='guardian_logs')
    student = models.ForeignKey('saar.Student', on_delete=models.CASCADE, related_name='guardian_logs')
    branch = models.ForeignKey('governance.HousingBranch', on_delete=models.CASCADE)
    guardian_name = models.CharField(max_length=160)
    guardian_phone = models.CharField(max_length=30)
    reason = models.CharField(max_length=30, choices=Reason.choices, default=Reason.DISCIPLINARY)
    summons_date = models.DateField(null=True, blank=True)
    summary = models.TextField()
    logged_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']


# Optional Add-on Models Kept Cleanly per User Choice A1
class StudentPersonalItem(models.Model):
    residency = models.ForeignKey('housing.Residence', on_delete=models.CASCADE, related_name='personal_items')
    item_name = models.CharField(max_length=120)
    serial_or_description = models.CharField(max_length=150, blank=True)
    is_cleared_for_exit = models.BooleanField(default=False)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    declared_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-declared_at', '-id']


class GuestHostingRequest(models.Model):
    class Status(models.TextChoices):
        PENDING_RESIDENTS = 'PENDING_RESIDENTS', 'بانتظار موافقة شاغلي الغرفة'
        PENDING_ADMIN = 'PENDING_ADMIN', 'بانتظار اعتماد إدارة الفرع'
        APPROVED = 'APPROVED', 'معتمدة'
        REJECTED = 'REJECTED', 'مرفوضة'

    academic_year = models.ForeignKey('governance.HousingYear', on_delete=models.CASCADE)
    branch = models.ForeignKey('governance.HousingBranch', on_delete=models.CASCADE)
    host_residency = models.ForeignKey('housing.Residence', on_delete=models.CASCADE, related_name='hosted_guests')
    room = models.ForeignKey('housing.Room', on_delete=models.CASCADE)
    guest_university_id = models.CharField(max_length=30, blank=True)
    guest_national_id = models.CharField(max_length=30, blank=True)
    guest_full_name = models.CharField(max_length=160)
    guest_phone = models.CharField(max_length=30, blank=True)
    guest_governorate = models.CharField(max_length=80, blank=True)
    justification = models.TextField()
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.PENDING_RESIDENTS)
    rejection_reason = models.CharField(max_length=255, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']


class GuestResidentApproval(models.Model):
    hosting_request = models.ForeignKey(GuestHostingRequest, on_delete=models.CASCADE, related_name='approvals')
    resident_residency = models.ForeignKey('housing.Residence', on_delete=models.CASCADE)
    decision = models.CharField(max_length=20, default='APPROVED')
    notes = models.CharField(max_length=200, blank=True)
    decided_at = models.DateTimeField(auto_now_add=True)
