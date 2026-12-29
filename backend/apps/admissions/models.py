import os
from django.conf import settings
from django.db import models


class HousingApplication(models.Model):
    class AppType(models.TextChoices):
        FRESHMAN = 'FRESHMAN', 'طالب مستجد'
        RENEWAL = 'RENEWAL', 'تجديد سنوي (قدامى)'
        HOSTING = 'HOSTING', 'استضافة محولة'

    class Channel(models.TextChoices):
        PORTAL = 'PORTAL', 'بوابة الويب / التطبيق'
        STAFF = 'STAFF', 'تقديم حضوري عبر الموظف'

    class Status(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'بانتظار تدقيق الوثائق والهوية'
        DOCS_RETURNED = 'DOCS_RETURNED', 'معاد لاستكمال الوثائق'
        DOCS_VERIFIED = 'DOCS_VERIFIED', 'موثق الهوية وبانتظار المفاضلة'
        REVIEW_REQUIRED = 'REVIEW_REQUIRED', 'بانتظار مطابقة القيد مع سار'
        MERIT_APPROVED = 'MERIT_APPROVED', 'مقبول مبدئياً ومحول للفحص الطبي'
        WAITLISTED = 'WAITLISTED', 'قائمة الانتظار'
        MEDICAL_REVIEW_REQUIRED = 'MEDICAL_REVIEW_REQUIRED', 'مطلوب استكمال فحص طبي'
        SECURITY_PENDING = 'SECURITY_PENDING', 'محول للموافقة الأمنية'
        PAYMENT_PENDING = 'PAYMENT_PENDING', 'بانتظار سداد حافظة سار'
        READY_FOR_FINAL = 'READY_FOR_FINAL', 'جاهز لاعتماد القبول النهائي'
        FINAL_APPROVED = 'FINAL_APPROVED', 'مقبول نهائياً وبانتظار تخصيص السرير'
        BED_ALLOCATED = 'BED_ALLOCATED', 'تم تخصيص السرير والإقامة'
        INELIGIBLE = 'INELIGIBLE', 'غير مستوفٍ لشروط الأهلية'
        REJECTED = 'REJECTED', 'مرفوض'
        WITHDRAWN = 'WITHDRAWN', 'منسحب بطلب الطالب'

    application_number = models.CharField(max_length=40, unique=True, db_index=True)
    application_type = models.CharField(max_length=20, choices=AppType.choices, default=AppType.FRESHMAN)
    submission_channel = models.CharField(max_length=20, choices=Channel.choices, default=Channel.PORTAL)
    academic_year = models.ForeignKey('governance.HousingYear', on_delete=models.CASCADE, related_name='applications')
    application_period = models.ForeignKey(
        'governance.ApplicationPeriod',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    branch = models.ForeignKey('governance.HousingBranch', on_delete=models.CASCADE, related_name='applications')
    student = models.ForeignKey('saar.Student', on_delete=models.CASCADE, related_name='applications')
    academic_snapshot = models.ForeignKey(
        'saar.AcademicRecord',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='applications',
    )
    status = models.CharField(max_length=35, choices=Status.choices, default=Status.SUBMITTED, db_index=True)
    merit_approved = models.BooleanField(default=False)
    merit_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    score_distance = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    score_gpa = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    score_college = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    score_system = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    bonus_criterion = models.ForeignKey(
        'governance.MeritBonusCriterion',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='applications',
    )
    score_bonus = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    saar_review_notes = models.CharField(max_length=255, blank=True)
    rejection_reason = models.TextField(blank=True)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-submitted_at', '-id']
        indexes = [
            models.Index(fields=['branch', 'status']),
            models.Index(fields=['academic_year', 'branch', 'application_type']),
            models.Index(fields=['-merit_score', '-id']),
        ]

    def __str__(self):
        return f'{self.application_number} - {self.student.full_name}'

    # Template convenience properties
    @property
    def student_name(self) -> str:
        return self.student.full_name

    @property
    def student_university_id(self) -> str:
        return self.student.university_id

    @property
    def gender(self) -> str:
        return self.student.get_gender_display()

    @property
    def phone(self) -> str:
        return self.student.phone

    @property
    def governorate(self) -> str:
        return self.student.governorate

    @property
    def address(self) -> str:
        return self.student.permanent_address or self.student.governorate

    @property
    def blood_type(self) -> str:
        return self.student.blood_type

    @property
    def college(self) -> str:
        return self.academic_snapshot.college if self.academic_snapshot else '-'

    @property
    def department(self) -> str:
        return self.academic_snapshot.department if self.academic_snapshot else ''

    @property
    def major(self) -> str:
        return self.academic_snapshot.major if self.academic_snapshot else '-'

    @property
    def level(self) -> str:
        return self.academic_snapshot.level if self.academic_snapshot else '-'

    @property
    def gpa(self):
        return self.academic_snapshot.gpa if self.academic_snapshot else 0

    @property
    def study_system(self) -> str:
        return self.academic_snapshot.study_system if self.academic_snapshot else 'GENERAL'

    @property
    def enrollment_status(self) -> str:
        return self.academic_snapshot.enrollment_status if self.academic_snapshot else 'مقيد منتظم'

    @property
    def transcript_status(self) -> str:
        return self.academic_snapshot.transcript_status if self.academic_snapshot else 'ناجح ومنقول'

    @property
    def _guardian_obj(self):
        return self.student.guardians.filter(role_type='GUARDIAN', is_active=True).first()

    @property
    def _proxy_obj(self):
        return self.student.guardians.filter(role_type='PROXY', is_active=True).first()

    @property
    def guardian_name(self) -> str:
        g = self._guardian_obj
        return g.full_name if g else ''

    @property
    def guardian_relationship(self) -> str:
        g = self._guardian_obj
        return g.relationship if g else 'أب'

    @property
    def guardian_phone(self) -> str:
        g = self._guardian_obj
        return g.phone if g else ''

    @property
    def guardian_national_id(self) -> str:
        g = self._guardian_obj
        return g.national_id if g else ''

    @property
    def proxy_name(self) -> str:
        p = self._proxy_obj
        return p.full_name if p else ''

    @property
    def proxy_relationship(self) -> str:
        p = self._proxy_obj
        return p.relationship if p else ''

    @property
    def proxy_phone(self) -> str:
        p = self._proxy_obj
        return p.phone if p else ''

    @property
    def medical_record(self):
        return self.medical_exams.filter(is_current=True).first()

    @property
    def medical_case(self):
        return self.medical_record

    @property
    def security_record(self):
        return self.security_approvals.filter(is_current=True).first()

    @property
    def hafitha_record(self):
        return self.vouchers.order_by('-id').first()

    @property
    def residence_cert_doc(self):
        for d in self.documents.all():
            if d.doc_type == 'RESIDENCE_CERT':
                return d
        return None

    @property
    def gate_status(self) -> dict:
        docs = list(self.documents.all())
        identity_docs = [d for d in docs if d.doc_type != 'RESIDENCE_CERT']
        res_cert = next((d for d in docs if d.doc_type == 'RESIDENCE_CERT'), None)
        docs_ok = bool(identity_docs) and all(d.status == Document.Status.APPROVED for d in identity_docs)
        if self.application_type == self.AppType.RENEWAL and not identity_docs:
            docs_ok = True
        res_cert_ok = (res_cert is None) or (res_cert.status == Document.Status.APPROVED)
        merit_ok = self.merit_approved or self.application_type == self.AppType.RENEWAL
        med = self.medical_record
        rd = getattr(self, 'renewal_detail', None)
        if self.application_type == self.AppType.RENEWAL and (not rd or not rd.requires_medical_recheck):
            med_ok = True
        else:
            med_ok = bool(med and med.status in {'FIT', 'FIT_CONDITIONAL'})
        sec = self.security_record
        if self.application_type == self.AppType.RENEWAL and (not rd or not rd.requires_security_recheck):
            sec_ok = True
        else:
            sec_ok = bool(sec and sec.status == 'APPROVED')
        haf = self.hafitha_record
        payment_ok = bool(haf and haf.status == 'PAID')
        return {
            'docs_ok': docs_ok,
            'res_cert_ok': res_cert_ok,
            'merit_ok': merit_ok,
            'med_ok': med_ok,
            'sec_ok': sec_ok,
            'payment_ok': payment_ok,
            'ready': docs_ok and res_cert_ok and merit_ok and med_ok and sec_ok and payment_ok,
        }

    @property
    def current_step(self) -> int:
        if self.status == self.Status.BED_ALLOCATED or hasattr(self, 'residency'):
            return 8
        if self.status == self.Status.FINAL_APPROVED:
            return 7
        g = self.gate_status
        if g['ready']:
            return 7
        if g['sec_ok']:
            return 6
        if g['med_ok']:
            return 5
        if g['merit_ok']:
            return 4
        if g['docs_ok']:
            return 3
        return 2


class RenewalApplicationDetail(models.Model):
    application = models.OneToOneField(
        HousingApplication,
        on_delete=models.CASCADE,
        related_name='renewal_detail',
    )
    previous_residency = models.ForeignKey(
        'housing.Residence',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='renewal_applications',
    )
    previous_behavior_clear = models.BooleanField(default=True)
    previous_fines_clear = models.BooleanField(default=True)
    previous_custody_clear = models.BooleanField(default=True)
    requires_medical_recheck = models.BooleanField(default=False)
    medical_recheck_reason = models.CharField(max_length=255, blank=True)
    requires_security_recheck = models.BooleanField(default=False)
    security_recheck_reason = models.CharField(max_length=255, blank=True)
    prefer_same_room = models.BooleanField(default=True)


class ApplicationStatusHistory(models.Model):
    application = models.ForeignKey(HousingApplication, on_delete=models.CASCADE, related_name='status_history')
    from_status = models.CharField(max_length=40, blank=True)
    to_status = models.CharField(max_length=40)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    actor_role = models.CharField(max_length=80, blank=True)
    reason = models.TextField(blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-changed_at', '-id']

    @property
    def to_status_display(self) -> str:
        return dict(HousingApplication.Status.choices).get(self.to_status, self.to_status)


class Document(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'بانتظار المراجعة'
        APPROVED = 'APPROVED', 'معتمد ومطابق'
        REJECTED = 'REJECTED', 'مرفوض — مطلوب إعادة الرفع'
        REQUIRED_EXTRA = 'REQUIRED_EXTRA', 'مستند إضافي مطلوب'

    application = models.ForeignKey(HousingApplication, on_delete=models.CASCADE, related_name='documents')
    doc_type = models.CharField(max_length=40, default='ID_FRONT')
    title = models.CharField(max_length=160)
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.PENDING)
    reject_reason = models.CharField(max_length=255, blank=True)
    is_sensitive = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    @property
    def active_version(self):
        return self.versions.filter(is_current=True).order_by('-version_number').first()

    @property
    def version(self) -> int:
        av = self.active_version
        return av.version_number if av else 0

    @property
    def uploaded_at(self) -> str:
        av = self.active_version
        return av.uploaded_at.isoformat() if av else ''


class DocumentVersion(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='versions')
    version_number = models.PositiveIntegerField(default=1)
    file = models.FileField(upload_to='application_docs/%Y/%m/')
    original_filename = models.CharField(max_length=200, blank=True)
    mime_type = models.CharField(max_length=80, default='image/jpeg')
    file_size_bytes = models.PositiveIntegerField(default=0)
    is_current = models.BooleanField(default=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_doc_versions',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-version_number', '-id']

    @property
    def is_image(self) -> bool:
        ext = os.path.splitext(self.original_filename or self.file.name)[1].lower()
        return self.mime_type.startswith('image/') or ext in {'.jpg', '.jpeg', '.png', '.webp', '.svg'}


class RankingBatch(models.Model):
    academic_year = models.ForeignKey('governance.HousingYear', on_delete=models.CASCADE)
    branch = models.ForeignKey('governance.HousingBranch', on_delete=models.CASCADE)
    admission_policy = models.ForeignKey('governance.AdmissionPolicy', on_delete=models.SET_NULL, null=True)
    batch_number = models.PositiveIntegerField(default=1)
    available_freshmen_seats = models.PositiveIntegerField(default=320)
    total_candidates = models.PositiveIntegerField(default=0)
    accepted_count = models.PositiveIntegerField(default=0)
    waitlisted_count = models.PositiveIntegerField(default=0)
    rejected_count = models.PositiveIntegerField(default=0)
    ineligible_count = models.PositiveIntegerField(default=0)
    cutoff_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    waitlist_cutoff_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    is_final_locked = models.BooleanField(default=True)
    execution_ms = models.PositiveIntegerField(default=0)
    executed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    executed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-executed_at']


class AdmissionResult(models.Model):
    application = models.OneToOneField(HousingApplication, on_delete=models.CASCADE, related_name='admission_result')
    batch = models.ForeignKey(RankingBatch, on_delete=models.SET_NULL, null=True, blank=True, related_name='results')
    is_eligible = models.BooleanField(default=True)
    rank_position = models.PositiveIntegerField(default=1, db_index=True)
    total_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    outcome = models.CharField(max_length=30, default='PROVISIONALLY_ACCEPTED')
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    decided_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['rank_position', '-total_score']


class WaitlistEntry(models.Model):
    class Status(models.TextChoices):
        WAITING = 'WAITING', 'في قائمة الانتظار'
        NOMINATED = 'NOMINATED', 'مرشح ضمن مهلة التأكيد'
        CONFIRMED = 'CONFIRMED', 'مؤكد الرغبة'
        DISPLACED = 'DISPLACED', 'مزاح لانتهاء المهلة / اعتذار'

    application = models.OneToOneField(HousingApplication, on_delete=models.CASCADE, related_name='waitlist_entry')
    academic_year = models.ForeignKey('governance.HousingYear', on_delete=models.CASCADE)
    branch = models.ForeignKey('governance.HousingBranch', on_delete=models.CASCADE)
    ranking_batch = models.ForeignKey(RankingBatch, on_delete=models.SET_NULL, null=True, blank=True)
    rank = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.WAITING)
    is_active = models.BooleanField(default=True)
    nominated_at = models.DateTimeField(null=True, blank=True)
    response_deadline = models.DateTimeField(null=True, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    displacement_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['rank', 'id']
        indexes = [
            models.Index(fields=['branch', 'status', 'is_active', 'rank']),
        ]
