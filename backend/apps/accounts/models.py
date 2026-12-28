from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.Model):
    class Code(models.TextChoices):
        SYS_ADMIN = 'SYS_ADMIN', 'مسؤول النظام'
        HOUSING_DIRECTOR = 'HOUSING_DIRECTOR', 'مدير عام الإسكان'
        DEPUTY_DIRECTOR = 'DEPUTY_DIRECTOR', 'نائب مدير الإسكان'
        STUDENT_AFFAIRS = 'STUDENT_AFFAIRS', 'نيابة شؤون الطلاب'
        REGISTRATION_STAFF = 'REGISTRATION_STAFF', 'موظف التسجيل'
        ADMISSIONS_COMMITTEE = 'ADMISSIONS_COMMITTEE', 'لجنة القبول والمفاضلة'
        BRANCH_MANAGER = 'BRANCH_MANAGER', 'مدير الفرع'
        BUILDING_SUPERVISOR = 'BUILDING_SUPERVISOR', 'مشرف المبنى'
        IT_UNIT = 'IT_UNIT', 'وحدة نظم المعلومات والتسكين'
        HOSPITAL_STAFF = 'HOSPITAL_STAFF', 'موظف مستشفى الجامعة'
        SECURITY_STAFF = 'SECURITY_STAFF', 'موظف الحرس الجامعي'
        STUDENT = 'STUDENT', 'طالب'

    code = models.CharField(max_length=40, unique=True, choices=Code.choices)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    is_external_party = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name


class Permission(models.Model):
    code = models.CharField(max_length=80, unique=True)
    name = models.CharField(max_length=150)
    module = models.CharField(max_length=60)
    description = models.TextField(blank=True)

    def __str__(self):
        return f'{self.name} ({self.code})'


class RolePermission(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='role_permissions')
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name='permission_roles')
    granted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('role', 'permission')


class User(AbstractUser):
    class ThemeChoice(models.TextChoices):
        LIGHT = 'light', 'فاتح'
        DARK = 'dark', 'داكن'
        AUTO = 'auto', 'تلقائي'

    role = models.CharField(
        max_length=40,
        choices=Role.Code.choices,
        default=Role.Code.STUDENT,
        db_index=True,
    )
    phone_number = models.CharField(max_length=30, blank=True)
    national_id = models.CharField(max_length=30, blank=True)
    job_title = models.CharField(max_length=150, blank=True)
    ui_theme = models.CharField(max_length=12, choices=ThemeChoice.choices, default=ThemeChoice.LIGHT)
    must_change_password = models.BooleanField(default=False)

    @property
    def full_name(self) -> str:
        full = super().get_full_name().strip()
        return full or self.username

    def get_full_name(self) -> str:
        return self.full_name

    def get_roles_display(self) -> str:
        active_assignments = list(self.role_assignments.filter(is_active=True).select_related('role'))
        if active_assignments:
            return '، '.join(ra.role.name for ra in active_assignments)
        return self.get_role_display()

    @property
    def primary_assignment(self):
        return (
            self.role_assignments.filter(is_active=True)
            .select_related('role', 'branch', 'building')
            .order_by('-is_primary', 'id')
            .first()
        )

    @property
    def primary_branch(self):
        ra = self.primary_assignment
        return ra.branch if ra else None

    @property
    def primary_building(self):
        ra = self.primary_assignment
        return ra.building if ra else None

    @property
    def get_additional_roles_list(self) -> list[str]:
        return [
            ra.role.code
            for ra in self.role_assignments.filter(is_active=True).select_related('role')
            if ra.role.code != self.role
        ]

    @property
    def get_additional_roles_display(self) -> list[str]:
        return [
            ra.role.name
            for ra in self.role_assignments.filter(is_active=True).select_related('role')
            if ra.role.code != self.role
        ]

    @property
    def branch_scope_display(self) -> str:
        ra = self.primary_assignment
        if ra and ra.branch:
            return ra.branch.name
        return ''

    @property
    def building_scope_display(self) -> str:
        ra = self.primary_assignment
        if ra and ra.building:
            return ra.building.name
        return ''


class UserRole(models.Model):
    class ScopeType(models.TextChoices):
        UNIVERSITY = 'UNIVERSITY', 'مركزي شامل'
        BRANCH = 'BRANCH', 'فرع سكني محدد'
        BUILDING = 'BUILDING', 'مبنى سكني محدد'

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='role_assignments')
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='user_assignments')
    scope_type = models.CharField(max_length=20, choices=ScopeType.choices, default=ScopeType.UNIVERSITY)
    branch = models.ForeignKey(
        'governance.HousingBranch',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='scoped_users',
    )
    building = models.ForeignKey(
        'housing.Building',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='scoped_users',
    )
    is_primary = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)
    assigned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='granted_role_assignments',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_primary', 'id']


class PasswordResetRequest(models.Model):
    ref_code = models.CharField(max_length=30, unique=True)
    identifier = models.CharField(max_length=60, db_index=True)
    phone = models.CharField(max_length=30)
    target_authority = models.CharField(max_length=40, default='ALL')
    note = models.CharField(max_length=255, blank=True)
    target_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    student = models.ForeignKey('saar.Student', on_delete=models.SET_NULL, null=True, blank=True)
    resolved = models.BooleanField(default=False, db_index=True)
    resolved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_password_requests',
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def title(self) -> str:
        name = self.student.full_name if self.student else (self.target_user.full_name if self.target_user else self.identifier)
        return f'طلب استعادة كلمة المرور: {name} ({self.identifier}) [{self.ref_code}]'

    @property
    def can_reset(self) -> bool:
        return bool(self.target_user or self.student)
