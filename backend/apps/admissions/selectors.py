"""
Live Database Selectors for the Student Portal (`p` and `p.journey` State Machine)
and 8-Stage Sequential Pipeline. Zero mock JSON — 100% SQLite/PostgreSQL ORM queries!
"""
from apps.admissions.models import Document, HousingApplication, WaitlistEntry
from apps.core.models import SystemConfiguration
from apps.governance.models import Announcement, HousingYear
from apps.housing.models import Asset, Residence
from apps.saar.models import Guardian, Student


PIPELINE_STEPS = [
    {'step': 1, 'title': 'سار والتسجيل'},
    {'step': 2, 'title': 'تدقيق الهوية'},
    {'step': 3, 'title': 'المفاضلة'},
    {'step': 4, 'title': 'الفحص الطبي'},
    {'step': 5, 'title': 'الموافقة الأمنية'},
    {'step': 6, 'title': 'حافظة سار'},
    {'step': 7, 'title': 'القبول النهائي'},
    {'step': 8, 'title': 'السرير والإقامة'},
]


def build_student_portal_payload(user) -> dict:
    current_year = HousingYear.objects.filter(status=HousingYear.Status.OPEN).first() or HousingYear.objects.first()
    student = Student.objects.filter(user=user).select_related('eligible_branch').first()
    if not student:
        student = Student.objects.filter(university_id=user.username).select_related('eligible_branch').first()

    if not student:
        return {
            'student': {
                'university_id': user.username,
                'full_name': user.full_name,
                'branch_name': 'فرع سكن الطلاب',
                'is_female': False,
            },
            'application': None,
            'residency': None,
            'previous_residency': None,
            'journey': {
                'freshmen_window_open': True,
                'renewal_window_open': True,
                'can_apply_freshman': True,
                'can_apply_renewal': False,
                'is_rejected': False,
                'is_waitlisted': False,
                'show_vouchers': False,
                'can_appeal': False,
                'is_pending_checkin': False,
                'is_active_resident': False,
                'can_withdraw': False,
            },
            'notifications': [],
            'announcements': [],
        }

    acad = student.academic_records.order_by('-fetched_at').first()
    guardian = student.guardians.filter(role_type=Guardian.RoleType.GUARDIAN, is_active=True).first()
    proxy = student.guardians.filter(role_type=Guardian.RoleType.PROXY, is_active=True).first()

    student_dict = {
        'id': student.id,
        'university_id': student.university_id,
        'national_id': student.national_id,
        'full_name': student.full_name,
        'gender': student.get_gender_display(),
        'is_female': student.is_female,
        'phone': student.phone,
        'email': student.email or user.email,
        'governorate': student.governorate,
        'address': student.permanent_address or student.governorate,
        'has_local_first_degree_relative': student.has_local_first_degree_relative,
        'local_relative_details': student.local_relative_details,
        'blood_type': student.blood_type,
        'special_needs_notes': student.special_needs_notes,
        'pending_guardian_update': student.pending_guardian_update,
        'college': acad.college if acad else '-',
        'department': acad.department if acad else '',
        'major': acad.major if acad else '-',
        'level': acad.level if acad else '-',
        'gpa': acad.gpa if acad else 0,
        'enrollment_status': acad.enrollment_status if acad else 'مقيد منتظم',
        'transcript_status': acad.transcript_status if acad else 'ناجح ومنقول',
        'branch_name': student.eligible_branch.name if student.eligible_branch else 'فرع سكن الطلاب',
        'guardian_name': guardian.full_name if guardian else '',
        'guardian_relationship': guardian.relationship if guardian else 'أب',
        'guardian_phone': guardian.phone if guardian else '',
        'proxy_name': proxy.full_name if proxy else '',
        'proxy_phone': proxy.phone if proxy else '',
    }

    cur_app_obj = (
        HousingApplication.objects.filter(student=student, academic_year=current_year)
        .select_related('branch', 'academic_year', 'academic_snapshot', 'admission_result__batch', 'bonus_criterion')
        .prefetch_related('documents__versions', 'vouchers', 'status_history')
        .order_by('-id')
        .first()
    ) if current_year else None

    cur_res_obj = (
        Residence.objects.filter(student=student, academic_year=current_year)
        .select_related('building', 'room', 'bed', 'academic_year')
        .order_by('-id')
        .first()
    ) if current_year else None

    prev_res_obj = (
        Residence.objects.filter(student=student)
        .exclude(academic_year=current_year)
        .select_related('building', 'room', 'bed', 'academic_year')
        .order_by('-id')
        .first()
    )

    app_dict = None
    waitlist_dict = None
    if cur_app_obj:
        docs_list = []
        returned_docs = []
        for d in cur_app_obj.documents.all():
            av = d.active_version
            d_item = {
                'id': d.id,
                'title': d.title,
                'doc_type': d.doc_type,
                'status': d.status,
                'status_display': d.get_status_display(),
                'reject_reason': d.reject_reason,
                'version': d.version,
                'active_version': av,
            }
            docs_list.append(d_item)
            if d.status in {Document.Status.REJECTED, Document.Status.REQUIRED_EXTRA}:
                returned_docs.append(d_item)

        vouchers_list = [
            {
                'id': v.id,
                'hafitha_number': v.hafitha_number,
                'amount': v.amount,
                'status': v.status,
                'status_display': v.get_status_display(),
                'expires_at': v.expires_at.strftime('%Y/%m/%d %H:%M') if v.expires_at else '',
                'saar_transaction_ref': v.saar_transaction_ref,
                'exception_receipt_notes': v.exception_receipt_notes,
                'has_exception_receipt': bool(v.exception_receipt),
            }
            for v in cur_app_obj.vouchers.all()
        ]
        med = cur_app_obj.medical_record
        sec = cur_app_obj.security_record
        adm_res = getattr(cur_app_obj, 'admission_result', None)
        adm_batch = adm_res.batch if (adm_res and adm_res.batch_id) else None
        sys_cfg = SystemConfiguration.get_solo()
        res_cert_item = next((d for d in docs_list if d['doc_type'] == 'RESIDENCE_CERT'), None)
        needs_res_cert = (
            sys_cfg.residence_cert_timing == SystemConfiguration.ResidenceCertTiming.AFTER_MERIT
            and cur_app_obj.merit_approved
            and cur_app_obj.status not in {HousingApplication.Status.FINAL_APPROVED, HousingApplication.Status.BED_ALLOCATED}
            and (res_cert_item is None or res_cert_item['status'] in {Document.Status.REJECTED, Document.Status.REQUIRED_EXTRA} or res_cert_item['version'] == 0)
        )
        app_dict = {
            'id': cur_app_obj.id,
            'application_number': cur_app_obj.application_number,
            'academic_year_name': cur_app_obj.academic_year.name,
            'application_type': cur_app_obj.application_type,
            'application_type_display': cur_app_obj.get_application_type_display(),
            'status': cur_app_obj.status,
            'status_display': cur_app_obj.get_status_display(),
            'current_step': cur_app_obj.current_step,
            'branch_name': cur_app_obj.branch.name,
            'merit_score': cur_app_obj.merit_score,
            'score_distance': cur_app_obj.score_distance,
            'score_gpa': cur_app_obj.score_gpa,
            'score_college': cur_app_obj.score_college,
            'score_system': cur_app_obj.score_system,
            'score_bonus': cur_app_obj.score_bonus,
            'bonus_criterion_name': cur_app_obj.bonus_criterion.name if cur_app_obj.bonus_criterion else '',
            'has_merit_breakdown': bool(cur_app_obj.merit_score and float(cur_app_obj.merit_score) > 0),
            'rank_position': adm_res.rank_position if (adm_res and adm_res.rank_position < 9999) else None,
            'outcome_code': adm_res.outcome if adm_res else '',
            'batch_cutoff': adm_batch.cutoff_score if adm_batch else None,
            'batch_waitlist_cutoff': adm_batch.waitlist_cutoff_score if adm_batch else None,
            'batch_seats': adm_batch.available_freshmen_seats if adm_batch else None,
            'batch_total_candidates': adm_batch.total_candidates if adm_batch else None,
            'residence_cert': res_cert_item,
            'needs_residence_cert': needs_res_cert,
            'rejection_reason': cur_app_obj.rejection_reason,
            'documents': docs_list,
            'returned_docs': returned_docs,
            'has_returned_docs': bool(returned_docs),
            'medical_hospital': med.hospital_name if med else 'مستشفى الكويت الجامعي',
            'medical_status_display': med.get_status_display() if med else (
                'بانتظار الإحالة بعد المفاضلة' if not cur_app_obj.merit_approved else 'محال بانتظار قرار المستشفى'
            ),
            'security_status_display': sec.get_status_display() if sec else (
                'بانتظار اجتياز الفحص الطبي' if not cur_app_obj.gate_status['med_ok'] else 'محال بانتظار قرار الحرس الجامعي'
            ),
            'vouchers': vouchers_list,
            'status_history': [
                {
                    'to_status_display': h.to_status_display,
                    'changed_at': h.changed_at.strftime('%Y-%m-%d %H:%M'),
                    'reason': h.reason,
                }
                for h in cur_app_obj.status_history.all()[:10]
            ],
        }
        wl = WaitlistEntry.objects.filter(application=cur_app_obj, is_active=True).first()
        if wl:
            waitlist_dict = {
                'id': wl.id,
                'rank': wl.rank,
                'status': wl.status,
                'deadline_label': wl.response_deadline.strftime('%Y/%m/%d %H:%M') if wl.response_deadline else '24 ساعة',
            }

    res_dict = None
    personal_items = []
    if cur_res_obj:
        active_card = cur_res_obj.cards.order_by('-id').first()
        res_dict = {
            'id': cur_res_obj.id,
            'academic_year': cur_res_obj.academic_year.name,
            'building_name': cur_res_obj.building.name,
            'room_number': cur_res_obj.room.room_number,
            'bed_number': cur_res_obj.bed.bed_number,
            'status': cur_res_obj.status,
            'status_display': cur_res_obj.get_status_display(),
            'card': {
                'card_number': active_card.card_number if active_card else f'CARD-{cur_res_obj.id:04d}',
                'barcode': active_card.student_barcode if active_card else student.university_id,
                'custom_title': 'بطاقة إقامة سكنية جامعية',
                'digital_card_enabled': current_year.digital_card_enabled if current_year else True,
            },
            'checkin': cur_res_obj.checkin_record,
        }
        personal_items = list(cur_res_obj.personal_items.values('id', 'item_name', 'serial_or_description', 'is_cleared_for_exit'))

    prev_res_dict = None
    if prev_res_obj:
        prev_res_dict = {
            'id': prev_res_obj.id,
            'academic_year': prev_res_obj.academic_year.name,
            'building_name': prev_res_obj.building.name,
            'room_number': prev_res_obj.room.room_number,
            'bed_number': prev_res_obj.bed.bed_number,
        }

    custody_items = [
        {'id': a.id, 'item_name': a.item_name, 'item_code': a.item_code, 'status_display': a.get_status_display()}
        for a in Asset.objects.filter(student=student)
    ]
    violations_list = [
        {
            'id': v.id,
            'violation_type': v.violation_type,
            'fine_amount': v.fine_amount,
            'settlement_status': v.settlement_status,
            'settlement_status_display': v.get_settlement_status_display(),
        }
        for v in student.violations.all()
    ]
    unsettled_cnt = sum(1 for v in violations_list if v['settlement_status'] == 'UNSETTLED')
    unreturned_cnt = Asset.objects.filter(student=student, status=Asset.Status.ASSIGNED_STUDENT).count()

    leaves_list = [
        {
            'id': lv.id,
            'leave_type': lv.leave_type,
            'start_date': lv.start_date.strftime('%Y-%m-%d'),
            'end_date': lv.end_date.strftime('%Y-%m-%d'),
            'destination': lv.destination,
            'reason': lv.reason,
            'guardian_verified': lv.guardian_verified,
            'guardian_verification_note': lv.guardian_verification_note,
            'status': lv.status,
            'status_display': lv.get_status_display(),
        }
        for lv in student.leaves.all()
    ]
    permits_list = [
        {
            'id': pm.id,
            'permit_date': pm.permit_date.strftime('%Y-%m-%d'),
            'expected_return_time': pm.expected_return_time,
            'reason': pm.reason,
            'qr_token': pm.qr_token,
            'status': pm.status,
            'status_display': pm.get_status_display(),
        }
        for pm in student.late_permits.all()
    ]
    transfers_list = [
        {
            'id': tr.id,
            'target_label': f'{tr.target_building.name} - غرفة {tr.target_room.room_number} - سرير {tr.target_bed.bed_number}',
            'reason': tr.reason,
            'status': tr.status,
            'status_display': tr.get_status_display(),
        }
        for tr in (cur_res_obj.transfers.select_related('target_building', 'target_room', 'target_bed').all() if cur_res_obj else [])
    ]
    hosting_list = [
        {
            'id': h.id,
            'guest_full_name': h.guest_full_name,
            'guest_university_id': h.guest_university_id,
            'justification': h.justification,
            'status': h.status,
            'status_display': h.get_status_display(),
        }
        for h in (cur_res_obj.hosted_guests.all() if cur_res_obj else [])
    ]
    appeals_list = [
        {
            'id': ap.id,
            'appeal_type_display': ap.get_appeal_type_display(),
            'statement': ap.student_statement,
            'status': ap.status,
            'status_display': ap.get_status_display(),
            'decision_reason': ap.decision_reason,
        }
        for ap in student.appeals.all()
    ]
    attendance_list = [
        {
            'date': ar.date.strftime('%Y-%m-%d'),
            'shift_name': ar.shift_name,
            'status_display': ar.get_status_display(),
        }
        for ar in student.attendance_records.all()[:20]
    ]
    card_loss_list = [
        {
            'id': c.id,
            'loss_type': 'بلاغ فقدان / استبدال بطاقة',
            'card_number': c.card_number,
            'reason': c.cancellation_reason,
            'status_display': c.get_status_display(),
        }
        for c in (cur_res_obj.cards.exclude(status='ACTIVE') if cur_res_obj else [])
    ]

    app_st = (app_dict or {}).get('status', '')
    is_rejected = app_st in {'REJECTED', 'INELIGIBLE'}
    has_doc_rejection = (app_st == 'DOCS_RETURNED') or bool(app_dict and app_dict['has_returned_docs'])
    can_submit_new_appeal = is_rejected or has_doc_rejection or bool(violations_list)
    is_waitlisted = (app_st == 'WAITLISTED') or bool(waitlist_dict)
    has_unpaid_voucher = bool(app_dict and any(v['status'] != 'PAID' for v in app_dict['vouchers']))

    deadline_title, deadline_label, deadline_url, deadline_btn = '', '', '', ''
    if app_dict and app_dict['has_returned_docs']:
        deadline_title, deadline_label, deadline_url, deadline_btn = (
            'مهلة استكمال الوثائق أو التظلم', '48 ساعة لإرفاق المستند المطلوب', '/student/clearance/', 'رفع الوثيقة'
        )
    elif has_unpaid_voucher:
        deadline_title, deadline_label, deadline_url, deadline_btn = (
            'مهلة سداد حافظة سار', '72 ساعة قبل انتهاء صلاحية الحافظة', '/student/vouchers/', 'سداد الحافظة'
        )
    elif is_rejected:
        deadline_title, deadline_label, deadline_url, deadline_btn = (
            'مهلة التظلم الرسمي', '5 أيام عمل من تاريخ قرار الرفض', '/student/appeals/', 'تقديم تظلم'
        )

    freshmen_open = bool(current_year and current_year.freshmen_portal_open)
    renewal_open = bool(current_year and current_year.renewal_portal_open)

    journey = {
        'freshmen_window_open': freshmen_open,
        'renewal_window_open': renewal_open,
        'has_application': bool(app_dict),
        'has_previous_residency': bool(prev_res_dict),
        'can_apply_freshman': (not app_dict) and (not prev_res_dict) and (not res_dict),
        'can_apply_renewal': (not app_dict) and bool(prev_res_dict) and (not res_dict),
        'is_rejected': is_rejected,
        'has_doc_rejection': has_doc_rejection,
        'can_submit_new_appeal': can_submit_new_appeal,
        'is_waitlisted': is_waitlisted,
        'show_vouchers': bool(app_dict and (app_dict['vouchers'] or app_dict['current_step'] >= 6)),
        'can_appeal': can_submit_new_appeal or bool(appeals_list),
        'is_pending_checkin': bool(res_dict and res_dict['status'] == Residence.Status.PENDING_CHECKIN),
        'is_active_resident': bool(res_dict and res_dict['status'] == Residence.Status.ACTIVE),
        'can_withdraw': bool(app_dict and (not res_dict) and app_st not in {'REJECTED', 'INELIGIBLE', 'WITHDRAWN', 'BED_ALLOCATED'}),
        'deadline_title': deadline_title,
        'deadline_label': deadline_label,
        'deadline_action_url': deadline_url,
        'deadline_action_text': deadline_btn,
    }

    notifs_qs = student.notifications.all()[:15]
    notifs_list = [
        {
            'id': n.id,
            'title': n.title,
            'message': n.message,
            'is_read': n.is_read,
            'created_at': n.created_at.strftime('%Y-%m-%d %H:%M'),
        }
        for n in notifs_qs
    ]
    anns_list = [
        {
            'id': a.id,
            'title': a.title,
            'content': a.content,
            'priority_display': a.priority_display,
        }
        for a in Announcement.objects.filter(status=Announcement.Status.PUBLISHED)[:8]
    ]

    return {
        'student': student_dict,
        'application': app_dict,
        'residency': res_dict,
        'previous_residency': prev_res_dict,
        'waitlist_entry': waitlist_dict,
        'journey': journey,
        'leaves': leaves_list,
        'late_permits': permits_list,
        'personal_items': personal_items,
        'hosting_requests': hosting_list,
        'transfer_requests': transfers_list,
        'custody_items': custody_items,
        'violations': violations_list,
        'appeals': appeals_list,
        'attendance_records': attendance_list,
        'card_loss_reports': card_loss_list,
        'eviction_readiness': {
            'fines_clear': unsettled_cnt == 0,
            'unsettled_fines_count': unsettled_cnt,
            'custody_clear': unreturned_cnt == 0,
            'unreturned_custody_count': unreturned_cnt,
        },
        'notifications': notifs_list,
        'announcements': anns_list,
    }
