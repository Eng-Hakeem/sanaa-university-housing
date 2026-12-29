from django.conf import settings
from django.db import models


class Student(models.Model):
    class Gender(models.TextChoices):
        MALE = 'MALE', 'ذكر'
        FEMALE = 'FEMALE', 'أنثى'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='student_profile',
    )
    university_id = models.CharField(max_length=30, unique=True, db_index=True)
    national_id = models.CharField(max_length=30, blank=True)
    full_name = models.CharField(max_length=180, db_index=True)
    gender = models.CharField(max_length=10, choices=Gender.choices, default=Gender.MALE, db_index=True)
    birth_date = models.DateField(null=True, blank=True)
    blood_type = models.CharField(max_length=8, default='O+')
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    governorate = models.CharField(max_length=80, default='تعز', db_index=True)
    district = models.CharField(max_length=80, blank=True)
    permanent_address = models.CharField(max_length=255, blank=True)
    has_local_first_degree_relative = models.BooleanField(default=False)
    local_relative_details = models.CharField(max_length=160, blank=True)
    has_special_medical_needs = models.BooleanField(default=False)
    special_needs_notes = models.CharField(max_length=255, blank=True)
    avatar = models.FileField(upload_to='avatars/', null=True, blank=True)
    eligible_branch = models.ForeignKey(
        'governance.HousingBranch',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='students',
    )
    pending_guardian_update = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['university_id']

    def __str__(self):
        return f'{self.full_name} ({self.university_id})'

    @property
    def is_female(self) -> bool:
        return self.gender == self.Gender.FEMALE


class Guardian(models.Model):
    class RoleType(models.TextChoices):
        GUARDIAN = 'GUARDIAN', 'ولي الأمر'
        PROXY = 'PROXY', 'الوكيل المعتمد'

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='guardians')
    role_type = models.CharField(max_length=20, choices=RoleType.choices, default=RoleType.GUARDIAN)
    full_name = models.CharField(max_length=160)
    relationship = models.CharField(max_length=60, default='أب')
    national_id = models.CharField(max_length=30, blank=True)
    phone = models.CharField(max_length=30)
    alternate_phone = models.CharField(max_length=30, blank=True)
    address = models.CharField(max_length=255, blank=True)
    authorization_doc_number = models.CharField(max_length=60, blank=True)
    is_verified = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['role_type', '-id']


class AcademicRecord(models.Model):
    """Read-only snapshot pulled from SAAR (including Grade Transcript check for Renewal)."""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='academic_records')
    academic_year = models.ForeignKey(
        'governance.HousingYear',
        on_delete=models.CASCADE,
        related_name='academic_records',
    )
    college = models.CharField(max_length=140, db_index=True)
    department = models.CharField(max_length=140, blank=True)
    major = models.CharField(max_length=140)
    level = models.CharField(max_length=50, default='المستوى الأول')
    study_system = models.CharField(max_length=30, default='GENERAL')
    gpa = models.DecimalField(max_digits=5, decimal_places=2, default=80.00)
    enrollment_status = models.CharField(max_length=60, default='مقيد منتظم')
    # Grade Transcript Verification via SAAR (UC #10 & Fig 6)
    transcript_status = models.CharField(max_length=60, default='ناجح ومنقول')
    passed_academic_year = models.BooleanField(default=True)
    failed_courses_count = models.PositiveSmallIntegerField(default=0)
    academic_warnings_count = models.PositiveSmallIntegerField(default=0)
    is_graduated = models.BooleanField(default=False)
    is_dismissed = models.BooleanField(default=False)
    saar_reference = models.CharField(max_length=60, blank=True)
    is_verified_from_saar = models.BooleanField(default=True)
    fetched_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fetched_at']


class SaarIntegrationLog(models.Model):
    operation = models.CharField(max_length=80)
    student_university_id = models.CharField(max_length=30, db_index=True)
    request_payload = models.JSONField(default=dict, blank=True)
    response_payload = models.JSONField(default=dict, blank=True)
    outcome = models.CharField(max_length=30, default='SUCCESS')
    error_message = models.TextField(blank=True)
    executed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-executed_at']
