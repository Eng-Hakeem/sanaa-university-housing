from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import models


class AuditLog(models.Model):
    """Immutable Audit Trail (UC #42 — deletion/modification strictly forbidden)."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    user_role = models.CharField(max_length=80, blank=True)
    action = models.CharField(max_length=80, db_index=True)
    model_name = models.CharField(max_length=80, blank=True)
    object_id = models.CharField(max_length=60, blank=True)
    details = models.TextField()
    reason = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    branch = models.ForeignKey('governance.HousingBranch', on_delete=models.SET_NULL, null=True, blank=True)
    academic_year = models.ForeignKey('governance.HousingYear', on_delete=models.SET_NULL, null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-timestamp', '-id']

    def get_action_display(self) -> str:
        return self.action

    def delete(self, *args, **kwargs):
        raise PermissionDenied('سجل التدقيق الرقابي غير قابل للحذف نهائياً.')


class SensitiveAccessLog(models.Model):
    """Tracks viewing of female student records/documents & confidential contacts."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    user_role = models.CharField(max_length=80, blank=True)
    category = models.CharField(max_length=80, default='FEMALE_STUDENT_FILE')
    student = models.ForeignKey('saar.Student', on_delete=models.SET_NULL, null=True, blank=True)
    target_model = models.CharField(max_length=80, default='HousingApplication')
    target_object_id = models.CharField(max_length=60, blank=True)
    access_purpose = models.CharField(max_length=255)
    branch = models.ForeignKey('governance.HousingBranch', on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    accessed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-accessed_at', '-id']


class Notification(models.Model):
    recipient_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications',
    )
    student = models.ForeignKey(
        'saar.Student',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications',
    )
    notification_type = models.CharField(max_length=40, default='WORKFLOW_UPDATE')
    title = models.CharField(max_length=200)
    message = models.TextField()
    related_model = models.CharField(max_length=80, blank=True)
    related_object_id = models.CharField(max_length=60, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']


class SystemConfiguration(models.Model):
    """
    Multi-University Singleton Configuration:
    Allows deploying the platform to ANY university housing authority out of the box.
    """
    class ResidenceCertTiming(models.TextChoices):
        AFTER_MERIT = 'AFTER_MERIT', 'بعد القبول المبدئي بالمفاضلة (موصى به — للمقبولين مبدئياً فقط)'
        AT_SUBMISSION = 'AT_SUBMISSION', 'وقت التقديم الأولي (إلزامي لجميع المتقدمين)'
        OPTIONAL = 'OPTIONAL', 'اختيارية / عند الطلب فقط'

    university_name = models.CharField(max_length=160, default='جامعة صنعاء')
    housing_department_name = models.CharField(max_length=160, default='إدارة السكن الجامعي')
    host_city_name = models.CharField(max_length=100, default='أمانة العاصمة')
    residence_cert_timing = models.CharField(
        max_length=25,
        choices=ResidenceCertTiming.choices,
        default=ResidenceCertTiming.AFTER_MERIT,
    )
    setup_completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(id=1)
        return obj

    @property
    def needs_initial_setup(self) -> bool:
        from apps.governance.models import HousingBranch
        return (not self.setup_completed) and (not HousingBranch.objects.exists())


class IssuedOfficialDocument(models.Model):
    reference_number = models.CharField(max_length=50, unique=True)
    doc_category = models.CharField(max_length=40, default='admission')
    student = models.ForeignKey('saar.Student', on_delete=models.CASCADE, related_name='official_documents')
    residency = models.ForeignKey('housing.Residence', on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-issued_at', '-id']
