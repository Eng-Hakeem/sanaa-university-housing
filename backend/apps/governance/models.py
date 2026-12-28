from django.conf import settings
from django.db import models
from django.utils import timezone


class HousingBranch(models.Model):
    class BranchType(models.TextChoices):
        MALE = 'MALE', 'فرع الطلاب'
        FEMALE = 'FEMALE', 'فرع الطالبات'
        ORPHANS = 'ORPHANS', 'فرع الأيتام'

    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=140)
    branch_type = models.CharField(max_length=20, choices=BranchType.choices, default=BranchType.MALE)
    is_active = models.BooleanField(default=True)
    capacity = models.PositiveIntegerField(default=200)
    location = models.CharField(max_length=220, default='الحرم الجامعي — جامعة صنعاء')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name

    @property
    def is_female_branch(self) -> bool:
        return self.branch_type == self.BranchType.FEMALE


class HousingYear(models.Model):
    class Status(models.TextChoices):
        OPEN = 'OPEN', 'مفتوح ونشط'
        CLOSED = 'CLOSED', 'مغلق'
        ARCHIVED = 'ARCHIVED', 'مؤرشف'

    name = models.CharField(max_length=40, unique=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN, db_index=True)
    start_date = models.DateField()
    end_date = models.DateField()
    freshmen_portal_open = models.BooleanField(default=True)
    freshmen_apply_start = models.DateField(null=True, blank=True)
    freshmen_apply_end = models.DateField(null=True, blank=True)
    renewal_portal_open = models.BooleanField(default=True)
    renewal_start = models.DateField(null=True, blank=True)
    renewal_end = models.DateField(null=True, blank=True)
    digital_card_enabled = models.BooleanField(default=True)
    freshmen_fee_amount = models.DecimalField(max_digits=10, decimal_places=2, default=15000)
    renewal_fee_amount = models.DecimalField(max_digits=10, decimal_places=2, default=12000)
    closed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date', '-id']

    def __str__(self):
        return self.name


class HousingYearBranch(models.Model):
    academic_year = models.ForeignKey(HousingYear, on_delete=models.CASCADE, related_name='branch_configs')
    branch = models.ForeignKey(HousingBranch, on_delete=models.CASCADE, related_name='year_configs')
    is_operational = models.BooleanField(default=True)
    total_capacity = models.PositiveIntegerField(default=200)
    freshmen_capacity = models.PositiveIntegerField(default=120)
    renewal_capacity = models.PositiveIntegerField(default=80)
    freshmen_portal_open = models.BooleanField(default=True)
    renewal_portal_open = models.BooleanField(default=True)
    freshmen_fee_amount = models.DecimalField(max_digits=10, decimal_places=2, default=15000)
    renewal_fee_amount = models.DecimalField(max_digits=10, decimal_places=2, default=12000)
    # Section 3.9.7 Configurable Deadlines & Policies
    medical_deadline_days = models.PositiveIntegerField(default=5)
    security_deadline_days = models.PositiveIntegerField(default=5)
    payment_deadline_hours = models.PositiveIntegerField(default=72)
    appeal_window_days = models.PositiveIntegerField(default=5)
    waitlist_response_hours = models.PositiveIntegerField(default=24)
    max_leave_days_per_request = models.PositiveIntegerField(default=14)
    late_curfew_time = models.TimeField(default='22:00')
    require_guardian_data = models.BooleanField(default=True)
    require_proxy_data = models.BooleanField(default=False)

    class Meta:
        unique_together = ('academic_year', 'branch')
        ordering = ['branch_id']


class ApplicationPeriod(models.Model):
    class Audience(models.TextChoices):
        FRESHMEN = 'FRESHMEN', 'المستجدين'
        RENEWAL = 'RENEWAL', 'تجديد القدامى'
        HOSTING = 'HOSTING', 'استضافة طرف ثالث'
        ALL = 'ALL', 'عام للجميع'

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'مفتوحة'
        PAUSED = 'PAUSED', 'موقوفة مؤقتاً'
        CLOSED = 'CLOSED', 'مغلقة'

    academic_year = models.ForeignKey(HousingYear, on_delete=models.CASCADE, related_name='application_periods')
    branch = models.ForeignKey(HousingBranch, on_delete=models.SET_NULL, null=True, blank=True)
    title = models.CharField(max_length=160)
    target_audience = models.CharField(max_length=20, choices=Audience.choices, default=Audience.FRESHMEN)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    max_applications = models.PositiveIntegerField(default=1000)
    instructions = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date', '-id']

    @property
    def window_state(self) -> str:
        today = timezone.localdate()
        if self.status == self.Status.PAUSED:
            return 'PAUSED'
        if self.status == self.Status.CLOSED:
            return 'CLOSED'
        if self.academic_year.status != HousingYear.Status.OPEN:
            return 'WAITING_YEAR_OPEN'
        if today < self.start_date:
            return 'SCHEDULED'
        if today > self.end_date:
            return 'EXPIRED'
        return 'OPEN_NOW'


class EligibilityPolicy(models.Model):
    academic_year = models.ForeignKey(HousingYear, on_delete=models.CASCADE, related_name='eligibility_policies')
    branch = models.ForeignKey(HousingBranch, on_delete=models.CASCADE, related_name='eligibility_policies')
    version = models.PositiveIntegerField(default=1)
    is_frozen = models.BooleanField(default=False)
    min_gpa = models.DecimalField(max_digits=5, decimal_places=2, default=65.00)
    exclude_local_capital_residents = models.BooleanField(default=True)
    excluded_governorates_csv = models.CharField(max_length=255, default='أمانة العاصمة')
    require_regular_enrollment = models.BooleanField(default=True)
    allow_parallel_system = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['branch_id', '-version']


