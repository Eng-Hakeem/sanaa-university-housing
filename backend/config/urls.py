"""
Master URL Configuration — Wires all 73 Named Web Portal Routes + REST API v1 + Media/Static.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts import views as acc_views
from apps.admissions import views as adm_views
from apps.clearances import views as clr_views
from apps.core import apis as core_apis
from apps.core import views as core_views
from apps.governance import views as gov_views
from apps.operations import views as ops_views

urlpatterns = [
    path('django-admin/', admin.site.urls),

    # ==================== REST API v1 (Flutter Mobile App) ====================
    path('api/v1/health/', core_apis.api_health_view, name='api_health_ping'),
    path('api/v1/auth/login/', core_apis.api_login_view, name='api_student_login'),
    path('api/v1/auth/forgot-password/', core_apis.api_forgot_password_view, name='api_student_forgot_password'),
    path('api/v1/auth/change-password/', core_apis.api_change_password_view, name='api_student_change_password'),
    path('api/v1/auth/refresh/', TokenRefreshView.as_view(), name='api_token_refresh'),
    path('api/v1/student/dashboard/', core_apis.api_student_dashboard_view, name='api_student_dashboard'),
    path('api/v1/student/saar-preview/', core_apis.api_saar_preview_view, name='api_saar_preview'),
    path('api/v1/student/documents/<int:doc_id>/upload/', core_apis.api_student_doc_upload_view, name='api_student_document_upload'),
    path('api/v1/student/vouchers/<int:hafitha_id>/sync/', core_apis.api_student_voucher_sync_view, name='api_student_voucher_sync'),
    path('api/v1/student/leaves/', lambda r: core_apis.api_student_action_view(r, 'create_leave'), name='api_student_leave_create'),
    path('api/v1/student/late-permits/', lambda r: core_apis.api_student_action_view(r, 'create_late_permit'), name='api_student_late_permit_create'),
    path('api/v1/student/appeals/', lambda r: core_apis.api_student_action_view(r, 'submit_appeal'), name='api_student_appeal_create'),
    path('api/v1/student/hosting/', lambda r: core_apis.api_student_action_view(r, 'create_hosting'), name='api_student_hosting_create'),
    path('api/v1/student/transfers/', lambda r: core_apis.api_student_action_view(r, 'create_transfer'), name='api_student_transfer_create'),
    path('api/v1/student/personal-items/', lambda r: core_apis.api_student_action_view(r, 'add_personal_item'), name='api_student_personal_item_create'),
    path('api/v1/student/card-loss-report/', lambda r: core_apis.api_student_action_view(r, 'report_card_loss'), name='api_student_card_loss_report'),
    path('api/v1/student/notifications/<int:notif_id>/read/', core_apis.api_notification_read_view, name='api_notification_read'),
    path('api/v1/student/notifications/read-all/', core_apis.api_notification_read_view, name='api_notifications_read_all'),

    # ==================== Core, Analytics & Audit ====================
    path('', core_views.dashboard_view, name='dashboard'),
    path('setup-wizard/', core_views.setup_wizard_view, name='setup_wizard'),
    path('audit-log/', core_views.audit_log_view, name='audit_log'),
    path('reports/', core_views.reports_view, name='reports'),
    path('search/', core_views.global_search_view, name='global_search'),
    path('notifications/', core_views.notifications_view, name='notifications'),

    # ==================== Accounts & RBAC ====================
    path('accounts/login/', acc_views.login_view, name='login'),
    path('accounts/register/', acc_views.register_student_saar_view, name='register_student_saar'),
    path('accounts/quick-switch/', acc_views.quick_switch_role_view, name='quick_switch_role'),
    path('accounts/logout/', acc_views.logout_view, name='logout'),
    path('accounts/profile/', acc_views.profile_view, name='profile'),
    path('accounts/security/', acc_views.change_password_view, name='change_password'),
    path('accounts/users/', acc_views.users_list_view, name='users_list'),
    path('accounts/student-passwords/', acc_views.student_password_requests_view, name='student_password_requests'),

    # ==================== Governance & Facilities ====================
    path('governance/branches-eligibility/', gov_views.branches_list_view, name='branches_eligibility'),
    path('governance/branches/', gov_views.branches_list_view, name='branches_list'),
    path('governance/eligibility/', gov_views.eligibility_policies_view, name='eligibility_policies'),
    path('governance/academic-years/', gov_views.academic_years_view, name='academic_years'),
    path('governance/application-periods/', gov_views.application_periods_view, name='application_periods'),
    path('governance/policies/', gov_views.admission_policies_view, name='admission_policies'),
    path('governance/scoring-rules/', gov_views.scoring_rules_view, name='scoring_rules'),
    path('governance/facilities/', gov_views.buildings_list_view, name='facilities'),
    path('governance/buildings/', gov_views.buildings_list_view, name='buildings_list'),
    path('governance/rooms-beds/', gov_views.rooms_beds_list_view, name='rooms_beds_list'),
    path('governance/announcements/', gov_views.announcements_view, name='announcements'),
    path('governance/data-import/', gov_views.data_import_view, name='data_import'),

    # ==================== Admissions & Sequential Pipeline ====================
    path('students/<int:student_id>/', adm_views.student_full_detail_view, name='student_full_detail'),
    path('students/<int:student_id>/exclude-replace/', adm_views.exclude_or_replace_student_view, name='exclude_or_replace_student'),
    path('admissions/api/saar-lookup/', adm_views.saar_lookup_api_view, name='saar_lookup_api'),
    path('admissions/applications/', adm_views.applications_list_view, name='applications_list'),
    path('admissions/applications/create/', adm_views.create_application_view, name='create_application'),
    path('admissions/applications/<int:app_id>/', adm_views.application_detail_view, name='application_detail'),
    path('admissions/applications/<int:app_id>/resolve-saar/', adm_views.application_detail_view, name='resolve_saar_review'),
    path('admissions/applications/<int:app_id>/final-approve/', adm_views.issue_final_admission_view, name='issue_final_admission'),
    path('admissions/final-admission/', adm_views.final_admission_view, name='final_admission'),
    path('admissions/renewals/', adm_views.renewals_view, name='renewals'),
    path('admissions/documents/<int:doc_id>/verify/', adm_views.verify_document_view, name='verify_document'),
    path('admissions/documents/<int:doc_id>/upload/', adm_views.upload_document_version_view, name='upload_document_version'),
    path('admissions/documents/version/<int:version_id>/download/', adm_views.download_document_version_view, name='download_document_version'),
    path('admissions/merit-ranking/', adm_views.merit_ranking_view, name='run_merit_ranking'),
    path('admissions/waitlist/', adm_views.waitlist_view, name='waitlist'),

    # ==================== External University Integrations ====================
    path('integrations/hospital/', clr_views.hospital_portal_view, name='hospital_portal'),
    path('integrations/hospital/<int:app_id>/', clr_views.hospital_exam_detail_view, name='hospital_exam_detail'),
    path('integrations/security/', clr_views.security_portal_view, name='security_portal'),
    path('integrations/security/<int:app_id>/', clr_views.security_review_detail_view, name='security_review_detail'),
    path('integrations/gate-check/', clr_views.gate_scanner_view, name='gate_scanner'),
    path('integrations/saar-monitor/', clr_views.saar_monitor_view, name='saar_monitor'),
    path('integrations/saar-monitor/receipt/<int:hafitha_id>/download/', clr_views.download_exception_receipt_view, name='download_exception_receipt'),
    path('integrations/appeals/', clr_views.appeals_portal_view, name='appeals_portal'),

    # ==================== Housing & Daily Operations ====================
    path('operations/bed-allocation/', ops_views.bed_allocation_view, name='bed_allocation'),
    path('operations/residencies/', ops_views.residencies_list_view, name='residencies_list'),
    path('operations/guest-hosting/', ops_views.guest_hosting_view, name='guest_hosting'),
    path('operations/housing-cards/', ops_views.housing_cards_view, name='housing_cards'),
    path('operations/housing-cards/themes/', ops_views.card_themes_view, name='card_themes'),
    path('operations/housing-cards/theme-api/', core_apis.api_card_theme_view, name='card_theme_api'),
    path('operations/housing-cards/<int:card_id>/print/', ops_views.print_housing_card_view, name='print_housing_card'),
    path('operations/attendance/', ops_views.attendance_log_view, name='attendance_log'),
    path('operations/leaves-management/', ops_views.leaves_management_view, name='leaves_management'),
    path('operations/late-permits/', ops_views.late_permits_view, name='late_permits'),
    path('operations/room-transfers/', ops_views.room_transfers_view, name='room_transfers'),
    path('operations/eviction-clearances/', ops_views.eviction_clearances_view, name='eviction_clearances'),
    path('operations/guardian-contacts/', ops_views.guardian_contacts_view, name='guardian_contacts'),
    path('operations/violations-fines/', ops_views.violations_fines_view, name='violations_fines'),
    path('operations/custody/', ops_views.custody_assets_view, name='custody_assets'),
    path('operations/documents/', ops_views.document_generator_view, name='document_generator'),

    # ==================== Student Self-Service Portal ====================
    path('student/', ops_views.student_dashboard_view, name='student_portal_dashboard'),
    path('student/apply/', ops_views.student_apply_view, name='student_portal_apply'),
    path('student/renew/', ops_views.make_student_task_view('student/renew.html'), name='student_renew'),
    path('student/clearance/', ops_views.student_clearance_view, name='student_portal_clearance'),
    path('student/checks/', ops_views.make_student_task_view('student/checks.html'), name='student_checks'),
    path('student/vouchers/', ops_views.make_student_task_view('student/vouchers.html'), name='student_vouchers'),
    path('student/appeals/', ops_views.make_student_task_view('student/appeals.html'), name='student_appeals'),
    path('student/operations/', ops_views.make_student_task_view('student/operations.html'), name='student_portal_operations'),
    path('student/card/', ops_views.make_student_task_view('student/card.html'), name='student_housing_card'),
    path('student/card-loss/', ops_views.make_student_task_view('student/card_loss.html'), name='student_card_loss'),
    path('student/leaves/', ops_views.make_student_task_view('student/leaves.html'), name='student_leaves'),
    path('student/late-permits/', ops_views.make_student_task_view('student/late_permits.html'), name='student_late_permits'),
    path('student/personal-items/', ops_views.make_student_task_view('student/personal_items.html'), name='student_personal_items'),
    path('student/hosting/', ops_views.make_student_task_view('student/hosting.html'), name='student_hosting'),
    path('student/transfers/', ops_views.make_student_task_view('student/transfers.html'), name='student_transfers'),
    path('student/custody-clearance/', ops_views.make_student_task_view('student/custody_clearance.html'), name='student_custody_clearance'),
    path('student/eviction/', ops_views.make_student_task_view('student/eviction.html'), name='student_eviction'),
    path('student/attendance/', ops_views.make_student_task_view('student/attendance.html'), name='student_attendance_certificates'),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
