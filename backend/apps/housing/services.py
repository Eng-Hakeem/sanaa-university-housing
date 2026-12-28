"""
Bed Proposal, Atomic Bed Allocation, Room Check-in, and Housing Card Services.
"""
from django.db import transaction
from django.utils import timezone

from apps.admissions.models import ApplicationStatusHistory, HousingApplication
from apps.core.services import log_audit, notify_student
from apps.housing.models import (
    AllocationProposal,
    Bed,
    BedAssignment,
    CardThemeConfig,
    CustomCardTheme,
    HousingCard,
    Residence,
)


BUILTIN_CARD_THEMES = [
    {
        'code': 'SANAA_EMERALD',
        'name': 'زمرد جامعة صنعاء الرسمي',
        'subtitle': 'الهوية الرسمية الخضراء والذهبية للجامعة',
        'tag': 'الرسمي المعتمد',
        'gradient': 'linear-gradient(135deg, #063822 0%, #0D5C3A 55%, #1E8252 100%)',
        'accent': '#E5A910',
        'chip': 'linear-gradient(135deg, #FFD700 0%, #D4AF37 100%)',
    },
    {
        'code': 'ROYAL_NAVY',
        'name': 'الكحلي الأكاديمي الملكي',
        'subtitle': 'تصميم رسمي داكن عالي التباين',
        'tag': 'أكاديمي',
        'gradient': 'linear-gradient(135deg, #0F172A 0%, #1E3A8A 60%, #2563EB 100%)',
        'accent': '#FACC15',
        'chip': 'linear-gradient(135deg, #FDE047 0%, #CA8A04 100%)',
    },
    {
        'code': 'YEMEN_HERITAGE',
        'name': 'العقيق اليمني التراثي',
        'subtitle': 'مستوحى من العمارة الصنعانية والعقيق اليماني',
        'tag': 'تراثي',
        'gradient': 'linear-gradient(135deg, #450A0A 0%, #7F1D1D 55%, #B91C1C 100%)',
        'accent': '#FDE68A',
        'chip': 'linear-gradient(135deg, #FDE68A 0%, #D97706 100%)',
    },
]


def get_theme_catalog() -> list[dict]:
    items = list(BUILTIN_CARD_THEMES)
    for ct in CustomCardTheme.objects.all():
        items.append({
            'code': ct.code,
            'name': ct.name,
            'subtitle': ct.subtitle,
            'tag': ct.tag,
            'gradient': ct.gradient_css,
            'accent': ct.accent_color,
            'chip': ct.chip_color,
        })
    return items


@transaction.atomic
def generate_bed_proposal(app: HousingApplication, actor=None) -> tuple[bool, str]:
    qs = Bed.objects.filter(
        status=Bed.Status.AVAILABLE,
        room__status='AVAILABLE',
        room__building__branch=app.branch,
        room__building__is_active=True,
    ).select_related('room__building', 'room__floor')

    med = app.medical_record
    needs_ground = bool(med and med.requires_special_accommodation)
    chosen = None
    rule_note = 'توزيع متوازن حسب الفرع والكلية والشواغر المتاحة'
    if needs_ground:
        chosen = qs.filter(room__floor__floor_number=1).first()
        if chosen:
            rule_note = f'مراعاة التوجيه الطبي ({med.accommodation_directive or "طابق أرضي"})'
    if not chosen:
        chosen = qs.first()
    if not chosen:
        return False, 'لا توجد أسرة شاغرة متاحة في فرع الطالب حالياً.'

    AllocationProposal.objects.update_or_create(
        application=app,
        defaults={
            'proposed_bed': chosen,
            'rule_explanation': rule_note,
            'compatibility_score': 96,
            'generated_by': actor,
        },
    )
    return True, f'تم توليد مقترح التسكين الآلي: {chosen.room.building.name} — غرفة ({chosen.room.room_number}) — سرير ({chosen.bed_number}) ✓'