class GovernorateScoringRule(models.Model):
    """
    Dynamic database-driven geographic distance scoring table.
    Points are derived proportionally as a percentage of distance_km relative to the farthest active governorate (100%).
    """
    name = models.CharField(max_length=80, unique=True)
    distance_km = models.PositiveIntegerField(default=200)
    distance_points = models.PositiveSmallIntegerField(default=75)
    is_local_excluded = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-distance_km', 'name']

    def __str__(self):
        return f'{self.name} ({self.distance_km} كم — {self.distance_points}%)'

    @classmethod
    def sync_distance_percentages(cls) -> int:
        """Recalculates distance_points (0..100%) for all governorates relative to the farthest active governorate."""
        rules = list(cls.objects.all())
        active_kms = [r.distance_km for r in rules if r.is_active and not r.is_local_excluded and r.distance_km > 0]
        max_km = max(active_kms) if active_kms else 0
        to_update = []
        for r in rules:
            if r.is_local_excluded or r.distance_km <= 0 or max_km <= 0:
                new_pts = 0
            else:
                new_pts = max(0, min(100, round((r.distance_km / max_km) * 100)))
            if r.distance_points != new_pts:
                r.distance_points = new_pts
                to_update.append(r)
        if to_update:
            cls.objects.bulk_update(to_update, ['distance_points'])
        return max_km


class CollegeScoringRule(models.Model):
    """Dynamic database-driven college priority scoring table (editable from dashboard)."""
    name = models.CharField(max_length=140, unique=True)
    keyword = models.CharField(max_length=80, db_index=True)
    priority_points = models.PositiveSmallIntegerField(default=80)
    study_nature = models.CharField(max_length=50, default='تطبيقي / عملي')
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-priority_points', 'name']

    def __str__(self):
        return f'{self.name} ({self.priority_points} نقطة)'


class MeritBonusCriterion(models.Model):
    """Dynamic extra merit/social priority criteria (Orphans, Disability, Social Welfare, etc.)."""
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=140)
    bonus_points = models.DecimalField(max_digits=5, decimal_places=2, default=5.00)
    requires_document = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-bonus_points', 'id']

    def __str__(self):
        return f'{self.name} (+{self.bonus_points} نقطة)'


class AdmissionPolicy(models.Model):
    academic_year = models.ForeignKey(HousingYear, on_delete=models.CASCADE, related_name='admission_policies')
    branch = models.ForeignKey(HousingBranch, on_delete=models.CASCADE, related_name='admission_policies')
    version = models.PositiveIntegerField(default=1)
    is_frozen = models.BooleanField(default=False)
    weight_distance = models.PositiveIntegerField(default=40)
    weight_gpa = models.PositiveIntegerField(default=35)
    weight_college_priority = models.PositiveIntegerField(default=15)
    weight_system = models.PositiveIntegerField(default=10)
    prioritize_general_system = models.BooleanField(default=True)
    college_priority_order = models.CharField(
        max_length=255,
        default='الطب البشري,طب الأسنان,الصيدلة,الهندسة,الحاسوب وتكنولوجيا المعلومات,العلوم',
    )
    tie_breaker_order = models.CharField(max_length=150, default='distance,gpa,college,submitted_at')
    notes = models.TextField(blank=True)
    frozen_at = models.DateTimeField(null=True, blank=True)
    frozen_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='frozen_policies',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_policies',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['branch_id', '-version']

    @property
    def total_weight(self) -> int:
        return self.weight_distance + self.weight_gpa + self.weight_college_priority + self.weight_system


class PolicyCriterion(models.Model):
    policy = models.ForeignKey(AdmissionPolicy, on_delete=models.CASCADE, related_name='criteria')
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=120)
    weight = models.PositiveIntegerField(default=25)
    is_active = models.BooleanField(default=True)


class DocumentRequirement(models.Model):
    academic_year = models.ForeignKey(HousingYear, on_delete=models.CASCADE, related_name='doc_requirements')
    branch = models.ForeignKey(HousingBranch, on_delete=models.SET_NULL, null=True, blank=True)
    code = models.CharField(max_length=40)
    title = models.CharField(max_length=150)
    application_type = models.CharField(max_length=20, default='FRESHMAN')
    is_mandatory = models.BooleanField(default=True)
    is_sensitive = models.BooleanField(default=True)

    class Meta:
        ordering = ['id']


class Announcement(models.Model):
    class Scope(models.TextChoices):
        ALL = 'ALL', 'كافة الطلاب'
        BRANCH = 'BRANCH', 'فرع محدد'
        BUILDING = 'BUILDING', 'مبنى محدد'

    class Status(models.TextChoices):
        PUBLISHED = 'PUBLISHED', 'منشور'
        DRAFT = 'DRAFT', 'مسودة'
        ARCHIVED = 'ARCHIVED', 'مؤرشف'

    title = models.CharField(max_length=200)
    content = models.TextField()
    target_scope = models.CharField(max_length=20, choices=Scope.choices, default=Scope.ALL)
    target_branch = models.ForeignKey(HousingBranch, on_delete=models.SET_NULL, null=True, blank=True)
    target_building = models.ForeignKey('housing.Building', on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PUBLISHED)
    priority = models.BooleanField(default=False)
    publish_from = models.DateField(null=True, blank=True)
    publish_until = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-priority', '-created_at']

    @property
    def priority_display(self) -> str:
        return 'عاجل وهام' if self.priority else 'تعميم رسمي'
