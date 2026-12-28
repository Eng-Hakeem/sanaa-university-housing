from django.conf import settings
from django.db import models


class Building(models.Model):
    branch = models.ForeignKey('governance.HousingBranch', on_delete=models.CASCADE, related_name='buildings')
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=30, unique=True)
    floors_count = models.PositiveSmallIntegerField(default=4)
    supervisor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='supervised_buildings',
    )
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['branch_id', 'id']

    def __str__(self):
        return f'{self.name} ({self.code})'


class Floor(models.Model):
    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name='floors')
    floor_number = models.PositiveSmallIntegerField(default=1)
    name = models.CharField(max_length=60)

    class Meta:
        unique_together = ('building', 'floor_number')
        ordering = ['building_id', 'floor_number']

    def __str__(self):
        return self.name


class Room(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = 'AVAILABLE', 'متاحة للتسكين'
        MAINTENANCE = 'MAINTENANCE', 'تحت الصيانة'
        CLOSED = 'CLOSED', 'مغلقة إدارياً'

    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name='rooms')
    floor = models.ForeignKey(Floor, on_delete=models.CASCADE, related_name='rooms')
    room_number = models.CharField(max_length=20)
    capacity = models.PositiveSmallIntegerField(default=4)
    max_hosting_extra_capacity = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ('building', 'room_number')
        ordering = ['building_id', 'room_number']

    def __str__(self):
        return f'{self.building.name} - غرفة {self.room_number}'

    @property
    def occupied_beds_count(self) -> int:
        if hasattr(self, 'occ_beds_annotated'):
            return self.occ_beds_annotated
        if 'beds' in getattr(self, '_prefetched_objects_cache', {}):
            return sum(1 for b in self.beds.all() if b.status == Bed.Status.OCCUPIED)
        return self.beds.filter(status=Bed.Status.OCCUPIED).count()

    @property
    def free_beds_count(self) -> int:
        if hasattr(self, 'free_beds_annotated'):
            return self.free_beds_annotated
        if 'beds' in getattr(self, '_prefetched_objects_cache', {}):
            return sum(1 for b in self.beds.all() if b.status == Bed.Status.AVAILABLE)
        return self.beds.filter(status=Bed.Status.AVAILABLE).count()


class Bed(models.Model):
    """6 exact bed statuses from Section 3.9.4 of the Graduation Thesis."""
    class Status(models.TextChoices):
        AVAILABLE = 'AVAILABLE', 'متاح'
        RESERVED = 'RESERVED', 'محجوز مؤقتاً'
        OCCUPIED = 'OCCUPIED', 'مشغول'
        OUT_OF_SERVICE = 'OUT_OF_SERVICE', 'خارج الخدمة'
        MAINTENANCE = 'MAINTENANCE', 'تحت الصيانة'
        ADMIN_HOLD = 'ADMIN_HOLD', 'موقوف إدارياً'

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='beds')
    bed_number = models.CharField(max_length=20)
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.AVAILABLE, db_index=True)

    class Meta:
        unique_together = ('room', 'bed_number')
        ordering = ['room_id', 'bed_number']

    def __str__(self):
        return f'{self.room} - سرير {self.bed_number}'


class AllocationProposal(models.Model):
    application = models.OneToOneField(
        'admissions.HousingApplication',
        on_delete=models.CASCADE,
        related_name='allocation_proposal',
    )
    proposed_bed = models.ForeignKey(Bed, on_delete=models.CASCADE)
    rule_explanation = models.CharField(max_length=255)
    compatibility_score = models.PositiveSmallIntegerField(default=95)
    generated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now=True)


class Residence(models.Model):
    """4 exact residency lifecycle states from Fig 10 of the Graduation Thesis."""
    class Status(models.TextChoices):
        PENDING_CHECKIN = 'PENDING_CHECKIN', 'قيد التفعيل (بانتظار استلام المفتاح)'
        ACTIVE = 'ACTIVE', 'نشطة'
        CLOSED = 'CLOSED', 'مغلقة'
        HISTORICAL = 'HISTORICAL', 'تاريخية'

    academic_year = models.ForeignKey('governance.HousingYear', on_delete=models.CASCADE, related_name='residencies')
    student = models.ForeignKey('saar.Student', on_delete=models.CASCADE, related_name='residencies')
    application = models.OneToOneField(
        'admissions.HousingApplication',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='residency',
    )
    branch = models.ForeignKey('governance.HousingBranch', on_delete=models.CASCADE, related_name='residencies')
    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name='residencies')
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='residencies')
    bed = models.ForeignKey(Bed, on_delete=models.CASCADE, related_name='residencies')
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.PENDING_CHECKIN, db_index=True)
    key_received = models.BooleanField(default=False)
    room_condition_notes = models.CharField(max_length=255, blank=True)
    checked_in_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='checked_in_residencies',
    )
    start_date = models.DateField(auto_now_add=True)
    end_date = models.DateField(null=True, blank=True)
    activated_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    allocated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='allocated_residencies',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [
            models.Index(fields=['branch', 'status']),
            models.Index(fields=['building', 'status']),
        ]

    @property
    def student_name(self) -> str:
        return self.student.full_name

    @property
    def student_university_id(self) -> str:
        return self.student.university_id

    @property
    def checkin_record(self):
        if not self.key_received and not self.activated_at:
            return None
        return {
            'checked_in_at': self.activated_at or self.created_at,
            'room_condition_notes': self.room_condition_notes or 'تم استلام المفتاح والغرفة بحالة سليمة',
        }