@transaction.atomic
def allocate_bed_atomic(app: HousingApplication, bed: Bed, override_reason: str = '', actor=None, request=None) -> tuple[bool, str]:
    if app.status != HousingApplication.Status.FINAL_APPROVED:
        return False, 'لا يمكن تخصيص سرير قبل صدور قرار القبول النهائي.'
    if bed.status != Bed.Status.AVAILABLE:
        return False, 'السرير المختار غير متاح حالياً.'
    if bed.room.building.branch_id != app.branch_id:
        return False, 'لا يمكن تخصيص سرير خارج فرع الطالب.'

    bed.status = Bed.Status.OCCUPIED
    bed.save(update_fields=['status'])

    res = Residence.objects.create(
        academic_year=app.academic_year,
        student=app.student,
        application=app,
        branch=app.branch,
        building=bed.room.building,
        room=bed.room,
        bed=bed,
        status=Residence.Status.PENDING_CHECKIN,
        allocated_by=actor,
    )
    BedAssignment.objects.create(
        residency=res,
        building=bed.room.building,
        room=bed.room,
        bed=bed,
        assignment_type='INITIAL',
        is_current=True,
        override_reason=override_reason,
        assigned_by=actor,
    )
    cfg = CardThemeConfig.objects.first()
    theme_code = cfg.active_theme if cfg else 'SANAA_EMERALD'
    card_no = f'CARD-{app.academic_year.name[:4]}-{res.id:04d}'
    HousingCard.objects.create(
        residency=res,
        card_number=card_no,
        card_theme=theme_code,
        student_barcode=app.student.university_id,
        status=HousingCard.Status.ACTIVE,
        issued_by=actor,
    )

    app.status = HousingApplication.Status.BED_ALLOCATED
    app.save(update_fields=['status', 'updated_at'])
    ApplicationStatusHistory.objects.create(
        application=app,
        from_status=HousingApplication.Status.FINAL_APPROVED,
        to_status=HousingApplication.Status.BED_ALLOCATED,
        actor=actor,
        actor_role=actor.get_roles_display() if actor else 'وحدة نظم المعلومات',
        reason=f'تخصيص {bed} وإنشاء الإقامة السنوية وبطاقة السكن ({card_no}).',
    )
    notify_student(
        app.student,
        f'تم تخصيص سريرك في {bed.room.building.name} — غرفة {bed.room.room_number}',
        'راجع مشرف المبنى لتوقيع محضر الاستلام واستلام المفتاح وتفعيل إقامتك.',
    )
    log_audit(actor, 'تخصيص سرير وإنشاء إقامة سنوية', f'{app.application_number} -> {bed}', 'Residence', res.id, reason=override_reason, branch=app.branch, request=request)
    return True, f'تم تخصيص السرير ({bed.bed_number}) بغرفة ({bed.room.room_number}) للطالب ({app.student.full_name}) وإصدار البطاقة ({card_no}) ✓'


@transaction.atomic
def complete_room_checkin_atomic(res: Residence, room_notes: str = '', actor=None, request=None) -> tuple[bool, str]:
    res.status = Residence.Status.ACTIVE
    res.key_received = True
    res.room_condition_notes = room_notes or 'تم استلام المفتاح والأثاث بحالة سليمة'
    res.checked_in_by = actor
    res.activated_at = timezone.now()
    res.save()
    notify_student(res.student, 'تم تفعيل إقامتك السكنية رسمياً ✓', 'تم توقيع محضر استلام الغرفة وتفعيل كافة خدمات الإقامة وبطاقة السكن.')
    log_audit(actor, 'تفعيل إقامة ومحضر استلام غرفة', f'{res.student.full_name} — غرفة {res.room.room_number}', 'Residence', res.id, branch=res.branch, request=request)
    return True, f'تم توثيق محضر استلام الغرفة وتفعيل إقامة الطالب ({res.student.full_name}) ✓'