class BedAssignment(models.Model):
    residency = models.ForeignKey(Residence, on_delete=models.CASCADE, related_name='bed_assignments')
    building = models.ForeignKey(Building, on_delete=models.CASCADE)
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    bed = models.ForeignKey(Bed, on_delete=models.CASCADE)
    assignment_type = models.CharField(max_length=30, default='INITIAL')
    is_current = models.BooleanField(default=True)
    override_reason = models.CharField(max_length=255, blank=True)
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    assigned_from = models.DateTimeField(auto_now_add=True)
    assigned_until = models.DateTimeField(null=True, blank=True)


class HousingCard(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'سارية ونشطة'
        LOST = 'LOST', 'مفقودة / ملغاة'
        DAMAGED = 'DAMAGED', 'تالفة / مستبدلة'
        CANCELLED = 'CANCELLED', 'ملغاة بإخلاء الطرف'

    residency = models.ForeignKey(Residence, on_delete=models.CASCADE, related_name='cards')
    card_number = models.CharField(max_length=40, unique=True, db_index=True)
    issue_type = models.CharField(max_length=30, default='ANNUAL')
    card_theme = models.CharField(max_length=50, default='SANAA_EMERALD')
    student_barcode = models.CharField(max_length=60)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    print_count = models.PositiveSmallIntegerField(default=1)
    cancellation_reason = models.CharField(max_length=255, blank=True)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-issued_at', '-id']


class CardThemeConfig(models.Model):
    active_theme = models.CharField(max_length=50, default='SANAA_EMERALD')
    custom_title = models.CharField(max_length=120, default='بطاقة إقامة سكنية جامعية')
    enable_hologram = models.BooleanField(default=True)
    enable_barcode = models.BooleanField(default=True)
    enable_smart_chip = models.BooleanField(default=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class CustomCardTheme(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    subtitle = models.CharField(max_length=150, blank=True)
    tag = models.CharField(max_length=40, default='مخصص')
    gradient_css = models.CharField(max_length=255)
    accent_color = models.CharField(max_length=20, default='#E5A910')
    chip_color = models.CharField(max_length=120, default='#FFD700')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Asset(models.Model):
    class Status(models.TextChoices):
        IN_STORE = 'IN_STORE', 'في المخزن'
        ASSIGNED_STUDENT = 'ASSIGNED_STUDENT', 'مسلمة لطالب'
        DAMAGED = 'DAMAGED', 'تالفة / صيانة'

    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name='assets')
    room = models.ForeignKey(Room, on_delete=models.SET_NULL, null=True, blank=True, related_name='assets')
    student = models.ForeignKey('saar.Student', on_delete=models.SET_NULL, null=True, blank=True, related_name='custody_assets')
    residency = models.ForeignKey(Residence, on_delete=models.SET_NULL, null=True, blank=True, related_name='custody_assets')
    item_name = models.CharField(max_length=120)
    item_code = models.CharField(max_length=50, unique=True)
    category = models.CharField(max_length=80, default='أثاث غرفة')
    condition = models.CharField(max_length=50, default='جيدة')
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.ASSIGNED_STUDENT)
    assigned_at = models.DateTimeField(auto_now_add=True)
    returned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-assigned_at', '-id']


class AssetAssignment(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='assignments')
    residency = models.ForeignKey(Residence, on_delete=models.CASCADE, related_name='asset_assignments')
    assigned_condition = models.CharField(max_length=50, default='جيدة')
    returned_condition = models.CharField(max_length=50, blank=True)
    is_returned = models.BooleanField(default=False)
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    assigned_at = models.DateTimeField(auto_now_add=True)
    returned_at = models.DateTimeField(null=True, blank=True)
