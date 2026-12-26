--
-- PostgreSQL database dump
--

\restrict QnrnSpyhHfOGlZMKyRBU19rvF0Cgep6ZS4D0V0IGItMxdcNAxkdmy2usWdNAjE1

-- Dumped from database version 18.0
-- Dumped by pg_dump version 18.0

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Data for Name: accounts_permission; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: accounts_role; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.accounts_role (id, code, name, description, is_external_party, is_active, created_at) VALUES (1, 'SYSTEM_ADMIN_STUDENT_AFFAIRS', 'مسؤول النظام/نيابة شؤون الطلاب', '', false, true, '2026-12-10 22:40:39.137309+03');
INSERT INTO public.accounts_role (id, code, name, description, is_external_party, is_active, created_at) VALUES (2, 'HOUSING_DIRECTOR', 'مدير عام الإسكان الجامعي', '', false, true, '2026-12-10 22:40:39.148851+03');
INSERT INTO public.accounts_role (id, code, name, description, is_external_party, is_active, created_at) VALUES (3, 'DEPUTY_DIRECTOR', 'نائب مدير الإسكان الجامعي', '', false, true, '2026-12-10 22:40:39.153973+03');
INSERT INTO public.accounts_role (id, code, name, description, is_external_party, is_active, created_at) VALUES (4, 'BRANCH_DIRECTOR', 'مدير فرع السكن', '', false, true, '2026-12-10 22:40:39.158765+03');
INSERT INTO public.accounts_role (id, code, name, description, is_external_party, is_active, created_at) VALUES (5, 'BUILDING_SUPERVISOR', 'مشرف مبنى', '', false, true, '2026-12-10 22:40:39.165156+03');
INSERT INTO public.accounts_role (id, code, name, description, is_external_party, is_active, created_at) VALUES (6, 'ADMISSIONS_COMMITTEE', 'عضو لجنة القبول والمفاضلة', '', false, true, '2026-12-10 22:40:39.170285+03');
INSERT INTO public.accounts_role (id, code, name, description, is_external_party, is_active, created_at) VALUES (7, 'IT_OPERATIONS', 'وحدة نظم المعلومات والتسكين', '', false, true, '2026-12-10 22:40:39.1766+03');
INSERT INTO public.accounts_role (id, code, name, description, is_external_party, is_active, created_at) VALUES (8, 'REGISTRATION_STAFF', 'موظف التسجيل والاستقبال', '', false, true, '2026-12-10 22:40:39.181564+03');
INSERT INTO public.accounts_role (id, code, name, description, is_external_party, is_active, created_at) VALUES (9, 'HOSPITAL_STAFF', 'موظف مستشفى الجامعة', '', true, true, '2026-12-10 22:40:39.186461+03');
INSERT INTO public.accounts_role (id, code, name, description, is_external_party, is_active, created_at) VALUES (10, 'SECURITY_STAFF', 'موظف الحرس الجامعي', '', true, true, '2026-12-10 22:40:39.19063+03');
INSERT INTO public.accounts_role (id, code, name, description, is_external_party, is_active, created_at) VALUES (11, 'STUDENT', 'طالب', '', false, true, '2026-12-10 22:40:39.199308+03');


--
-- Data for Name: accounts_rolepermission; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: accounts_user; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role, phone_number, national_id, job_title, must_change_password) VALUES (3, 'pbkdf2_sha256$1500000$tkljzw3C3MdNOyEyc02REA$VI+uoqWV6/BwUxlCOnnLHQ8Wyzr9wSOy6JYDxTsPY8U=', NULL, false, 'deputy', 'أ. وليد', 'الحكيمي', '', false, true, '2026-12-10 22:40:48.431003+03', 'DEPUTY_DIRECTOR', '', NULL, '', false);
INSERT INTO public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role, phone_number, national_id, job_title, must_change_password) VALUES (5, 'pbkdf2_sha256$1500000$fb4ALo4rtkxjGtN0Dl4vGM$mR4rfO5feK9mznnnyBGhi7KY4VXH4h6QAU4MGSvWNyw=', NULL, false, 'it_ops', 'م. ياسر', 'الحميري', '', false, true, '2026-12-10 22:40:57.462845+03', 'IT_OPERATIONS', '', NULL, '', false);
INSERT INTO public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role, phone_number, national_id, job_title, must_change_password) VALUES (6, 'pbkdf2_sha256$1500000$m5PBjFHb57dgxvrLkmGhW5$HiinVu/MphxcZZU3O9ZWhULIZE4k0nrMxfAINyYH8OU=', NULL, false, 'registration', 'أ. منير', 'القدسي', '', false, true, '2026-12-10 22:41:01.630829+03', 'REGISTRATION_STAFF', '', NULL, '', false);
INSERT INTO public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role, phone_number, national_id, job_title, must_change_password) VALUES (8, 'pbkdf2_sha256$1500000$UFrhwG5CxS27Sp2Poyw0Jj$5C3v+mLRjrrGmdaOgeKW5Gkc+EeTz0Mr4yJIN6LnHD0=', NULL, false, 'branch_female', 'أ. أروى', 'المقطري', '', false, true, '2026-12-10 22:41:10.508594+03', 'BRANCH_DIRECTOR', '', NULL, '', false);
INSERT INTO public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role, phone_number, national_id, job_title, must_change_password) VALUES (9, 'pbkdf2_sha256$1500000$QAbO8UaGP0Bf2DmjwQFh5U$91igK/ZPxDzrW0j2r46FJ2lGx4mrMbv1A9rLJeKW/5Q=', NULL, false, 'supervisor_m1', 'أ. عبدالرحمن', 'القوسي', '', false, true, '2026-12-10 22:41:14.115072+03', 'BUILDING_SUPERVISOR', '', NULL, '', false);
INSERT INTO public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role, phone_number, national_id, job_title, must_change_password) VALUES (10, 'pbkdf2_sha256$1500000$KPwqS9aU2HjnqwyAkxjKUy$oMXhSYPh6O/1exnRRXOeEUwnegWGy8YooBaq1FVQaNM=', NULL, false, 'hospital_doc', 'د. عصام', 'المجاهد', '', false, true, '2026-12-10 22:41:19.561285+03', 'HOSPITAL_STAFF', '', NULL, '', false);
INSERT INTO public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role, phone_number, national_id, job_title, must_change_password) VALUES (11, 'pbkdf2_sha256$1500000$2ullgaFRLNMvvsRPSYYe9n$NZhYbb6gYoyMOPMB7dCSsslmBuyP9qMmsewK9mbEinQ=', NULL, false, 'security_officer', 'م. ناصر', 'الزبيري', '', false, true, '2026-12-10 22:41:23.944941+03', 'SECURITY_STAFF', '', NULL, '', false);
INSERT INTO public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role, phone_number, national_id, job_title, must_change_password) VALUES (4, 'pbkdf2_sha256$1500000$PuOXSqcQ3n6bzf2kiZ6VSE$HL2b4SqiViTvnVVgMso2BEixMDZAFVh4lVNdBppzY5g=', NULL, false, 'admissions', 'د. سحر', 'الأهدل', '', false, true, '2026-12-10 22:40:52.059342+03', 'ADMISSIONS_COMMITTEE', '', NULL, '', false);
INSERT INTO public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role, phone_number, national_id, job_title, must_change_password) VALUES (2, 'pbkdf2_sha256$1500000$7WmQ5r0RBiu4yVIsrs2YWq$XeQd/q/lulYGlnvI5iorLogJBylJ7aH+TiZ35rfRfIc=', '2026-12-16 16:54:36.613772+03', false, 'director', 'أ.د. محمد', 'الشميري', '', false, true, '2026-12-10 22:40:44.246621+03', 'HOUSING_DIRECTOR', '', NULL, '', false);
INSERT INTO public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role, phone_number, national_id, job_title, must_change_password) VALUES (7, 'pbkdf2_sha256$1500000$e5SCExtDmJTjjmIF5SUIYh$nchOoMeL1M+fMBkU91r86WdIF0tVPkyMTOgxlzf6Tv4=', '2026-12-16 16:54:37.828191+03', false, 'branch_male', 'أ. سلطان', 'العباسي', '', false, true, '2026-12-10 22:41:05.992456+03', 'BRANCH_DIRECTOR', '', NULL, '', false);
INSERT INTO public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role, phone_number, national_id, job_title, must_change_password) VALUES (1, 'pbkdf2_sha256$1500000$0Gx9G7FRLAeAHj2iC53gJ3$T9vfZVuFjFcAmurh+hEXOnQ8uwCEVlA9qvycB5cM4sM=', '2026-12-16 17:20:21.008255+03', true, 'admin_affairs', 'د. خالد', 'العمري', '', true, true, '2026-12-10 22:40:39.444884+03', 'SYSTEM_ADMIN_STUDENT_AFFAIRS', '', NULL, '', false);
INSERT INTO public.accounts_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role, phone_number, national_id, job_title, must_change_password) VALUES (12, 'pbkdf2_sha256$1500000$QYdSTYFPPislplTwav03XD$SBTJXtIPG85j2EZgAZhSbUObHoTHPkIvBrFp6ScTfIA=', '2026-12-16 17:31:42.657769+03', false, '202610001', 'عبدالله', 'الشامي', '', false, true, '2026-12-10 22:41:28.771719+03', 'STUDENT', '', NULL, '', false);


--
-- Data for Name: governance_branch; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_branch (id, code, name, branch_type, is_active, capacity, location, created_at) VALUES (1, 'MALE_MAIN', 'فرع سكن الطلاب الجامعي', 'MALE', true, 1500, 'جامعة صنعاء - الحرم الجامعي الجديد', '2026-12-10 22:40:39.222513+03');
INSERT INTO public.governance_branch (id, code, name, branch_type, is_active, capacity, location, created_at) VALUES (2, 'FEMALE_MAIN', 'فرع سكن الطالبات الجامعي', 'FEMALE', true, 1200, 'جامعة صنعاء - الحرم الجامعي (قطاع الطالبات)', '2026-12-10 22:40:39.233682+03');
INSERT INTO public.governance_branch (id, code, name, branch_type, is_active, capacity, location, created_at) VALUES (3, 'ORPHANS_BRANCH', 'فرع سكن الأيتام', 'ORPHANS', false, 300, 'صنعاء (غير مفعل تشغيلياً حالياً)', '2026-12-10 22:40:39.238075+03');


--
-- Data for Name: governance_building; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_building (id, name, code, floors_count, is_active, notes, created_at, branch_id, supervisor_id) VALUES (2, 'مبنى بلقيس (أ)', 'BLD-F1', 4, true, '', '2026-12-10 22:40:39.270322+03', 2, NULL);
INSERT INTO public.governance_building (id, name, code, floors_count, is_active, notes, created_at, branch_id, supervisor_id) VALUES (1, 'مبنى الفاروق (أ)', 'BLD-M1', 4, true, '', '2026-12-10 22:40:39.257703+03', 1, 9);


--
-- Data for Name: accounts_userrole; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.accounts_userrole (id, scope_type, is_primary, is_active, valid_from, valid_to, created_at, assigned_by_id, branch_id, building_id, role_id, user_id) VALUES (1, 'GLOBAL', true, true, NULL, NULL, '2026-12-10 22:40:44.235595+03', NULL, NULL, NULL, 1, 1);
INSERT INTO public.accounts_userrole (id, scope_type, is_primary, is_active, valid_from, valid_to, created_at, assigned_by_id, branch_id, building_id, role_id, user_id) VALUES (2, 'GLOBAL', true, true, NULL, NULL, '2026-12-10 22:40:48.426273+03', NULL, NULL, NULL, 2, 2);
INSERT INTO public.accounts_userrole (id, scope_type, is_primary, is_active, valid_from, valid_to, created_at, assigned_by_id, branch_id, building_id, role_id, user_id) VALUES (3, 'GLOBAL', true, true, NULL, NULL, '2026-12-10 22:40:52.05093+03', NULL, NULL, NULL, 3, 3);
INSERT INTO public.accounts_userrole (id, scope_type, is_primary, is_active, valid_from, valid_to, created_at, assigned_by_id, branch_id, building_id, role_id, user_id) VALUES (4, 'GLOBAL', true, true, NULL, NULL, '2026-12-10 22:40:57.457816+03', NULL, NULL, NULL, 6, 4);
INSERT INTO public.accounts_userrole (id, scope_type, is_primary, is_active, valid_from, valid_to, created_at, assigned_by_id, branch_id, building_id, role_id, user_id) VALUES (5, 'GLOBAL', true, true, NULL, NULL, '2026-12-10 22:41:01.624312+03', NULL, NULL, NULL, 7, 5);
INSERT INTO public.accounts_userrole (id, scope_type, is_primary, is_active, valid_from, valid_to, created_at, assigned_by_id, branch_id, building_id, role_id, user_id) VALUES (6, 'BRANCH', true, true, NULL, NULL, '2026-12-10 22:41:05.986918+03', NULL, 1, NULL, 8, 6);
INSERT INTO public.accounts_userrole (id, scope_type, is_primary, is_active, valid_from, valid_to, created_at, assigned_by_id, branch_id, building_id, role_id, user_id) VALUES (7, 'BRANCH', true, true, NULL, NULL, '2026-12-10 22:41:10.502+03', NULL, 1, NULL, 4, 7);
INSERT INTO public.accounts_userrole (id, scope_type, is_primary, is_active, valid_from, valid_to, created_at, assigned_by_id, branch_id, building_id, role_id, user_id) VALUES (8, 'BRANCH', true, true, NULL, NULL, '2026-12-10 22:41:14.110482+03', NULL, 2, NULL, 4, 8);
INSERT INTO public.accounts_userrole (id, scope_type, is_primary, is_active, valid_from, valid_to, created_at, assigned_by_id, branch_id, building_id, role_id, user_id) VALUES (9, 'BUILDING', true, true, NULL, NULL, '2026-12-10 22:41:19.54953+03', NULL, 1, 1, 5, 9);
INSERT INTO public.accounts_userrole (id, scope_type, is_primary, is_active, valid_from, valid_to, created_at, assigned_by_id, branch_id, building_id, role_id, user_id) VALUES (10, 'GLOBAL', true, true, NULL, NULL, '2026-12-10 22:41:23.940263+03', NULL, NULL, NULL, 9, 10);
INSERT INTO public.accounts_userrole (id, scope_type, is_primary, is_active, valid_from, valid_to, created_at, assigned_by_id, branch_id, building_id, role_id, user_id) VALUES (11, 'GLOBAL', true, true, NULL, NULL, '2026-12-10 22:41:27.716391+03', NULL, NULL, NULL, 10, 11);
INSERT INTO public.accounts_userrole (id, scope_type, is_primary, is_active, valid_from, valid_to, created_at, assigned_by_id, branch_id, building_id, role_id, user_id) VALUES (12, 'GLOBAL', true, true, NULL, NULL, '2026-12-10 22:41:32.479375+03', NULL, NULL, NULL, 11, 12);


--
-- Data for Name: admissions_student; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.admissions_student (id, university_id, national_id, full_name, gender, birth_date, blood_type, phone, email, governorate, district, permanent_address, has_special_medical_needs, special_needs_notes, is_active, created_at, updated_at, user_id) VALUES (1, '202610001', '01010010001', 'عبدالله محمد أحمد الشامي', 'ذكر', NULL, 'O+', '777100001', '', 'تعز', '', 'تعز - جبل صبر', false, '', true, '2026-12-10 22:41:28.595254+03', '2026-12-10 22:41:28.595277+03', 12);
INSERT INTO public.admissions_student (id, university_id, national_id, full_name, gender, birth_date, blood_type, phone, email, governorate, district, permanent_address, has_special_medical_needs, special_needs_notes, is_active, created_at, updated_at, user_id) VALUES (2, '202610501', '01010099887', 'أحمد محمد صالح الحميري', 'ذكر', NULL, 'O+', '777112233', '', 'تعز', '', 'تعز - القاهرة', false, '', true, '2026-12-11 00:14:48.886935+03', '2026-12-11 00:14:48.886981+03', NULL);


--
-- Data for Name: governance_academicyear; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_academicyear (id, name, status, start_date, end_date, freshmen_portal_open, freshmen_apply_start, freshmen_apply_end, renewal_portal_open, renewal_start, renewal_end, digital_card_enabled, closed_at, created_at, created_by_id, freshmen_fee_amount, renewal_fee_amount) VALUES (1, '2026/2027م', 'ARCHIVED', '2026-09-01', '2027-06-30', false, NULL, NULL, false, NULL, NULL, true, '2026-12-11 18:39:44.860517+03', '2026-12-10 22:41:27.734177+03', 1, 45000.00, 35000.00);
INSERT INTO public.governance_academicyear (id, name, status, start_date, end_date, freshmen_portal_open, freshmen_apply_start, freshmen_apply_end, renewal_portal_open, renewal_start, renewal_end, digital_card_enabled, closed_at, created_at, created_by_id, freshmen_fee_amount, renewal_fee_amount) VALUES (3, '2027/2028م', 'OPEN', '2029-01-01', '2029-12-31', true, '2029-01-16', '2029-01-31', true, '2029-01-01', '2029-01-15', false, NULL, '2026-12-11 18:53:50.150455+03', 1, 45000.00, 35000.00);
INSERT INTO public.governance_academicyear (id, name, status, start_date, end_date, freshmen_portal_open, freshmen_apply_start, freshmen_apply_end, renewal_portal_open, renewal_start, renewal_end, digital_card_enabled, closed_at, created_at, created_by_id, freshmen_fee_amount, renewal_fee_amount) VALUES (2, 'سكن', 'ARCHIVED', '2027-01-01', '2028-01-01', false, NULL, NULL, false, NULL, NULL, false, '2026-12-11 18:54:03.344426+03', '2026-12-10 23:30:58.605958+03', 1, 45000.00, 35000.00);


--
-- Data for Name: admissions_academicsnapshot; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.admissions_academicsnapshot (id, college, major, level, study_system, gpa, enrollment_status, academic_warnings_count, is_graduated, is_dismissed, saar_reference, is_verified_from_saar, fetched_at, academic_year_id, student_id) VALUES (1, 'كلية الحاسوب وتكنولوجيا المعلومات', 'علوم حاسوب', 'المستوى الثاني', 'GENERAL', 93.50, 'مقيد منتظم', 0, false, false, 'SAAR-ACAD-202610001-7448', true, '2026-12-10 22:41:28.625708+03', 1, 1);
INSERT INTO public.admissions_academicsnapshot (id, college, major, level, study_system, gpa, enrollment_status, academic_warnings_count, is_graduated, is_dismissed, saar_reference, is_verified_from_saar, fetched_at, academic_year_id, student_id) VALUES (2, 'كلية الحاسوب وتكنولوجيا المعلومات', 'علوم حاسوب', 'المستوى الأول', 'GENERAL', 91.50, 'مقيد منتظم', 0, false, false, 'IMP-1-1', true, '2026-12-11 00:14:48.89152+03', 1, 2);


--
-- Data for Name: governance_applicationperiod; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_applicationperiod (id, title, target_audience, start_date, end_date, status, max_applications, instructions, created_at, academic_year_id, created_by_id, branch_id) VALUES (1, 'فترة تقديم الطلاب المستجدين الرئيسية — 2027/2028م', 'FRESHMEN', '2029-01-16', '2029-01-31', 'ACTIVE', NULL, 'نافذة تقديم المستجدين المنشأة تلقائياً من إعدادات العام السكني', '2026-12-11 19:00:33.113166+03', 3, 1, NULL);
INSERT INTO public.governance_applicationperiod (id, title, target_audience, start_date, end_date, status, max_applications, instructions, created_at, academic_year_id, created_by_id, branch_id) VALUES (2, 'فترة تجديد التسكين للطلاب القدامى — 2027/2028م', 'RENEWAL', '2029-01-01', '2029-01-15', 'ACTIVE', NULL, 'نافذة تجديد القدامى المنشأة تلقائياً من إعدادات العام السكني', '2026-12-11 19:00:33.125413+03', 3, 1, NULL);


--
-- Data for Name: admissions_application; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.admissions_application (id, application_type, submission_channel, application_number, status, merit_score, score_distance, score_gpa, score_college, score_system, saar_review_notes, rejection_reason, submitted_at, updated_at, academic_snapshot_id, academic_year_id, application_period_id, branch_id, submitted_by_id, student_id) VALUES (1, 'FRESHMEN', 'STUDENT_PORTAL', 'APP-2026-00101', 'BED_ALLOCATED', 0.00, 0.00, 0.00, 0.00, 0.00, '', '', '2026-12-10 22:41:28.672535+03', '2026-12-10 22:41:32.874923+03', 1, 1, NULL, 1, 6, 1);
INSERT INTO public.admissions_application (id, application_type, submission_channel, application_number, status, merit_score, score_distance, score_gpa, score_college, score_system, saar_review_notes, rejection_reason, submitted_at, updated_at, academic_snapshot_id, academic_year_id, application_period_id, branch_id, submitted_by_id, student_id) VALUES (2, 'FRESHMEN', 'STAFF_DESK', 'APP-2026-00102', 'DOCS_VERIFIED', 0.00, 0.00, 0.00, 0.00, 0.00, '', '', '2026-12-11 00:14:48.945281+03', '2026-12-11 00:14:48.945331+03', 2, 1, NULL, 1, 1, 2);


--
-- Data for Name: governance_admissionpolicy; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_admissionpolicy (id, version, is_frozen, weight_distance, weight_gpa, weight_college_priority, weight_system, prioritize_general_system, college_priority_order, tie_breaker_order, notes, frozen_at, created_at, academic_year_id, created_by_id, frozen_by_id, branch_id) VALUES (1, 1, true, 35.00, 30.00, 25.00, 10.00, true, 'طب,صيدلة,حاسوب,هندسة,بترول,علوم,زراعة,تجارة,تربية,آداب,شريعة', 'SYSTEM_FIRST,GPA_DESC,DISTANCE_DESC,LEVEL_ASC,APPLICATION_TIME_ASC', '', '2026-12-10 22:41:28.455757+03', '2026-12-10 22:41:27.806247+03', 1, 1, 2, 1);
INSERT INTO public.governance_admissionpolicy (id, version, is_frozen, weight_distance, weight_gpa, weight_college_priority, weight_system, prioritize_general_system, college_priority_order, tie_breaker_order, notes, frozen_at, created_at, academic_year_id, created_by_id, frozen_by_id, branch_id) VALUES (2, 1, true, 35.00, 30.00, 25.00, 10.00, true, 'طب,صيدلة,حاسوب,هندسة,بترول,علوم,زراعة,تجارة,تربية,آداب,شريعة', 'SYSTEM_FIRST,GPA_DESC,DISTANCE_DESC,LEVEL_ASC,APPLICATION_TIME_ASC', '', '2026-12-10 22:41:28.455757+03', '2026-12-10 22:41:28.178303+03', 1, 1, 2, 2);
INSERT INTO public.governance_admissionpolicy (id, version, is_frozen, weight_distance, weight_gpa, weight_college_priority, weight_system, prioritize_general_system, college_priority_order, tie_breaker_order, notes, frozen_at, created_at, academic_year_id, created_by_id, frozen_by_id, branch_id) VALUES (3, 1, false, 35.00, 30.00, 25.00, 10.00, true, 'طب,صيدلة,حاسوب,هندسة,بترول,علوم,زراعة,تجارة,تربية,آداب,شريعة', 'SYSTEM_FIRST,GPA_DESC,DISTANCE_DESC,LEVEL_ASC,APPLICATION_TIME_ASC', '', NULL, '2026-12-10 23:30:58.682157+03', 2, 1, NULL, 1);
INSERT INTO public.governance_admissionpolicy (id, version, is_frozen, weight_distance, weight_gpa, weight_college_priority, weight_system, prioritize_general_system, college_priority_order, tie_breaker_order, notes, frozen_at, created_at, academic_year_id, created_by_id, frozen_by_id, branch_id) VALUES (4, 1, false, 35.00, 30.00, 25.00, 10.00, true, 'طب,صيدلة,حاسوب,هندسة,بترول,علوم,زراعة,تجارة,تربية,آداب,شريعة', 'SYSTEM_FIRST,GPA_DESC,DISTANCE_DESC,LEVEL_ASC,APPLICATION_TIME_ASC', '', NULL, '2026-12-10 23:30:58.963251+03', 2, 1, NULL, 2);
INSERT INTO public.governance_admissionpolicy (id, version, is_frozen, weight_distance, weight_gpa, weight_college_priority, weight_system, prioritize_general_system, college_priority_order, tie_breaker_order, notes, frozen_at, created_at, academic_year_id, created_by_id, frozen_by_id, branch_id) VALUES (5, 1, false, 35.00, 30.00, 25.00, 10.00, true, 'طب,صيدلة,حاسوب,هندسة,بترول,علوم,زراعة,تجارة,تربية,آداب,شريعة', 'SYSTEM_FIRST,GPA_DESC,DISTANCE_DESC,LEVEL_ASC,APPLICATION_TIME_ASC', '', NULL, '2026-12-11 18:53:50.226169+03', 3, 1, NULL, 1);
INSERT INTO public.governance_admissionpolicy (id, version, is_frozen, weight_distance, weight_gpa, weight_college_priority, weight_system, prioritize_general_system, college_priority_order, tie_breaker_order, notes, frozen_at, created_at, academic_year_id, created_by_id, frozen_by_id, branch_id) VALUES (6, 1, false, 35.00, 30.00, 25.00, 10.00, true, 'طب,صيدلة,حاسوب,هندسة,بترول,علوم,زراعة,تجارة,تربية,آداب,شريعة', 'SYSTEM_FIRST,GPA_DESC,DISTANCE_DESC,LEVEL_ASC,APPLICATION_TIME_ASC', '', NULL, '2026-12-11 18:53:50.501058+03', 3, 1, NULL, 2);


--
-- Data for Name: admissions_rankingbatch; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: admissions_admissiondecision; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: admissions_documenttype; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: admissions_applicationdocument; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.admissions_applicationdocument (id, doc_type, title, current_status, created_at, application_id, document_type_ref_id) VALUES (1, 'NATIONAL_ID', 'البطاقة الشخصية', 'APPROVED', '2026-12-10 22:41:28.69485+03', 1, NULL);
INSERT INTO public.admissions_applicationdocument (id, doc_type, title, current_status, created_at, application_id, document_type_ref_id) VALUES (2, 'UNI_CARD', 'البطاقة الجامعية / إشعار القبول', 'APPROVED', '2026-12-10 22:41:28.718598+03', 1, NULL);


--
-- Data for Name: admissions_applicationrevision; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: admissions_applicationsequence; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.admissions_applicationsequence (id, last_number, academic_year_id) VALUES (1, 102, 1);


--
-- Data for Name: admissions_applicationstatushistory; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.admissions_applicationstatushistory (id, from_status, to_status, actor_role, reason, changed_at, actor_id, application_id) VALUES (1, '', 'SUBMITTED', 'موظف التسجيل والاستقبال', 'تقديم طلب تسكين جديد', '2026-12-10 22:41:28.687832+03', 6, 1);
INSERT INTO public.admissions_applicationstatushistory (id, from_status, to_status, actor_role, reason, changed_at, actor_id, application_id) VALUES (2, 'SUBMITTED', 'SECURITY_PENDING', 'موظف مستشفى الجامعة', 'اجتياز الفحص الطبي (لائق طبياً للسكن الجماعي) وإحالة تلقائية للمراجعة الأمنية', '2026-12-10 22:41:32.549271+03', 10, 1);
INSERT INTO public.admissions_applicationstatushistory (id, from_status, to_status, actor_role, reason, changed_at, actor_id, application_id) VALUES (3, 'SECURITY_PENDING', 'PAYMENT_PENDING', 'موظف الحرس الجامعي', 'اعتماد الموافقة الأمنية وفتح مرحلة سداد حافظة نظام سار', '2026-12-10 22:41:32.603618+03', 11, 1);
INSERT INTO public.admissions_applicationstatushistory (id, from_status, to_status, actor_role, reason, changed_at, actor_id, application_id) VALUES (4, 'PAYMENT_PENDING', 'FINAL_APPROVED', 'عضو لجنة القبول والمفاضلة', 'استيفاء كافة الشروط الأربعة (الوثائق + الطبي + الأمني + سداد سار)', '2026-12-10 22:41:32.725337+03', 4, 1);
INSERT INTO public.admissions_applicationstatushistory (id, from_status, to_status, actor_role, reason, changed_at, actor_id, application_id) VALUES (5, 'FINAL_APPROVED', 'BED_ALLOCATED', 'وحدة نظم المعلومات والتسكين', 'تخصيص السرير (B1) في مبنى الفاروق (أ) - غرفة (101)', '2026-12-10 22:41:32.885152+03', 5, 1);


--
-- Data for Name: admissions_rankingresult; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: admissions_criterionscore; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: admissions_documentversion; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.admissions_documentversion (id, version_number, file_path, original_filename, mime_type, file_size_bytes, sha256_checksum, is_current, uploaded_at, application_document_id, uploaded_by_id) VALUES (1, 1, 'pending/APP-2026-00101_national_id_v1.pdf', 'national_id_v1.pdf', 'application/pdf', 0, '', true, '2026-12-10 22:41:28.706606+03', 1, 6);
INSERT INTO public.admissions_documentversion (id, version_number, file_path, original_filename, mime_type, file_size_bytes, sha256_checksum, is_current, uploaded_at, application_document_id, uploaded_by_id) VALUES (2, 1, 'pending/APP-2026-00101_uni_card_v1.pdf', 'uni_card_v1.pdf', 'application/pdf', 0, '', true, '2026-12-10 22:41:28.720925+03', 2, 6);


--
-- Data for Name: admissions_documentreview; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: governance_eligibilitypolicy; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_eligibilitypolicy (id, version, is_frozen, min_gpa, exclude_local_capital_residents, excluded_governorates_csv, require_regular_enrollment, allow_parallel_system, created_at, academic_year_id, branch_id, created_by_id) VALUES (1, 1, true, 60.00, true, 'أمانة العاصمة,صنعاء - أمانة العاصمة', true, true, '2026-12-10 22:41:27.772129+03', 1, 1, 1);
INSERT INTO public.governance_eligibilitypolicy (id, version, is_frozen, min_gpa, exclude_local_capital_residents, excluded_governorates_csv, require_regular_enrollment, allow_parallel_system, created_at, academic_year_id, branch_id, created_by_id) VALUES (2, 1, true, 60.00, true, 'أمانة العاصمة,صنعاء - أمانة العاصمة', true, true, '2026-12-10 22:41:28.156551+03', 1, 2, 1);
INSERT INTO public.governance_eligibilitypolicy (id, version, is_frozen, min_gpa, exclude_local_capital_residents, excluded_governorates_csv, require_regular_enrollment, allow_parallel_system, created_at, academic_year_id, branch_id, created_by_id) VALUES (3, 1, true, 60.00, true, 'أمانة العاصمة,صنعاء - أمانة العاصمة', true, true, '2026-12-10 23:30:58.643504+03', 2, 1, 1);
INSERT INTO public.governance_eligibilitypolicy (id, version, is_frozen, min_gpa, exclude_local_capital_residents, excluded_governorates_csv, require_regular_enrollment, allow_parallel_system, created_at, academic_year_id, branch_id, created_by_id) VALUES (4, 1, true, 60.00, true, 'أمانة العاصمة,صنعاء - أمانة العاصمة', true, true, '2026-12-10 23:30:58.946069+03', 2, 2, 1);
INSERT INTO public.governance_eligibilitypolicy (id, version, is_frozen, min_gpa, exclude_local_capital_residents, excluded_governorates_csv, require_regular_enrollment, allow_parallel_system, created_at, academic_year_id, branch_id, created_by_id) VALUES (5, 1, true, 60.00, true, 'أمانة العاصمة,صنعاء - أمانة العاصمة', true, true, '2026-12-11 18:53:50.18777+03', 3, 1, 1);
INSERT INTO public.governance_eligibilitypolicy (id, version, is_frozen, min_gpa, exclude_local_capital_residents, excluded_governorates_csv, require_regular_enrollment, allow_parallel_system, created_at, academic_year_id, branch_id, created_by_id) VALUES (6, 1, true, 60.00, true, 'أمانة العاصمة,صنعاء - أمانة العاصمة', true, true, '2026-12-11 18:53:50.483009+03', 3, 2, 1);


--
-- Data for Name: admissions_eligibilityevaluation; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: governance_floor; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_floor (id, floor_number, name, building_id) VALUES (1, 1, 'الطابق 1', 1);
INSERT INTO public.governance_floor (id, floor_number, name, building_id) VALUES (2, 2, 'الطابق 2', 1);
INSERT INTO public.governance_floor (id, floor_number, name, building_id) VALUES (3, 1, 'الطابق 1', 2);
INSERT INTO public.governance_floor (id, floor_number, name, building_id) VALUES (4, 2, 'الطابق 2', 2);


--
-- Data for Name: governance_room; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_room (id, room_number, capacity, max_hosting_extra_capacity, status, notes, building_id, floor_id) VALUES (2, '102', 4, 1, 'AVAILABLE', '', 1, 1);
INSERT INTO public.governance_room (id, room_number, capacity, max_hosting_extra_capacity, status, notes, building_id, floor_id) VALUES (4, '101', 4, 1, 'AVAILABLE', '', 2, 3);
INSERT INTO public.governance_room (id, room_number, capacity, max_hosting_extra_capacity, status, notes, building_id, floor_id) VALUES (5, '102', 4, 1, 'AVAILABLE', '', 2, 3);
INSERT INTO public.governance_room (id, room_number, capacity, max_hosting_extra_capacity, status, notes, building_id, floor_id) VALUES (6, '201', 4, 1, 'AVAILABLE', '', 2, 4);
INSERT INTO public.governance_room (id, room_number, capacity, max_hosting_extra_capacity, status, notes, building_id, floor_id) VALUES (1, '101', 4, 1, 'AVAILABLE', '', 1, 1);
INSERT INTO public.governance_room (id, room_number, capacity, max_hosting_extra_capacity, status, notes, building_id, floor_id) VALUES (3, '201', 4, 1, 'PARTIALLY_OCCUPIED', '', 1, 2);


--
-- Data for Name: governance_bed; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (2, 'B2', 'AVAILABLE', NULL, 1);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (3, 'B3', 'AVAILABLE', NULL, 1);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (4, 'B4', 'AVAILABLE', NULL, 1);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (5, 'B1', 'AVAILABLE', NULL, 2);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (6, 'B2', 'AVAILABLE', NULL, 2);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (7, 'B3', 'AVAILABLE', NULL, 2);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (8, 'B4', 'AVAILABLE', NULL, 2);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (9, 'B1', 'AVAILABLE', NULL, 3);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (11, 'B3', 'AVAILABLE', NULL, 3);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (12, 'B4', 'AVAILABLE', NULL, 3);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (13, 'B1', 'AVAILABLE', NULL, 4);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (14, 'B2', 'AVAILABLE', NULL, 4);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (15, 'B3', 'AVAILABLE', NULL, 4);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (16, 'B4', 'AVAILABLE', NULL, 4);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (17, 'B1', 'AVAILABLE', NULL, 5);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (18, 'B2', 'AVAILABLE', NULL, 5);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (19, 'B3', 'AVAILABLE', NULL, 5);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (20, 'B4', 'AVAILABLE', NULL, 5);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (21, 'B1', 'AVAILABLE', NULL, 6);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (22, 'B2', 'AVAILABLE', NULL, 6);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (23, 'B3', 'AVAILABLE', NULL, 6);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (24, 'B4', 'AVAILABLE', NULL, 6);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (10, 'B2', 'OCCUPIED', NULL, 3);
INSERT INTO public.governance_bed (id, bed_number, status, locked_until, room_id) VALUES (1, 'B1', 'AVAILABLE', NULL, 1);


--
-- Data for Name: operations_residency; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_residency (id, start_date, end_date, status, key_received, activated_at, closed_at, created_at, academic_year_id, allocated_by_id, application_id, bed_id, branch_id, building_id, room_id, student_id) VALUES (1, '2026-12-10', '2027-06-30', 'ACTIVE', true, '2026-12-10 22:41:32.824917+03', NULL, '2026-12-10 22:41:32.830416+03', 1, 5, 1, 10, 1, 1, 3, 1);


--
-- Data for Name: admissions_renewalapplicationdetail; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: admissions_requireddocument; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: admissions_studentcontactperson; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.admissions_studentcontactperson (id, full_name, national_id, phone, alternate_phone, address, created_at, student_id) VALUES (1, 'محمد أحمد الشامي', '01010000001', '771100001', '', '', '2026-12-10 22:41:28.638363+03', 1);


--
-- Data for Name: admissions_studentcontactrole; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.admissions_studentcontactrole (id, role_type, relationship, authorization_doc_number, is_active, is_verified, created_at, academic_year_id, contact_person_id, student_id) VALUES (1, 'GUARDIAN', 'أب', '', true, false, '2026-12-10 22:41:28.643977+03', 1, 1, 1);
INSERT INTO public.admissions_studentcontactrole (id, role_type, relationship, authorization_doc_number, is_active, is_verified, created_at, academic_year_id, contact_person_id, student_id) VALUES (2, 'LEGAL_PROXY', 'أب', '', true, false, '2026-12-10 22:41:28.65719+03', 1, 1, 1);


--
-- Data for Name: admissions_waitlistentry; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: audit_reports_auditlog; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (1, 'موظف التسجيل والاستقبال', 'CREATE_RECORD', 'Application', '1', NULL, '{"status": "SUBMITTED", "application_type": "FRESHMEN", "application_number": "APP-2026-00101", "student_university_id": "202610001"}', '', 'تسجيل طلب تسكين (APP-2026-00101) للطالب عبدالله محمد أحمد الشامي (202610001)', NULL, '2026-12-10 22:41:28.741897+03', 1, 1, 6);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (2, 'موظف مستشفى الجامعة', 'STATUS_TRANSITION', 'MedicalResult', '1', NULL, '{"status": "FIT", "result_number": 1}', '', 'تسجيل نتيجة الفحص الطبي #1 للطلب APP-2026-00101 (لائق طبياً للسكن الجماعي)', NULL, '2026-12-10 22:41:32.557912+03', 1, 1, 10);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (3, 'موظف الحرس الجامعي', 'STATUS_TRANSITION', 'SecurityDecision', '1', NULL, '{"status": "APPROVED", "decision_number": 1}', '', 'تسجيل قرار أمني بشري #1 للطلب APP-2026-00101 (موافقة أمنية معتمدة)', NULL, '2026-12-10 22:41:32.637199+03', 1, 1, 11);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (4, 'عضو لجنة القبول والمفاضلة', 'APPROVE_APPLICATION', 'FinalAdmission', '1', NULL, '{"paid_voucher": "SAAR-1-202610001-01", "application_number": "APP-2026-00101"}', '', 'إصدار قرار القبول النهائي الموثق للطلب APP-2026-00101 (عبدالله محمد أحمد الشامي)', NULL, '2026-12-10 22:41:32.736716+03', 1, 1, 4);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (5, 'وحدة نظم المعلومات والتسكين', 'CREATE_RECORD', 'Residency', '1', NULL, '{"bed_id": 1, "is_override": false, "room_number": "101", "building_code": "BLD-M1", "residency_status": "ACTIVE"}', '', 'تخصيص سرير للطالب عبدالله محمد أحمد الشامي في مبنى الفاروق (أ) غرفة (101) سرير (B1)', NULL, '2026-12-10 22:41:32.894147+03', 1, 1, 5);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (6, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGIN", "roles": ["SYSTEM_ADMIN_STUDENT_AFFAIRS"]}', '', 'تسجيل دخول ناجح للمستخدم د. خالد العمري', '127.0.0.1', '2026-12-10 23:19:45.026837+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (7, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGIN", "roles": ["SYSTEM_ADMIN_STUDENT_AFFAIRS"]}', '', 'تسجيل دخول ناجح للمستخدم د. خالد العمري', '127.0.0.1', '2026-12-10 23:21:29.367277+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (8, 'مسؤول النظام/نيابة شؤون الطلاب', 'CREATE_RECORD', 'AcademicYear', '2', NULL, '{"name": "سكن", "status": "DRAFT", "digital_card_enabled": false}', '', 'إنشاء العام السكني الجديد (سكن) وتجهيز حصص وسياسات الفروع', '127.0.0.1', '2026-12-10 23:30:59.183971+03', 2, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (9, 'مسؤول النظام/نيابة شؤون الطلاب', 'DATA_IMPORT', 'ImportJob', '1', NULL, '{"file_name": "sanaa_housing_students_template.xlsx", "import_type": "STUDENTS_APPLICATIONS", "inserted_rows": 1}', '', 'اعتماد وإدراج (1) سجل من ملف Excel (sanaa_housing_students_template.xlsx)', '127.0.0.1', '2026-12-11 00:14:48.972355+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (10, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'User', '4', NULL, '{"password_reset": true, "must_change_password": true}', '', 'إعادة تعيين كلمة مرور مؤقتة آمنة للمستخدم د. سحر الأهدل', '127.0.0.1', '2026-12-11 00:19:47.546754+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (11, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGOUT"}', '', 'تسجيل خروج من المنصة', '127.0.0.1', '2026-12-11 00:20:16.648251+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (12, 'غير مصادق', 'UNAUTHORIZED_ATTEMPT', 'User', NULL, NULL, '{"attempted_username": "admissions"}', '', 'محاولة تسجيل دخول فاشلة لاسم المستخدم: admissions', '127.0.0.1', '2026-12-11 00:20:33.664024+03', NULL, NULL, NULL);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (13, 'غير مصادق', 'UNAUTHORIZED_ATTEMPT', 'User', NULL, NULL, '{"attempted_username": "admissions"}', '', 'محاولة تسجيل دخول فاشلة لاسم المستخدم: admissions', '127.0.0.1', '2026-12-11 00:20:35.735334+03', NULL, NULL, NULL);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (14, 'غير مصادق', 'UNAUTHORIZED_ATTEMPT', 'User', NULL, NULL, '{"attempted_username": "admissions"}', '', 'محاولة تسجيل دخول فاشلة لاسم المستخدم: admissions', '127.0.0.1', '2026-12-11 00:21:01.696102+03', NULL, NULL, NULL);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (15, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGIN", "roles": ["SYSTEM_ADMIN_STUDENT_AFFAIRS"]}', '', 'تسجيل دخول ناجح للمستخدم د. خالد العمري', '127.0.0.1', '2026-12-11 00:21:19.116789+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (16, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGIN", "roles": ["SYSTEM_ADMIN_STUDENT_AFFAIRS"]}', '', 'تسجيل دخول ناجح للمستخدم د. خالد العمري', '127.0.0.1', '2026-12-11 00:21:21.723349+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (17, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGIN", "roles": ["SYSTEM_ADMIN_STUDENT_AFFAIRS"]}', '', 'تسجيل دخول ناجح للمستخدم د. خالد العمري', '127.0.0.1', '2026-12-11 00:21:23.660103+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (18, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'AcademicYear', '1', NULL, '{"digital_card_enabled": true}', '', 'تفعيل البطاقة السكنية الرقمية رسمياً (FR-FUT-03) للعام 2026/2027م', '127.0.0.1', '2026-12-11 18:27:29.093867+03', 1, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (19, 'مسؤول النظام/نيابة شؤون الطلاب', 'CREATE_RECORD', 'IssuedOfficialDocument', '1', NULL, NULL, '', 'إصدار وثيقة رسمية (إفادة سكن رسمية) برقم مرجعي SU-DOC-20261211-1001 للطالب عبدالله محمد أحمد الشامي', '127.0.0.1', '2026-12-11 18:36:23.214382+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (20, 'مسؤول النظام/نيابة شؤون الطلاب', 'STATUS_TRANSITION', 'AcademicYear', '1', '{"status": "OPEN"}', '{"status": "CLOSED"}', '', 'تحويل حالة العام السكني (2026/2027م) إلى (مغلق (للقراءة فقط)) للقراءة فقط', '127.0.0.1', '2026-12-11 18:39:44.87818+03', 1, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (21, 'مسؤول النظام/نيابة شؤون الطلاب', 'STATUS_TRANSITION', 'AcademicYear', '1', '{"status": "CLOSED"}', '{"status": "OPEN"}', '', 'فتح وتفعيل العام السكني (2026/2027م) للتشغيل', '127.0.0.1', '2026-12-11 18:39:57.138979+03', 1, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (22, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'AcademicYear', '1', NULL, '{"freshmen_portal_open": true}', '', 'فتح نافذة تقديم المستجدين للعام 2026/2027م', '127.0.0.1', '2026-12-11 18:40:25.33766+03', 1, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (23, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'AcademicYear', '1', NULL, '{"renewal_portal_open": true}', '', 'فتح نافذة تجديد القدامى للعام 2026/2027م', '127.0.0.1', '2026-12-11 18:42:30.493346+03', 1, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (24, 'مسؤول النظام/نيابة شؤون الطلاب', 'STATUS_TRANSITION', 'AcademicYear', '1', '{"status": "OPEN"}', '{"status": "CLOSED"}', '', 'تحويل حالة العام السكني (2026/2027م) إلى (مغلق (للقراءة فقط)) للقراءة فقط', '127.0.0.1', '2026-12-11 18:44:06.415834+03', 1, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (25, 'مسؤول النظام/نيابة شؤون الطلاب', 'STATUS_TRANSITION', 'AcademicYear', '2', '{"status": "DRAFT"}', '{"status": "OPEN"}', '', 'فتح وتفعيل العام السكني (سكن) للتشغيل', '127.0.0.1', '2026-12-11 18:44:09.579111+03', 2, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (26, 'مسؤول النظام/نيابة شؤون الطلاب', 'STATUS_TRANSITION', 'AcademicYear', '1', '{"status": "CLOSED"}', '{"status": "ARCHIVED"}', '', 'تحويل حالة العام السكني (2026/2027م) إلى (مؤرشف تاريخياً) للقراءة فقط', '127.0.0.1', '2026-12-11 18:44:54.531244+03', 1, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (27, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'AcademicYear', '2', NULL, '{"freshmen_portal_open": false}', '', 'إغلاق نافذة تقديم المستجدين للعام سكن', '127.0.0.1', '2026-12-11 18:46:57.286238+03', 2, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (28, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'HousingYearBranch', '3', NULL, '{"total_capacity": 1500, "renewal_capacity": 600, "freshmen_capacity": 900, "require_proxy_data": false, "require_guardian_data": true}', '', 'تحديث حصص وضوابط الفرع (فرع سكن الطلاب الجامعي) للعام (سكن)', '127.0.0.1', '2026-12-11 18:48:00.862017+03', 2, 1, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (29, 'مسؤول النظام/نيابة شؤون الطلاب', 'CREATE_RECORD', 'AcademicYear', '3', NULL, '{"name": "2027/2028م", "status": "DRAFT", "digital_card_enabled": false}', '', 'إنشاء العام السكني الجديد (2027/2028م) وتجهيز حصص وسياسات الفروع', '127.0.0.1', '2026-12-11 18:53:50.731481+03', 3, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (30, 'مسؤول النظام/نيابة شؤون الطلاب', 'STATUS_TRANSITION', 'AcademicYear', '2', '{"status": "OPEN"}', '{"status": "CLOSED"}', '', 'تحويل حالة العام السكني (سكن) إلى (مغلق (للقراءة فقط)) للقراءة فقط', '127.0.0.1', '2026-12-11 18:54:03.367739+03', 2, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (31, 'مسؤول النظام/نيابة شؤون الطلاب', 'STATUS_TRANSITION', 'AcademicYear', '3', '{"status": "DRAFT"}', '{"status": "OPEN"}', '', 'فتح وتفعيل العام السكني (2027/2028م) للتشغيل', '127.0.0.1', '2026-12-11 18:54:42.071994+03', 3, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (32, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'AcademicYear', '3', NULL, '{"freshmen_portal_open": false}', '', 'إغلاق نافذة تقديم المستجدين للعام 2027/2028م', '127.0.0.1', '2026-12-11 19:00:47.962517+03', 3, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (33, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'AcademicYear', '3', NULL, '{"freshmen_portal_open": true}', '', 'فتح نافذة تقديم المستجدين للعام 2027/2028م', '127.0.0.1', '2026-12-11 19:01:05.826064+03', 3, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (34, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'AcademicYear', '3', NULL, '{"renewal_portal_open": false}', '', 'إغلاق نافذة تجديد القدامى للعام 2027/2028م', '127.0.0.1', '2026-12-11 19:03:41.314267+03', 3, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (35, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'AcademicYear', '3', NULL, '{"renewal_portal_open": true}', '', 'فتح نافذة تجديد القدامى للعام 2027/2028م', '127.0.0.1', '2026-12-11 19:04:51.224502+03', 3, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (36, 'مسؤول النظام/نيابة شؤون الطلاب', 'STATUS_TRANSITION', 'AcademicYear', '2', '{"status": "CLOSED"}', '{"status": "ARCHIVED"}', '', 'تحويل حالة العام السكني (سكن) إلى (مؤرشف تاريخياً) للقراءة فقط', '127.0.0.1', '2026-12-13 16:28:41.85266+03', 2, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (37, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'ResidenceMovement', '1', '{"room": "101", "bed_id": 1}', '{"room": "201", "bed_id": 10}', 'رر', 'تنفيذ نقل ذري للطالب عبدالله محمد أحمد الشامي إلى مبنى الفاروق (أ) غرفة (201)', '127.0.0.1', '2026-12-13 16:45:08.620587+03', 1, 1, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (38, 'طالب', 'LOGIN', 'User', '12', NULL, '{"event": "LOGIN", "roles": ["STUDENT"]}', '', 'تسجيل دخول ناجح للمستخدم عبدالله الشامي', '127.0.0.1', '2026-12-13 16:47:57.94366+03', NULL, NULL, 12);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (39, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGOUT"}', '', 'تسجيل خروج من المنصة', '127.0.0.1', '2026-12-13 16:48:14.908067+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (40, 'طالب', 'LOGIN', 'User', '12', NULL, '{"event": "LOGIN", "roles": ["STUDENT"]}', '', 'تسجيل دخول ناجح للمستخدم عبدالله الشامي', '127.0.0.1', '2026-12-13 16:48:31.126656+03', NULL, NULL, 12);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (41, 'طالب', 'UPDATE_RECORD', 'HousingCardRecord', '1', NULL, NULL, 'ييس', 'بلاغ فقدان/تلف البطاقة (CARD-1-00001) من الطالب عبدالله محمد أحمد الشامي', '127.0.0.1', '2026-12-13 21:30:56.453767+03', NULL, 1, 12);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (42, 'طالب', 'LOGIN', 'User', '12', NULL, '{"event": "LOGOUT"}', '', 'تسجيل خروج من المنصة', '127.0.0.1', '2026-12-13 21:57:34.26388+03', NULL, NULL, 12);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (43, 'طالب', 'UPDATE_RECORD', 'StudentPersonalItem', '1', NULL, NULL, '', 'حذف/تراجع عن تسجيل غرض شخصي (HCI Test Device) بواسطة الطالب عبدالله محمد أحمد الشامي', '127.0.0.1', '2026-12-13 22:01:54.382394+03', NULL, 1, 12);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (44, 'غير مصادق', 'UNAUTHORIZED_ATTEMPT', 'User', NULL, NULL, '{"attempted_username": "admissions"}', '', 'محاولة تسجيل دخول فاشلة لاسم المستخدم: admissions', '127.0.0.1', '2026-12-13 22:02:47.662684+03', NULL, NULL, NULL);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (45, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGIN", "roles": ["SYSTEM_ADMIN_STUDENT_AFFAIRS"]}', '', 'تسجيل دخول ناجح للمستخدم د. خالد العمري', '127.0.0.1', '2026-12-13 22:03:34.744683+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (46, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'CustodyItem', '1', NULL, '{"status": "IN_STOCK", "returned_condition": "ممتاز"}', '', 'استرداد العهدة (سرير حديدي + مرتبة طبية + دولاب - AST-2026-001) من (عبدالله محمد أحمد الشامي) وإعادتها للمخزن', '127.0.0.1', '2026-12-13 22:34:08.413051+03', NULL, 1, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (49, 'طالب', 'UPDATE_RECORD', 'User', '12', NULL, '{"ref": "SU-PWD-E794DF", "event": "PASSWORD_RESET_REQUEST", "phone": "777123456", "identifier": "202610001"}', '', 'طلب استعادة كلمة مرور من تطبيق الطالب للحساب (202610001) برقم مرجعي (SU-PWD-E794DF)', '127.0.0.1', '2026-12-15 09:26:06.300748+03', NULL, NULL, 12);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (50, 'غير مصادق', 'UNAUTHORIZED_ATTEMPT', 'User', NULL, NULL, '{"attempted_username": "24160169@su.edu.ye"}', '', 'محاولة تسجيل دخول فاشلة لاسم المستخدم: 24160169@su.edu.ye', '127.0.0.1', '2026-12-15 09:38:32.840635+03', NULL, NULL, NULL);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (51, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGIN", "roles": ["SYSTEM_ADMIN_STUDENT_AFFAIRS"]}', '', 'تسجيل دخول ناجح للمستخدم د. خالد العمري', '127.0.0.1', '2026-12-16 16:22:59.240134+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (52, 'مسؤول النظام/نيابة شؤون الطلاب', 'CREATE_RECORD', 'IssuedOfficialDocument', '2', NULL, NULL, '', 'إصدار وثيقة رسمية (إفادة سكن رسمية) برقم مرجعي SU-DOC-20261216-1002 للطالب عبدالله محمد أحمد الشامي', '127.0.0.1', '2026-12-16 16:25:08.294171+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (53, 'طالب', 'UPDATE_RECORD', 'User', '12', NULL, '{"ref": "SU-PWD-E1979B", "event": "PASSWORD_RESET_REQUEST", "phone": "777111222", "identifier": "202610001"}', '', 'طلب استعادة كلمة مرور من تطبيق الطالب للحساب (202610001) برقم مرجعي (SU-PWD-E1979B)', '127.0.0.1', '2026-12-16 16:38:58.05275+03', NULL, NULL, 12);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (54, 'مسؤول النظام/نيابة شؤون الطلاب', 'UPDATE_RECORD', 'User', '12', NULL, '{"default_password": "123456", "must_change_password": true, "student_university_id": "202610001", "password_reset_to_default": true}', '', 'إعادة تعيين كلمة المرور إلى الافتراضية (123456) للحساب (عبدالله الشامي)', '127.0.0.1', '2026-12-16 16:39:07.889678+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (55, 'طالب', 'LOGIN', 'User', '12', NULL, '{"event": "LOGIN", "roles": ["STUDENT"]}', '', 'تسجيل دخول ناجح للمستخدم عبدالله الشامي', '127.0.0.1', '2026-12-16 16:39:17.008838+03', NULL, NULL, 12);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (56, 'طالب', 'UPDATE_RECORD', 'User', '12', NULL, '{"must_change_password": false, "self_password_change": true}', '', 'تغيير كلمة المرور بنجاح من قبل الطالب عبر واجهة الخدمات الذاتية', '127.0.0.1', '2026-12-16 16:39:26.627302+03', NULL, NULL, 12);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (57, 'طالب', 'UPDATE_RECORD', 'User', '12', NULL, '{"ref": "SU-PWD-7427C4", "note": "نسيت كلمة المرور وأرجو إعادة تعيينها", "event": "PASSWORD_RESET_REQUEST", "phone": "777100001", "source": "flutter_app", "identifier": "202610001", "branch_name": "فرع سكن الطلاب الجامعي", "student_name": "عبدالله محمد أحمد الشامي", "target_authority": "ALL", "target_authority_label": "شؤون الطلاب ومدير الإسكان ومدير الفرع"}', '', 'رسالة طلب تغيير كلمة المرور من الطالب (عبدالله محمد أحمد الشامي - 202610001) موجهة إلى (شؤون الطلاب ومدير الإسكان ومدير الفرع) برقم مرجعي (SU-PWD-7427C4)', '127.0.0.1', '2026-12-16 16:54:35.769404+03', NULL, 1, 12);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (58, 'مدير فرع السكن', 'UPDATE_RECORD', 'User', '12', NULL, '{"approved_by_role": "مدير فرع السكن", "default_password": "123456", "must_change_password": true, "student_university_id": "202610001", "password_reset_to_default": true}', '', 'تغيير كلمة المرور إلى الافتراضية (123456) وإرسال إشعار للطالب/الحساب (عبدالله محمد أحمد الشامي) بواسطة مدير فرع السكن (أ. سلطان العباسي)', '127.0.0.1', '2026-12-16 16:54:42.279273+03', NULL, 1, 7);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (59, 'طالب', 'UPDATE_RECORD', 'User', '12', NULL, '{"must_change_password": false, "self_password_change": true}', '', 'تغيير كلمة المرور بنجاح من قبل الطالب عبر واجهة الخدمات الذاتية', '127.0.0.1', '2026-12-16 16:55:03.541006+03', NULL, NULL, 12);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (60, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGOUT"}', '', 'تسجيل خروج من المنصة', '127.0.0.1', '2026-12-16 17:02:50.79651+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (61, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGIN", "roles": ["SYSTEM_ADMIN_STUDENT_AFFAIRS"]}', '', 'تسجيل دخول ناجح للمستخدم د. خالد العمري', '127.0.0.1', '2026-12-16 17:04:59.080948+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (62, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGOUT"}', '', 'تسجيل خروج من المنصة', '127.0.0.1', '2026-12-16 17:07:03.746586+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (63, 'طالب', 'UPDATE_RECORD', 'User', '12', NULL, '{"ref": "SU-PWD-14F56D", "event": "PASSWORD_RESET_REQUEST", "phone": "777123456", "identifier": "202610001"}', '', 'طلب استعادة كلمة مرور للحساب (202610001) برقم مرجعي (SU-PWD-14F56D)', '127.0.0.1', '2026-12-16 17:07:34.871871+03', NULL, NULL, 12);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (64, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGIN", "roles": ["SYSTEM_ADMIN_STUDENT_AFFAIRS"]}', '', 'تسجيل دخول ناجح للمستخدم د. خالد العمري', '127.0.0.1', '2026-12-16 17:07:51.259355+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (65, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGOUT"}', '', 'تسجيل خروج من المنصة', '127.0.0.1', '2026-12-16 17:13:21.219594+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (66, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGIN", "roles": ["SYSTEM_ADMIN_STUDENT_AFFAIRS"]}', '', 'تسجيل دخول ناجح للمستخدم د. خالد العمري', '127.0.0.1', '2026-12-16 17:13:31.040698+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (67, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGOUT"}', '', 'تسجيل خروج من المنصة', '127.0.0.1', '2026-12-16 17:15:56.741469+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (68, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGIN", "roles": ["SYSTEM_ADMIN_STUDENT_AFFAIRS"]}', '', 'تسجيل دخول ناجح للمستخدم د. خالد العمري', '127.0.0.1', '2026-12-16 17:20:21.028669+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (69, 'مسؤول النظام/نيابة شؤون الطلاب', 'LOGIN', 'User', '1', NULL, '{"event": "LOGOUT"}', '', 'تسجيل خروج من المنصة', '127.0.0.1', '2026-12-16 17:31:00.474098+03', NULL, NULL, 1);
INSERT INTO public.audit_reports_auditlog (id, user_role, action, model_name, object_id, old_values, new_values, reason, details, ip_address, "timestamp", academic_year_id, branch_id, user_id) VALUES (70, 'طالب', 'LOGIN', 'User', '12', NULL, '{"event": "LOGIN", "roles": ["STUDENT"]}', '', 'تسجيل دخول ناجح للمستخدم عبدالله الشامي', '127.0.0.1', '2026-12-16 17:31:42.669317+03', NULL, NULL, 12);


--
-- Data for Name: audit_reports_documenttemplate; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.audit_reports_documenttemplate (id, code, title, header_text, body_template, footer_signature_label, is_active, updated_at) VALUES (1, 'RESIDENCY_PROOF', 'إفادة سكن رسمية', 'الجمهورية اليمنية - جامعة صنعاء - نيابة شؤون الطلاب - الإدارة العامة للإسكان الجامعي', 'نموذج رسمي: إفادة سكن رسمية', 'اعتماد الإدارة المختصة والختم الرسمي', true, '2026-12-10 22:41:28.532296+03');
INSERT INTO public.audit_reports_documenttemplate (id, code, title, header_text, body_template, footer_signature_label, is_active, updated_at) VALUES (2, 'CHECKIN_PROTOCOL', 'محضر استلام غرفة وعهدة', 'الجمهورية اليمنية - جامعة صنعاء - نيابة شؤون الطلاب - الإدارة العامة للإسكان الجامعي', 'نموذج رسمي: محضر استلام غرفة وعهدة', 'اعتماد الإدارة المختصة والختم الرسمي', true, '2026-12-10 22:41:28.539347+03');
INSERT INTO public.audit_reports_documenttemplate (id, code, title, header_text, body_template, footer_signature_label, is_active, updated_at) VALUES (3, 'EVICTION_CERTIFICATE', 'سند براءة ذمة وإخلاء طرف', 'الجمهورية اليمنية - جامعة صنعاء - نيابة شؤون الطلاب - الإدارة العامة للإسكان الجامعي', 'نموذج رسمي: سند براءة ذمة وإخلاء طرف', 'اعتماد الإدارة المختصة والختم الرسمي', true, '2026-12-10 22:41:28.542858+03');
INSERT INTO public.audit_reports_documenttemplate (id, code, title, header_text, body_template, footer_signature_label, is_active, updated_at) VALUES (4, 'GUARDIAN_SUMMONS', 'خطاب استدعاء ولي أمر', 'الجمهورية اليمنية - جامعة صنعاء - نيابة شؤون الطلاب - الإدارة العامة للإسكان الجامعي', 'نموذج رسمي: خطاب استدعاء ولي أمر', 'اعتماد الإدارة المختصة والختم الرسمي', true, '2026-12-10 22:41:28.546322+03');
INSERT INTO public.audit_reports_documenttemplate (id, code, title, header_text, body_template, footer_signature_label, is_active, updated_at) VALUES (5, 'FINE_SETTLEMENT', 'سند تسوية غرامة إدارية', 'الجمهورية اليمنية - جامعة صنعاء - نيابة شؤون الطلاب - الإدارة العامة للإسكان الجامعي', 'نموذج رسمي: سند تسوية غرامة إدارية', 'اعتماد الإدارة المختصة والختم الرسمي', true, '2026-12-10 22:41:28.553066+03');


--
-- Data for Name: audit_reports_importjob; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.audit_reports_importjob (id, import_type, file_name, status, total_rows, valid_rows, error_rows, created_at, committed_at, uploaded_by_id) VALUES (1, 'STUDENTS_APPLICATIONS', 'sanaa_housing_students_template.xlsx', 'COMMITTED', 1, 1, 0, '2026-12-11 00:13:54.686469+03', '2026-12-11 00:14:48.950515+03', 1);


--
-- Data for Name: audit_reports_importrow; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.audit_reports_importrow (id, row_number, is_valid, raw_data, error_message, committed, job_id) VALUES (1, 1, true, '{"gpa": "91.50", "level": "المستوى الأول", "major": "علوم حاسوب", "phone": "777112233", "gender": "ذكر", "address": "تعز - القاهرة", "college": "كلية الحاسوب وتكنولوجيا المعلومات", "full_name": "أحمد محمد صالح الحميري", "governorate": "تعز", "national_id": "01010099887", "study_system": "GENERAL", "university_id": "202610501"}', '', true, 1);


--
-- Data for Name: audit_reports_issuedofficialdocument; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.audit_reports_issuedofficialdocument (id, reference_number, doc_category, rendered_payload, notes, issued_at, issued_by_id, residency_id, student_id, template_id) VALUES (1, 'SU-DOC-20261211-1001', 'RESIDENCY_PROOF', '{"branch": "فرع سكن الطلاب الجامعي", "college": "كلية الحاسوب وتكنولوجيا المعلومات", "student_name": "عبدالله محمد أحمد الشامي", "academic_year": "2026/2027م", "university_id": "202610001", "application_number": "APP-2026-00101"}', '', '2026-12-11 18:36:23.197178+03', 1, NULL, 1, NULL);
INSERT INTO public.audit_reports_issuedofficialdocument (id, reference_number, doc_category, rendered_payload, notes, issued_at, issued_by_id, residency_id, student_id, template_id) VALUES (2, 'SU-DOC-20261216-1002', 'RESIDENCY_PROOF', '{"branch": "فرع سكن الطلاب الجامعي", "college": "كلية الحاسوب وتكنولوجيا المعلومات", "student_name": "عبدالله محمد أحمد الشامي", "academic_year": "2026/2027م", "university_id": "202610001", "application_number": "APP-2026-00101"}', '', '2026-12-16 16:25:08.276611+03', 1, NULL, 1, NULL);


--
-- Data for Name: audit_reports_notification; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (1, 'APPLICATION_STATUS', 'تم استلام طلب التسكين (APP-2026-00101)', 'حالة طلبك الحالية: مقدم بانتظار المراجعة.', 'Application', '1', false, NULL, '2026-12-10 22:41:28.722543+03', NULL, 1);
INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (2, 'MEDICAL_SECURITY', 'صدرت نتيجة الفحص الطبي: لائق طبياً للسكن الجماعي', 'حالة طلبك (APP-2026-00101) الآن: محال للموافقة الأمنية.', 'MedicalResult', '1', false, NULL, '2026-12-10 22:41:32.550947+03', NULL, 1);
INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (3, 'MEDICAL_SECURITY', 'تحديث المراجعة الأمنية: موافقة أمنية معتمدة', 'حالة طلبك (APP-2026-00101) الآن: بانتظار سداد حافظة سار.', 'SecurityDecision', '1', false, NULL, '2026-12-10 22:41:32.629045+03', NULL, 1);
INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (4, 'APPLICATION_STATUS', 'تم اعتماد قبولك النهائي في السكن الجامعي!', 'اكتملت كافة إجراءات الطلب (APP-2026-00101) وأصبح جاهزاً لتخصيص السرير.', 'Application', '1', false, NULL, '2026-12-10 22:41:32.728412+03', NULL, 1);
INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (5, 'HOUSING_ALLOCATION', 'تم تخصيص سريرك السكني!', 'الموقع: مبنى الفاروق (أ) - غرفة (101) - سرير (B1). يرجى مراجعة مشرف المبنى لإتمام محضر الاستلام وتفعيل الإقامة.', 'Residency', '1', true, '2026-12-11 18:14:06.555502+03', '2026-12-10 22:41:32.886569+03', NULL, 1);
INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (6, 'HOUSING_ALLOCATION', 'تم تنفيذ طلب النقل السكني بنجاح', 'موقعك الجديد: مبنى الفاروق (أ) - غرفة (201) - سرير (B2).', 'ResidenceMovement', '1', false, NULL, '2026-12-13 16:45:08.60604+03', NULL, 1);
INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (7, 'HOUSING_ALLOCATION', 'تم استلام بلاغ فقدان/تلف البطاقة (CARD-1-00001)', 'تم تحويل بلاغك لوحدة نظم المعلومات لإصدار بطاقة ورقية بديلة.', 'HousingCardRecord', '1', false, NULL, '2026-12-13 21:30:56.514179+03', NULL, 1);
INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (8, 'APPLICATION_STATUS', 'طلب استعادة كلمة مرور (SU-PWD-E794DF)', 'طلب إعادة تعيين كلمة مرور للرقم الجامعي (202610001) — هاتف التواصل: 777123456.', '', '', true, '2026-12-16 16:39:07.87563+03', '2026-12-15 09:26:06.349228+03', 1, 1);
INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (9, 'APPLICATION_STATUS', 'طلب استعادة كلمة مرور (SU-PWD-E794DF)', 'طلب إعادة تعيين كلمة مرور للرقم الجامعي (202610001) — هاتف التواصل: 777123456.', '', '', true, '2026-12-16 16:39:07.87563+03', '2026-12-15 09:26:06.355137+03', 2, 1);
INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (10, 'APPLICATION_STATUS', 'طلب استعادة كلمة مرور (SU-PWD-E794DF)', 'طلب إعادة تعيين كلمة مرور للرقم الجامعي (202610001) — هاتف التواصل: 777123456.', '', '', true, '2026-12-16 16:39:07.87563+03', '2026-12-15 09:26:06.357564+03', 5, 1);
INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (19, 'APPLICATION_STATUS', 'طلب استعادة كلمة مرور (SU-PWD-14F56D)', 'تقدم المستخدم (202610001) بطلب إعادة تعيين كلمة المرور — هاتف التواصل: 777123456.', '', '', false, NULL, '2026-12-16 17:07:34.8855+03', 5, 1);
INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (20, 'APPLICATION_STATUS', 'طلب استعادة كلمة مرور (SU-PWD-14F56D)', 'تقدم المستخدم (202610001) بطلب إعادة تعيين كلمة المرور — هاتف التواصل: 777123456.', '', '', false, NULL, '2026-12-16 17:07:34.904643+03', 2, 1);
INSERT INTO public.audit_reports_notification (id, notification_type, title, message, related_model, related_object_id, is_read, read_at, created_at, recipient_user_id, student_id) VALUES (21, 'APPLICATION_STATUS', 'طلب استعادة كلمة مرور (SU-PWD-14F56D)', 'تقدم المستخدم (202610001) بطلب إعادة تعيين كلمة المرور — هاتف التواصل: 777123456.', '', '', true, '2026-12-16 17:08:27.728005+03', '2026-12-16 17:07:34.907355+03', 1, 1);


--
-- Data for Name: audit_reports_sensitiveaccesslog; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.audit_reports_sensitiveaccesslog (id, user_role, category, target_model, target_object_id, access_purpose, ip_address, accessed_at, branch_id, student_id, user_id) VALUES (1, 'مسؤول النظام/نيابة شؤون الطلاب', 'GUARDIAN_PROXY_DATA', 'Application', '1', 'مراجعة وتدقيق تفاصيل الطلب APP-2026-00101', '127.0.0.1', '2026-12-10 23:47:19.729736+03', 1, 1, 1);
INSERT INTO public.audit_reports_sensitiveaccesslog (id, user_role, category, target_model, target_object_id, access_purpose, ip_address, accessed_at, branch_id, student_id, user_id) VALUES (2, 'مسؤول النظام/نيابة شؤون الطلاب', 'DOCUMENT_VIEW_DOWNLOAD', 'DocumentVersion', '1', 'تنزيل الوثيقة البطاقة الشخصية (v1)', '127.0.0.1', '2026-12-10 23:47:28.540755+03', 1, 1, 1);
INSERT INTO public.audit_reports_sensitiveaccesslog (id, user_role, category, target_model, target_object_id, access_purpose, ip_address, accessed_at, branch_id, student_id, user_id) VALUES (3, 'مسؤول النظام/نيابة شؤون الطلاب', 'GUARDIAN_PROXY_DATA', 'Application', '2', 'مراجعة وتدقيق تفاصيل الطلب APP-2026-00102', '127.0.0.1', '2026-12-11 00:16:02.005044+03', 1, 2, 1);
INSERT INTO public.audit_reports_sensitiveaccesslog (id, user_role, category, target_model, target_object_id, access_purpose, ip_address, accessed_at, branch_id, student_id, user_id) VALUES (4, 'مسؤول النظام/نيابة شؤون الطلاب', 'GUARDIAN_PROXY_DATA', 'Application', '2', 'مراجعة وتدقيق تفاصيل الطلب APP-2026-00102', '127.0.0.1', '2026-12-11 18:12:26.972278+03', 1, 2, 1);
INSERT INTO public.audit_reports_sensitiveaccesslog (id, user_role, category, target_model, target_object_id, access_purpose, ip_address, accessed_at, branch_id, student_id, user_id) VALUES (5, 'مسؤول النظام/نيابة شؤون الطلاب', 'GUARDIAN_PROXY_DATA', 'Application', '1', 'مراجعة وتدقيق تفاصيل الطلب APP-2026-00101', '127.0.0.1', '2026-12-13 16:33:02.121271+03', 1, 1, 1);
INSERT INTO public.audit_reports_sensitiveaccesslog (id, user_role, category, target_model, target_object_id, access_purpose, ip_address, accessed_at, branch_id, student_id, user_id) VALUES (6, 'مسؤول النظام/نيابة شؤون الطلاب', 'GUARDIAN_PROXY_DATA', 'Application', '1', 'مراجعة وتدقيق تفاصيل الطلب APP-2026-00101', '127.0.0.1', '2026-12-13 22:09:36.215039+03', 1, 1, 1);
INSERT INTO public.audit_reports_sensitiveaccesslog (id, user_role, category, target_model, target_object_id, access_purpose, ip_address, accessed_at, branch_id, student_id, user_id) VALUES (7, 'مسؤول النظام/نيابة شؤون الطلاب', 'DOCUMENT_VIEW_DOWNLOAD', 'DocumentVersion', '1', 'تنزيل الوثيقة البطاقة الشخصية (v1)', '127.0.0.1', '2026-12-15 09:26:07.615052+03', 1, 1, 1);
INSERT INTO public.audit_reports_sensitiveaccesslog (id, user_role, category, target_model, target_object_id, access_purpose, ip_address, accessed_at, branch_id, student_id, user_id) VALUES (8, 'مسؤول النظام/نيابة شؤون الطلاب', 'GUARDIAN_PROXY_DATA', 'Application', '1', 'مراجعة وتدقيق تفاصيل الطلب APP-2026-00101', '127.0.0.1', '2026-12-16 16:58:57.741028+03', 1, 1, 1);
INSERT INTO public.audit_reports_sensitiveaccesslog (id, user_role, category, target_model, target_object_id, access_purpose, ip_address, accessed_at, branch_id, student_id, user_id) VALUES (9, 'مسؤول النظام/نيابة شؤون الطلاب', 'GUARDIAN_PROXY_DATA', 'Application', '1', 'مراجعة وتدقيق تفاصيل الطلب APP-2026-00101', '127.0.0.1', '2026-12-16 17:00:42.927519+03', 1, 1, 1);


--
-- Data for Name: governance_admissioncriterion; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (1, 'DISTANCE', 35.00, true, 1);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (2, 'GPA', 30.00, true, 1);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (3, 'COLLEGE_PRIORITY', 25.00, true, 1);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (4, 'STUDY_SYSTEM', 10.00, true, 1);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (5, 'DISTANCE', 35.00, true, 2);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (6, 'GPA', 30.00, true, 2);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (7, 'COLLEGE_PRIORITY', 25.00, true, 2);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (8, 'STUDY_SYSTEM', 10.00, true, 2);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (9, 'DISTANCE', 35.00, true, 3);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (10, 'GPA', 30.00, true, 3);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (11, 'COLLEGE_PRIORITY', 25.00, true, 3);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (12, 'STUDY_SYSTEM', 10.00, true, 3);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (13, 'DISTANCE', 35.00, true, 4);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (14, 'GPA', 30.00, true, 4);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (15, 'COLLEGE_PRIORITY', 25.00, true, 4);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (16, 'STUDY_SYSTEM', 10.00, true, 4);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (17, 'DISTANCE', 35.00, true, 5);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (18, 'GPA', 30.00, true, 5);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (19, 'COLLEGE_PRIORITY', 25.00, true, 5);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (20, 'STUDY_SYSTEM', 10.00, true, 5);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (21, 'DISTANCE', 35.00, true, 6);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (22, 'GPA', 30.00, true, 6);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (23, 'COLLEGE_PRIORITY', 25.00, true, 6);
INSERT INTO public.governance_admissioncriterion (id, code, weight, is_active, policy_id) VALUES (24, 'STUDY_SYSTEM', 10.00, true, 6);


--
-- Data for Name: governance_announcement; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_announcement (id, title, content, target_scope, status, priority, publish_from, publish_until, created_at, created_by_id, target_branch_id, target_building_id) VALUES (1, 'بدء استقبال طلبات التسكين والتجديد للعام الجامعي 2026/2027م', 'تعلن الإدارة العامة للإسكان الجامعي بجامعة صنعاء عن فتح بوابات التقديم والتجديد وفق السياسات المعتمدة.', 'ALL', 'PUBLISHED', true, NULL, NULL, '2026-12-10 22:41:32.967116+03', 2, NULL, NULL);


--
-- Data for Name: governance_announcementtarget; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: governance_bedstatushistory; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_bedstatushistory (id, old_status, new_status, reason, changed_at, bed_id, changed_by_id) VALUES (1, 'AVAILABLE', 'OCCUPIED', 'تخصيص سرير للطلب APP-2026-00101', '2026-12-10 22:41:32.787016+03', 1, 5);
INSERT INTO public.governance_bedstatushistory (id, old_status, new_status, reason, changed_at, bed_id, changed_by_id) VALUES (2, 'AVAILABLE', 'OCCUPIED', 'نقل الطالب عبدالله محمد أحمد الشامي بموجب طلب #2', '2026-12-13 16:45:08.518167+03', 10, 1);
INSERT INTO public.governance_bedstatushistory (id, old_status, new_status, reason, changed_at, bed_id, changed_by_id) VALUES (3, 'OCCUPIED', 'AVAILABLE', 'تحرير السرير بعد نقل الطالب عبدالله محمد أحمد الشامي إلى مبنى الفاروق (أ) - غرفة (201)', '2026-12-13 16:45:08.525738+03', 1, 1);


--
-- Data for Name: governance_criterionoption; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (1, 'حضرموت', 100.00, 1, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (2, 'المهرة', 100.00, 2, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (3, 'سقطرى', 100.00, 3, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (4, 'عدن', 95.00, 4, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (5, 'شبوة', 95.00, 5, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (6, 'لحج', 92.00, 6, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (7, 'أبين', 92.00, 7, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (8, 'تعز', 90.00, 8, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (9, 'الحديدة', 88.00, 9, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (10, 'الضالع', 86.00, 10, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (11, 'مأرب', 84.00, 11, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (12, 'الجوف', 84.00, 12, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (13, 'صعدة', 82.00, 13, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (14, 'البيضاء', 80.00, 14, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (15, 'إب', 78.00, 15, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (16, 'حجة', 75.00, 16, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (17, 'ريمة', 74.00, 17, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (18, 'ذمار', 68.00, 18, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (19, 'المحويت', 62.00, 19, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (20, 'عمران', 55.00, 20, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (21, 'صنعاء (الريف)', 40.00, 21, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (22, 'صنعاء', 40.00, 22, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (23, 'أمانة العاصمة', 0.00, 23, 1);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (24, 'طب', 100.00, 1, 3);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (25, 'صيدلة', 94.50, 2, 3);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (26, 'حاسوب', 89.00, 3, 3);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (27, 'هندسة', 83.50, 4, 3);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (28, 'بترول', 78.00, 5, 3);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (29, 'علوم', 72.50, 6, 3);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (30, 'زراعة', 67.00, 7, 3);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (31, 'تجارة', 61.50, 8, 3);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (32, 'تربية', 56.00, 9, 3);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (33, 'آداب', 50.50, 10, 3);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (34, 'شريعة', 45.00, 11, 3);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (35, 'GENERAL', 100.00, 1, 4);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (36, 'PARALLEL', 40.00, 2, 4);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (37, 'حضرموت', 100.00, 1, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (38, 'المهرة', 100.00, 2, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (39, 'سقطرى', 100.00, 3, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (40, 'عدن', 95.00, 4, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (41, 'شبوة', 95.00, 5, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (42, 'لحج', 92.00, 6, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (43, 'أبين', 92.00, 7, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (44, 'تعز', 90.00, 8, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (45, 'الحديدة', 88.00, 9, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (46, 'الضالع', 86.00, 10, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (47, 'مأرب', 84.00, 11, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (48, 'الجوف', 84.00, 12, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (49, 'صعدة', 82.00, 13, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (50, 'البيضاء', 80.00, 14, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (51, 'إب', 78.00, 15, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (52, 'حجة', 75.00, 16, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (53, 'ريمة', 74.00, 17, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (54, 'ذمار', 68.00, 18, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (55, 'المحويت', 62.00, 19, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (56, 'عمران', 55.00, 20, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (57, 'صنعاء (الريف)', 40.00, 21, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (58, 'صنعاء', 40.00, 22, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (59, 'أمانة العاصمة', 0.00, 23, 5);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (60, 'طب', 100.00, 1, 7);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (61, 'صيدلة', 94.50, 2, 7);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (62, 'حاسوب', 89.00, 3, 7);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (63, 'هندسة', 83.50, 4, 7);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (64, 'بترول', 78.00, 5, 7);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (65, 'علوم', 72.50, 6, 7);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (66, 'زراعة', 67.00, 7, 7);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (67, 'تجارة', 61.50, 8, 7);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (68, 'تربية', 56.00, 9, 7);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (69, 'آداب', 50.50, 10, 7);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (70, 'شريعة', 45.00, 11, 7);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (71, 'GENERAL', 100.00, 1, 8);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (72, 'PARALLEL', 40.00, 2, 8);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (73, 'حضرموت', 100.00, 1, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (74, 'المهرة', 100.00, 2, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (75, 'سقطرى', 100.00, 3, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (76, 'عدن', 95.00, 4, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (77, 'شبوة', 95.00, 5, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (78, 'لحج', 92.00, 6, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (79, 'أبين', 92.00, 7, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (80, 'تعز', 90.00, 8, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (81, 'الحديدة', 88.00, 9, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (82, 'الضالع', 86.00, 10, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (83, 'مأرب', 84.00, 11, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (84, 'الجوف', 84.00, 12, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (85, 'صعدة', 82.00, 13, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (86, 'البيضاء', 80.00, 14, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (87, 'إب', 78.00, 15, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (88, 'حجة', 75.00, 16, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (89, 'ريمة', 74.00, 17, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (90, 'ذمار', 68.00, 18, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (91, 'المحويت', 62.00, 19, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (92, 'عمران', 55.00, 20, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (93, 'صنعاء (الريف)', 40.00, 21, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (94, 'صنعاء', 40.00, 22, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (95, 'أمانة العاصمة', 0.00, 23, 9);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (96, 'طب', 100.00, 1, 11);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (97, 'صيدلة', 94.50, 2, 11);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (98, 'حاسوب', 89.00, 3, 11);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (99, 'هندسة', 83.50, 4, 11);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (100, 'بترول', 78.00, 5, 11);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (101, 'علوم', 72.50, 6, 11);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (102, 'زراعة', 67.00, 7, 11);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (103, 'تجارة', 61.50, 8, 11);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (104, 'تربية', 56.00, 9, 11);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (105, 'آداب', 50.50, 10, 11);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (106, 'شريعة', 45.00, 11, 11);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (107, 'GENERAL', 100.00, 1, 12);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (108, 'PARALLEL', 40.00, 2, 12);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (109, 'حضرموت', 100.00, 1, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (110, 'المهرة', 100.00, 2, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (111, 'سقطرى', 100.00, 3, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (112, 'عدن', 95.00, 4, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (113, 'شبوة', 95.00, 5, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (114, 'لحج', 92.00, 6, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (115, 'أبين', 92.00, 7, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (116, 'تعز', 90.00, 8, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (117, 'الحديدة', 88.00, 9, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (118, 'الضالع', 86.00, 10, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (119, 'مأرب', 84.00, 11, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (120, 'الجوف', 84.00, 12, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (121, 'صعدة', 82.00, 13, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (122, 'البيضاء', 80.00, 14, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (123, 'إب', 78.00, 15, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (124, 'حجة', 75.00, 16, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (125, 'ريمة', 74.00, 17, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (126, 'ذمار', 68.00, 18, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (127, 'المحويت', 62.00, 19, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (128, 'عمران', 55.00, 20, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (129, 'صنعاء (الريف)', 40.00, 21, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (130, 'صنعاء', 40.00, 22, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (131, 'أمانة العاصمة', 0.00, 23, 13);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (132, 'طب', 100.00, 1, 15);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (133, 'صيدلة', 94.50, 2, 15);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (134, 'حاسوب', 89.00, 3, 15);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (135, 'هندسة', 83.50, 4, 15);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (136, 'بترول', 78.00, 5, 15);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (137, 'علوم', 72.50, 6, 15);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (138, 'زراعة', 67.00, 7, 15);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (139, 'تجارة', 61.50, 8, 15);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (140, 'تربية', 56.00, 9, 15);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (141, 'آداب', 50.50, 10, 15);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (142, 'شريعة', 45.00, 11, 15);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (143, 'GENERAL', 100.00, 1, 16);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (144, 'PARALLEL', 40.00, 2, 16);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (145, 'حضرموت', 100.00, 1, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (146, 'المهرة', 100.00, 2, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (147, 'سقطرى', 100.00, 3, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (148, 'عدن', 95.00, 4, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (149, 'شبوة', 95.00, 5, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (150, 'لحج', 92.00, 6, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (151, 'أبين', 92.00, 7, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (152, 'تعز', 90.00, 8, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (153, 'الحديدة', 88.00, 9, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (154, 'الضالع', 86.00, 10, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (155, 'مأرب', 84.00, 11, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (156, 'الجوف', 84.00, 12, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (157, 'صعدة', 82.00, 13, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (158, 'البيضاء', 80.00, 14, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (159, 'إب', 78.00, 15, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (160, 'حجة', 75.00, 16, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (161, 'ريمة', 74.00, 17, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (162, 'ذمار', 68.00, 18, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (163, 'المحويت', 62.00, 19, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (164, 'عمران', 55.00, 20, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (165, 'صنعاء (الريف)', 40.00, 21, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (166, 'صنعاء', 40.00, 22, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (167, 'أمانة العاصمة', 0.00, 23, 17);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (168, 'طب', 100.00, 1, 19);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (169, 'صيدلة', 94.50, 2, 19);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (170, 'حاسوب', 89.00, 3, 19);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (171, 'هندسة', 83.50, 4, 19);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (172, 'بترول', 78.00, 5, 19);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (173, 'علوم', 72.50, 6, 19);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (174, 'زراعة', 67.00, 7, 19);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (175, 'تجارة', 61.50, 8, 19);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (176, 'تربية', 56.00, 9, 19);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (177, 'آداب', 50.50, 10, 19);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (178, 'شريعة', 45.00, 11, 19);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (179, 'GENERAL', 100.00, 1, 20);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (180, 'PARALLEL', 40.00, 2, 20);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (181, 'حضرموت', 100.00, 1, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (182, 'المهرة', 100.00, 2, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (183, 'سقطرى', 100.00, 3, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (184, 'عدن', 95.00, 4, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (185, 'شبوة', 95.00, 5, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (186, 'لحج', 92.00, 6, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (187, 'أبين', 92.00, 7, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (188, 'تعز', 90.00, 8, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (189, 'الحديدة', 88.00, 9, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (190, 'الضالع', 86.00, 10, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (191, 'مأرب', 84.00, 11, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (192, 'الجوف', 84.00, 12, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (193, 'صعدة', 82.00, 13, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (194, 'البيضاء', 80.00, 14, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (195, 'إب', 78.00, 15, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (196, 'حجة', 75.00, 16, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (197, 'ريمة', 74.00, 17, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (198, 'ذمار', 68.00, 18, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (199, 'المحويت', 62.00, 19, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (200, 'عمران', 55.00, 20, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (201, 'صنعاء (الريف)', 40.00, 21, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (202, 'صنعاء', 40.00, 22, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (203, 'أمانة العاصمة', 0.00, 23, 21);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (204, 'طب', 100.00, 1, 23);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (205, 'صيدلة', 94.50, 2, 23);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (206, 'حاسوب', 89.00, 3, 23);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (207, 'هندسة', 83.50, 4, 23);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (208, 'بترول', 78.00, 5, 23);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (209, 'علوم', 72.50, 6, 23);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (210, 'زراعة', 67.00, 7, 23);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (211, 'تجارة', 61.50, 8, 23);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (212, 'تربية', 56.00, 9, 23);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (213, 'آداب', 50.50, 10, 23);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (214, 'شريعة', 45.00, 11, 23);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (215, 'GENERAL', 100.00, 1, 24);
INSERT INTO public.governance_criterionoption (id, option_key, normalized_score, priority_rank, criterion_id) VALUES (216, 'PARALLEL', 40.00, 2, 24);


--
-- Data for Name: governance_eligibilityrule; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: governance_housingyearbranch; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_housingyearbranch (id, is_operational, total_capacity, freshmen_capacity, renewal_capacity, freshmen_portal_open, freshmen_apply_start, freshmen_apply_end, renewal_portal_open, renewal_start, renewal_end, require_guardian_data, require_proxy_data, appeal_window_days, waitlist_response_hours, max_leave_days_per_request, late_curfew_time, academic_year_id, branch_id, freshmen_fee_amount, renewal_fee_amount) VALUES (1, true, 1500, 900, 600, false, NULL, NULL, false, NULL, NULL, true, false, 7, 48, 14, '22:00:00', 1, 1, 45000.00, 35000.00);
INSERT INTO public.governance_housingyearbranch (id, is_operational, total_capacity, freshmen_capacity, renewal_capacity, freshmen_portal_open, freshmen_apply_start, freshmen_apply_end, renewal_portal_open, renewal_start, renewal_end, require_guardian_data, require_proxy_data, appeal_window_days, waitlist_response_hours, max_leave_days_per_request, late_curfew_time, academic_year_id, branch_id, freshmen_fee_amount, renewal_fee_amount) VALUES (2, true, 1200, 720, 480, false, NULL, NULL, false, NULL, NULL, true, true, 7, 48, 14, '22:00:00', 1, 2, 45000.00, 35000.00);
INSERT INTO public.governance_housingyearbranch (id, is_operational, total_capacity, freshmen_capacity, renewal_capacity, freshmen_portal_open, freshmen_apply_start, freshmen_apply_end, renewal_portal_open, renewal_start, renewal_end, require_guardian_data, require_proxy_data, appeal_window_days, waitlist_response_hours, max_leave_days_per_request, late_curfew_time, academic_year_id, branch_id, freshmen_fee_amount, renewal_fee_amount) VALUES (5, true, 1500, 900, 600, true, '2029-01-16', '2029-01-31', true, '2029-01-01', '2029-01-15', true, false, 7, 48, 14, '22:00:00', 3, 1, 45000.00, 35000.00);
INSERT INTO public.governance_housingyearbranch (id, is_operational, total_capacity, freshmen_capacity, renewal_capacity, freshmen_portal_open, freshmen_apply_start, freshmen_apply_end, renewal_portal_open, renewal_start, renewal_end, require_guardian_data, require_proxy_data, appeal_window_days, waitlist_response_hours, max_leave_days_per_request, late_curfew_time, academic_year_id, branch_id, freshmen_fee_amount, renewal_fee_amount) VALUES (6, true, 1200, 720, 480, true, '2029-01-16', '2029-01-31', true, '2029-01-01', '2029-01-15', true, true, 7, 48, 14, '22:00:00', 3, 2, 45000.00, 35000.00);
INSERT INTO public.governance_housingyearbranch (id, is_operational, total_capacity, freshmen_capacity, renewal_capacity, freshmen_portal_open, freshmen_apply_start, freshmen_apply_end, renewal_portal_open, renewal_start, renewal_end, require_guardian_data, require_proxy_data, appeal_window_days, waitlist_response_hours, max_leave_days_per_request, late_curfew_time, academic_year_id, branch_id, freshmen_fee_amount, renewal_fee_amount) VALUES (3, true, 1500, 900, 600, false, NULL, NULL, false, NULL, NULL, true, false, 7, 48, 14, '22:00:00', 2, 1, 45000.00, 35000.00);
INSERT INTO public.governance_housingyearbranch (id, is_operational, total_capacity, freshmen_capacity, renewal_capacity, freshmen_portal_open, freshmen_apply_start, freshmen_apply_end, renewal_portal_open, renewal_start, renewal_end, require_guardian_data, require_proxy_data, appeal_window_days, waitlist_response_hours, max_leave_days_per_request, late_curfew_time, academic_year_id, branch_id, freshmen_fee_amount, renewal_fee_amount) VALUES (4, true, 1200, 720, 480, false, NULL, NULL, false, NULL, NULL, true, true, 7, 48, 14, '22:00:00', 2, 2, 45000.00, 35000.00);


--
-- Data for Name: governance_roomstatushistory; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: governance_stagedeadline; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: governance_tiebreakrule; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (1, 'SYSTEM_FIRST', 1, 1);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (2, 'GPA_DESC', 2, 1);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (3, 'DISTANCE_DESC', 3, 1);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (4, 'LEVEL_ASC', 4, 1);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (5, 'APPLICATION_TIME_ASC', 5, 1);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (6, 'SYSTEM_FIRST', 1, 2);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (7, 'GPA_DESC', 2, 2);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (8, 'DISTANCE_DESC', 3, 2);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (9, 'LEVEL_ASC', 4, 2);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (10, 'APPLICATION_TIME_ASC', 5, 2);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (11, 'SYSTEM_FIRST', 1, 3);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (12, 'GPA_DESC', 2, 3);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (13, 'DISTANCE_DESC', 3, 3);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (14, 'LEVEL_ASC', 4, 3);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (15, 'APPLICATION_TIME_ASC', 5, 3);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (16, 'SYSTEM_FIRST', 1, 4);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (17, 'GPA_DESC', 2, 4);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (18, 'DISTANCE_DESC', 3, 4);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (19, 'LEVEL_ASC', 4, 4);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (20, 'APPLICATION_TIME_ASC', 5, 4);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (21, 'SYSTEM_FIRST', 1, 5);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (22, 'GPA_DESC', 2, 5);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (23, 'DISTANCE_DESC', 3, 5);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (24, 'LEVEL_ASC', 4, 5);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (25, 'APPLICATION_TIME_ASC', 5, 5);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (26, 'SYSTEM_FIRST', 1, 6);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (27, 'GPA_DESC', 2, 6);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (28, 'DISTANCE_DESC', 3, 6);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (29, 'LEVEL_ASC', 4, 6);
INSERT INTO public.governance_tiebreakrule (id, rule_code, priority_order, policy_id) VALUES (30, 'APPLICATION_TIME_ASC', 5, 6);


--
-- Data for Name: integrations_medicalcase; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.integrations_medicalcase (id, current_status, requires_special_accommodation, accommodation_directive, referred_at, updated_at, application_id) VALUES (1, 'FIT', false, '', '2026-12-10 22:41:32.503663+03', '2026-12-10 22:41:32.523841+03', 1);


--
-- Data for Name: integrations_medicalresult; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.integrations_medicalresult (id, result_number, status, hospital_name, doctor_name, notes, confidential_clinical_reference, has_confidential_diagnosis, is_current, examined_at, medical_case_id, recorded_by_id) VALUES (1, 1, 'FIT', 'مستشفى الكويت الجامعي', 'د. عصام المجاهد', 'لائق طبياً للسكن الجماعي', '', true, true, '2026-12-10 22:41:32.5206+03', 1, 10);


--
-- Data for Name: integrations_securitycase; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.integrations_securitycase (id, current_status, referred_at, updated_at, application_id) VALUES (1, 'APPROVED', '2026-12-10 22:41:32.535043+03', '2026-12-10 22:41:32.591411+03', 1);


--
-- Data for Name: integrations_securitydecision; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.integrations_securitydecision (id, decision_number, status, officer_name, reason_and_notes, is_current, reviewed_at, recorded_by_id, security_case_id) VALUES (1, 1, 'APPROVED', 'م. ناصر الزبيري', 'موافقة أمنية معتمدة', true, '2026-12-10 22:41:32.588164+03', 11, 1);


--
-- Data for Name: operations_violationtype; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_violationtype (id, code, name, severity, default_fine_amount, is_active) VALUES (1, 'CURFEW', 'تأخر عن موعد الإغلاق دون تصريح', 'MEDIUM', 2000.00, true);
INSERT INTO public.operations_violationtype (id, code, name, severity, default_fine_amount, is_active) VALUES (2, 'DAMAGE', 'إتلاف عهدة أو أثاث سكني', 'MEDIUM', 5000.00, true);


--
-- Data for Name: operations_violation; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: integrations_grievanceappeal; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: integrations_appealdecision; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: integrations_saarhafitharecord; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.integrations_saarhafitharecord (id, voucher_purpose, hafitha_number, amount, status, payment_channel, saar_transaction_ref, issued_at, expires_at, paid_at, last_synced_at, exception_receipt_path, exception_receipt_notes, application_id, exception_reviewed_by_id) VALUES (1, 'FRESHMEN', 'SAAR-1-202610001-01', 45000.00, 'PAID', 'كريمي جوال / فروع الكريمي (سار)', 'SAAR-TX-1-202612101941', '2026-12-10 22:41:32.618698+03', '2026-12-20', '2026-12-10 22:41:32.650447+03', '2026-12-10 22:41:32.650713+03', '', '', 1, NULL);


--
-- Data for Name: integrations_finaladmission; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.integrations_finaladmission (id, notes, approved_at, application_id, approved_by_id, appeal_override_id, medical_result_id, paid_voucher_id, security_decision_id) VALUES (1, '', '2026-12-10 22:41:32.700137+03', 1, 4, NULL, 1, 1, 1);


--
-- Data for Name: integrations_integrationtransaction; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.integrations_integrationtransaction (id, external_system, operation, student_university_id, request_payload, response_payload, outcome, error_message, executed_at, application_id) VALUES (1, 'SAAR_ACADEMIC', 'FETCH_ACADEMIC_PROFILE', '202610001', '{"operation": "FETCH_ACADEMIC_PROFILE", "university_id": "202610001"}', '{"gpa": "98.00", "level": "المستوى الأول", "major": "هندسة مدنية", "college": "كلية الهندسة", "is_dismissed": false, "is_graduated": false, "study_system": "PARALLEL", "university_id": "202610001", "saar_reference": "SAAR-ACAD-202610001-7448", "enrollment_status": "مقيد منتظم"}', 'SUCCESS', '', '2026-12-10 22:41:28.584839+03', NULL);
INSERT INTO public.integrations_integrationtransaction (id, external_system, operation, student_university_id, request_payload, response_payload, outcome, error_message, executed_at, application_id) VALUES (2, 'SAAR_FINANCE', 'SYNC_ISSUED_VOUCHER', '202610001', '{"purpose": "FRESHMEN", "university_id": "202610001", "application_number": "APP-2026-00101"}', '{"amount": "45000.00", "status": "UNPAID", "purpose": "FRESHMEN", "expires_at": "2026-12-20", "hafitha_number": "SAAR-1-202610001-01", "payment_channel": "كريمي جوال / فروع الكريمي (سار)"}', 'SUCCESS', '', '2026-12-10 22:41:32.621234+03', 1);
INSERT INTO public.integrations_integrationtransaction (id, external_system, operation, student_university_id, request_payload, response_payload, outcome, error_message, executed_at, application_id) VALUES (3, 'SAAR_FINANCE', 'CHECK_VOUCHER_STATUS', '202610001', '{"hafitha_number": "SAAR-1-202610001-01"}', '{"new_status": "PAID", "old_status": "UNPAID", "saar_transaction_ref": "SAAR-TX-1-202612101941"}', 'SUCCESS', '', '2026-12-10 22:41:32.653688+03', 1);
INSERT INTO public.integrations_integrationtransaction (id, external_system, operation, student_university_id, request_payload, response_payload, outcome, error_message, executed_at, application_id) VALUES (4, 'SAAR_ACADEMIC', 'FETCH_ACADEMIC_PROFILE', '202610001', '{"operation": "FETCH_ACADEMIC_PROFILE", "university_id": "202610001"}', '{"gpa": "98.00", "level": "المستوى الأول", "major": "هندسة مدنية", "college": "كلية الهندسة", "is_dismissed": false, "is_graduated": false, "study_system": "PARALLEL", "university_id": "202610001", "saar_reference": "SAAR-ACAD-202610001-7448", "enrollment_status": "مقيد منتظم"}', 'SUCCESS', '', '2026-12-13 16:51:36.512268+03', NULL);
INSERT INTO public.integrations_integrationtransaction (id, external_system, operation, student_university_id, request_payload, response_payload, outcome, error_message, executed_at, application_id) VALUES (5, 'SAAR_ACADEMIC', 'FETCH_ACADEMIC_PROFILE', '202610001', '{"operation": "FETCH_ACADEMIC_PROFILE", "university_id": "202610001"}', '{"gpa": "98.00", "level": "المستوى الأول", "major": "هندسة مدنية", "college": "كلية الهندسة", "is_dismissed": false, "is_graduated": false, "study_system": "PARALLEL", "university_id": "202610001", "saar_reference": "SAAR-ACAD-202610001-7448", "enrollment_status": "مقيد منتظم"}', 'SUCCESS', '', '2026-12-13 21:08:28.500535+03', NULL);
INSERT INTO public.integrations_integrationtransaction (id, external_system, operation, student_university_id, request_payload, response_payload, outcome, error_message, executed_at, application_id) VALUES (6, 'SAAR_ACADEMIC', 'FETCH_ACADEMIC_PROFILE', '202610001', '{"operation": "FETCH_ACADEMIC_PROFILE", "university_id": "202610001"}', '{"gpa": "98.00", "level": "المستوى الأول", "major": "هندسة مدنية", "college": "كلية الهندسة", "is_dismissed": false, "is_graduated": false, "study_system": "PARALLEL", "university_id": "202610001", "saar_reference": "SAAR-ACAD-202610001-7448", "enrollment_status": "مقيد منتظم"}', 'SUCCESS', '', '2026-12-13 21:10:53.099831+03', NULL);
INSERT INTO public.integrations_integrationtransaction (id, external_system, operation, student_university_id, request_payload, response_payload, outcome, error_message, executed_at, application_id) VALUES (7, 'SAAR_ACADEMIC', 'FETCH_ACADEMIC_PROFILE', '202610001', '{"operation": "FETCH_ACADEMIC_PROFILE", "university_id": "202610001"}', '{"gpa": "98.00", "level": "المستوى الأول", "major": "هندسة مدنية", "college": "كلية الهندسة", "is_dismissed": false, "is_graduated": false, "study_system": "PARALLEL", "university_id": "202610001", "saar_reference": "SAAR-ACAD-202610001-7448", "enrollment_status": "مقيد منتظم"}', 'SUCCESS', '', '2026-12-13 21:12:23.762573+03', NULL);
INSERT INTO public.integrations_integrationtransaction (id, external_system, operation, student_university_id, request_payload, response_payload, outcome, error_message, executed_at, application_id) VALUES (8, 'SAAR_ACADEMIC', 'FETCH_ACADEMIC_PROFILE', '202610001', '{"operation": "FETCH_ACADEMIC_PROFILE", "university_id": "202610001"}', '{"gpa": "98.00", "level": "المستوى الأول", "major": "هندسة مدنية", "college": "كلية الهندسة", "is_dismissed": false, "is_graduated": false, "study_system": "PARALLEL", "university_id": "202610001", "saar_reference": "SAAR-ACAD-202610001-7448", "enrollment_status": "مقيد منتظم"}', 'SUCCESS', '', '2026-12-13 21:19:54.172641+03', NULL);
INSERT INTO public.integrations_integrationtransaction (id, external_system, operation, student_university_id, request_payload, response_payload, outcome, error_message, executed_at, application_id) VALUES (9, 'SAAR_ACADEMIC', 'FETCH_ACADEMIC_PROFILE', '202610001', '{"operation": "FETCH_ACADEMIC_PROFILE", "university_id": "202610001"}', '{"gpa": "98.00", "level": "المستوى الأول", "major": "هندسة مدنية", "college": "كلية الهندسة", "is_dismissed": false, "is_graduated": false, "study_system": "PARALLEL", "university_id": "202610001", "saar_reference": "SAAR-ACAD-202610001-7448", "enrollment_status": "مقيد منتظم"}', 'SUCCESS', '', '2026-12-13 21:30:03.285487+03', NULL);
INSERT INTO public.integrations_integrationtransaction (id, external_system, operation, student_university_id, request_payload, response_payload, outcome, error_message, executed_at, application_id) VALUES (10, 'SAAR_ACADEMIC', 'FETCH_ACADEMIC_PROFILE', '202610001', '{"operation": "FETCH_ACADEMIC_PROFILE", "university_id": "202610001"}', '{"gpa": "98.00", "level": "المستوى الأول", "major": "هندسة مدنية", "college": "كلية الهندسة", "is_dismissed": false, "is_graduated": false, "study_system": "PARALLEL", "university_id": "202610001", "saar_reference": "SAAR-ACAD-202610001-7448", "enrollment_status": "مقيد منتظم"}', 'SUCCESS', '', '2026-12-13 21:51:53.103158+03', NULL);
INSERT INTO public.integrations_integrationtransaction (id, external_system, operation, student_university_id, request_payload, response_payload, outcome, error_message, executed_at, application_id) VALUES (11, 'SAAR_ACADEMIC', 'FETCH_ACADEMIC_PROFILE', '202610001', '{"operation": "FETCH_ACADEMIC_PROFILE", "university_id": "202610001"}', '{"gpa": "98.00", "level": "المستوى الأول", "major": "هندسة مدنية", "college": "كلية الهندسة", "is_dismissed": false, "is_graduated": false, "study_system": "PARALLEL", "university_id": "202610001", "saar_reference": "SAAR-ACAD-202610001-7448", "enrollment_status": "مقيد منتظم"}', 'SUCCESS', '', '2026-12-13 22:01:52.078782+03', NULL);


--
-- Data for Name: operations_allocationproposal; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_custodyitem; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_custodyitem (id, item_name, item_code, category, condition, status, assigned_at, returned_at, building_id, room_id, student_id, residency_id) VALUES (1, 'سرير حديدي + مرتبة طبية + دولاب', 'AST-2026-001', 'أثاث غرفة', 'ممتاز', 'IN_STOCK', '2026-12-10 22:41:32.919015+03', '2026-12-13 22:34:08.352736+03', 1, 1, NULL, NULL);


--
-- Data for Name: operations_assetassignment; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_attendanceshift; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_attendanceshift (id, name, start_time, end_time, is_active, branch_id) VALUES (1, 'الوردية المسائية (09:00 م)', '21:00:00', '23:00:00', true, 1);
INSERT INTO public.operations_attendanceshift (id, name, start_time, end_time, is_active, branch_id) VALUES (2, 'الوردية المسائية (09:00 م)', '21:00:00', '23:00:00', true, 2);


--
-- Data for Name: operations_attendancesheet; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_leavetype; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_leavetype (id, code, name, max_days, requires_guardian_verification_for_female, is_active) VALUES (1, 'FAMILY', 'إجازة أسرية / سفر', 14, true, true);
INSERT INTO public.operations_leavetype (id, code, name, max_days, requires_guardian_verification_for_female, is_active) VALUES (2, 'MEDICAL', 'إجازة مرضية', 10, true, true);


--
-- Data for Name: operations_leaverequest; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_dailyattendance; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_attendancehistory; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_bedallocation; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_bedallocation (id, is_manual_override, override_reason, allocated_at, allocated_by_id, application_id, bed_id, proposal_id) VALUES (1, false, 'توزيع قاعدي معتمد', '2026-12-10 22:41:32.81443+03', 5, 1, 1, NULL);


--
-- Data for Name: operations_bedreservation; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_customcardtheme; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_evictionclearance; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_evictionchecklistitem; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_finesettlement; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_guardiancontactlog; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_guesthostingrequest; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_guestresidentapproval; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_housingcardglobaltheme; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_housingcardglobaltheme (id, active_theme, custom_title, enable_hologram, enable_barcode, enable_smart_chip, updated_at, updated_by_id) VALUES (1, 'CLASSIC_GREEN', 'بطاقة السكن الجامعي', true, true, true, '2026-12-10 22:41:28.521212+03', NULL);


--
-- Data for Name: operations_housingcardrecord; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_housingcardrecord (id, card_number, issue_type, card_theme, student_barcode, status, print_count, cancellation_reason, issued_at, cancelled_at, issued_by_id, residency_id) VALUES (1, 'CARD-1-00001', 'INITIAL', 'CLASSIC_GREEN', 'SU-202610001-V1', 'ACTIVE', 1, '', '2026-12-10 22:41:32.870887+03', NULL, 5, 1);


--
-- Data for Name: operations_latepermit; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_latepermit (id, permit_category, permit_date, expected_return_time, reason, qr_token, supervisor_review_status, status, reject_reason, used_at, created_at, approved_by_id, branch_id, building_id, reviewed_by_supervisor_id, student_id, verified_at_gate_by_id, residency_id) VALUES (1, 'LATE_RETURN', '2026-12-10', '11:30 م', 'مناقشة مشروع تخرج في المعمل', 'SU-LP-9891EE86D78E', 'PENDING', 'APPROVED', '', NULL, '2026-12-10 22:41:32.934221+03', 7, 1, 1, NULL, 1, NULL, 1);


--
-- Data for Name: operations_leavedecision; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_residencebedassignment; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_residencebedassignment (id, assignment_type, is_current, assigned_from, assigned_until, assigned_by_id, bed_id, building_id, room_id, residency_id) VALUES (1, 'INITIAL', false, '2026-12-10 22:41:32.836798+03', '2026-12-13 16:45:08.526883+03', 5, 1, 1, 1, 1);
INSERT INTO public.operations_residencebedassignment (id, assignment_type, is_current, assigned_from, assigned_until, assigned_by_id, bed_id, building_id, room_id, residency_id) VALUES (2, 'TRANSFER', true, '2026-12-13 16:45:08.558565+03', NULL, 1, 10, 1, 3, 1);


--
-- Data for Name: operations_residencecheckin; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_roomtransferrequest; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_roomtransferrequest (id, transfer_type, reason, status, reject_reason, requested_at, executed_at, approved_by_id, requested_by_id, residency_id, source_bed_id, source_building_id, source_room_id, target_bed_id, target_building_id, target_room_id) VALUES (1, 'ADMIN_DIRECT', 'لىليل', 'REJECTED', 'انت مريض', '2026-12-13 16:40:08.407378+03', NULL, 1, 1, 1, 1, 1, 1, 21, 2, 6);
INSERT INTO public.operations_roomtransferrequest (id, transfer_type, reason, status, reject_reason, requested_at, executed_at, approved_by_id, requested_by_id, residency_id, source_bed_id, source_building_id, source_room_id, target_bed_id, target_building_id, target_room_id) VALUES (2, 'ADMIN_DIRECT', 'رر', 'APPROVED', NULL, '2026-12-13 16:45:05.296302+03', '2026-12-13 16:45:08.526883+03', 1, 1, 1, 1, 1, 1, 10, 1, 3);


--
-- Data for Name: operations_residencemovement; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_residencemovement (id, reason, moved_at, from_bed_id, moved_by_id, to_bed_id, residency_id, transfer_request_id) VALUES (1, 'رر', '2026-12-13 16:45:08.591182+03', 1, 1, 10, 1, 2);


--
-- Data for Name: operations_studentpersonalitem; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: operations_violationyearfee; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public.operations_violationyearfee (id, fine_amount, default_penalty_action, updated_at, academic_year_id, updated_by_id, violation_type_id) VALUES (1, 2000.00, 'إنذار كتابي وغرامة إدارية', '2026-12-13 22:33:15.895342+03', 3, NULL, 1);
INSERT INTO public.operations_violationyearfee (id, fine_amount, default_penalty_action, updated_at, academic_year_id, updated_by_id, violation_type_id) VALUES (2, 5000.00, 'إنذار كتابي وغرامة إدارية', '2026-12-13 22:33:15.989174+03', 3, NULL, 2);


--
-- Name: accounts_permission_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.accounts_permission_id_seq', 1, false);


--
-- Name: accounts_role_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.accounts_role_id_seq', 11, true);


--
-- Name: accounts_rolepermission_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.accounts_rolepermission_id_seq', 1, false);


--
-- Name: accounts_user_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.accounts_user_id_seq', 12, true);


--
-- Name: accounts_userrole_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.accounts_userrole_id_seq', 12, true);


--
-- Name: admissions_academicsnapshot_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_academicsnapshot_id_seq', 2, true);


--
-- Name: admissions_admissiondecision_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_admissiondecision_id_seq', 1, false);


--
-- Name: admissions_application_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_application_id_seq', 2, true);


--
-- Name: admissions_applicationdocument_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_applicationdocument_id_seq', 2, true);


--
-- Name: admissions_applicationrevision_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_applicationrevision_id_seq', 1, false);


--
-- Name: admissions_applicationsequence_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_applicationsequence_id_seq', 1, true);


--
-- Name: admissions_applicationstatushistory_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_applicationstatushistory_id_seq', 5, true);


--
-- Name: admissions_criterionscore_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_criterionscore_id_seq', 1, false);


--
-- Name: admissions_documentreview_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_documentreview_id_seq', 1, false);


--
-- Name: admissions_documenttype_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_documenttype_id_seq', 1, false);


--
-- Name: admissions_documentversion_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_documentversion_id_seq', 2, true);


--
-- Name: admissions_eligibilityevaluation_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_eligibilityevaluation_id_seq', 1, false);


--
-- Name: admissions_rankingbatch_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_rankingbatch_id_seq', 1, false);


--
-- Name: admissions_rankingresult_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_rankingresult_id_seq', 1, false);


--
-- Name: admissions_renewalapplicationdetail_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_renewalapplicationdetail_id_seq', 1, false);


--
-- Name: admissions_requireddocument_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_requireddocument_id_seq', 1, false);


--
-- Name: admissions_student_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_student_id_seq', 2, true);


--
-- Name: admissions_studentcontactperson_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_studentcontactperson_id_seq', 1, true);


--
-- Name: admissions_studentcontactrole_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_studentcontactrole_id_seq', 2, true);


--
-- Name: admissions_waitlistentry_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admissions_waitlistentry_id_seq', 1, false);


--
-- Name: audit_reports_auditlog_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.audit_reports_auditlog_id_seq', 70, true);


--
-- Name: audit_reports_documenttemplate_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.audit_reports_documenttemplate_id_seq', 5, true);


--
-- Name: audit_reports_importjob_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.audit_reports_importjob_id_seq', 1, true);


--
-- Name: audit_reports_importrow_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.audit_reports_importrow_id_seq', 1, true);


--
-- Name: audit_reports_issuedofficialdocument_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.audit_reports_issuedofficialdocument_id_seq', 2, true);


--
-- Name: audit_reports_notification_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.audit_reports_notification_id_seq', 21, true);


--
-- Name: audit_reports_sensitiveaccesslog_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.audit_reports_sensitiveaccesslog_id_seq', 9, true);


--
-- Name: governance_academicyear_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_academicyear_id_seq', 4, true);


--
-- Name: governance_admissioncriterion_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_admissioncriterion_id_seq', 32, true);


--
-- Name: governance_admissionpolicy_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_admissionpolicy_id_seq', 8, true);


--
-- Name: governance_announcement_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_announcement_id_seq', 1, true);


--
-- Name: governance_announcementtarget_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_announcementtarget_id_seq', 1, false);


--
-- Name: governance_applicationperiod_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_applicationperiod_id_seq', 2, true);


--
-- Name: governance_bed_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_bed_id_seq', 24, true);


--
-- Name: governance_bedstatushistory_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_bedstatushistory_id_seq', 3, true);


--
-- Name: governance_branch_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_branch_id_seq', 3, true);


--
-- Name: governance_building_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_building_id_seq', 2, true);


--
-- Name: governance_criterionoption_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_criterionoption_id_seq', 288, true);


--
-- Name: governance_eligibilitypolicy_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_eligibilitypolicy_id_seq', 8, true);


--
-- Name: governance_eligibilityrule_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_eligibilityrule_id_seq', 1, false);


--
-- Name: governance_floor_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_floor_id_seq', 4, true);


--
-- Name: governance_housingyearbranch_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_housingyearbranch_id_seq', 8, true);


--
-- Name: governance_room_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_room_id_seq', 6, true);


--
-- Name: governance_roomstatushistory_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_roomstatushistory_id_seq', 1, false);


--
-- Name: governance_stagedeadline_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_stagedeadline_id_seq', 1, false);


--
-- Name: governance_tiebreakrule_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.governance_tiebreakrule_id_seq', 40, true);


--
-- Name: integrations_appealdecision_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.integrations_appealdecision_id_seq', 1, false);


--
-- Name: integrations_finaladmission_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.integrations_finaladmission_id_seq', 1, true);


--
-- Name: integrations_grievanceappeal_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.integrations_grievanceappeal_id_seq', 1, false);


--
-- Name: integrations_integrationtransaction_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.integrations_integrationtransaction_id_seq', 12, true);


--
-- Name: integrations_medicalcase_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.integrations_medicalcase_id_seq', 1, true);


--
-- Name: integrations_medicalresult_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.integrations_medicalresult_id_seq', 1, true);


--
-- Name: integrations_saarhafitharecord_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.integrations_saarhafitharecord_id_seq', 2, true);


--
-- Name: integrations_securitycase_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.integrations_securitycase_id_seq', 1, true);


--
-- Name: integrations_securitydecision_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.integrations_securitydecision_id_seq', 1, true);


--
-- Name: operations_allocationproposal_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_allocationproposal_id_seq', 1, false);


--
-- Name: operations_assetassignment_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_assetassignment_id_seq', 1, false);


--
-- Name: operations_attendancehistory_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_attendancehistory_id_seq', 1, false);


--
-- Name: operations_attendancesheet_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_attendancesheet_id_seq', 1, false);


--
-- Name: operations_attendanceshift_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_attendanceshift_id_seq', 2, true);


--
-- Name: operations_bedallocation_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_bedallocation_id_seq', 1, true);


--
-- Name: operations_bedreservation_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_bedreservation_id_seq', 1, false);


--
-- Name: operations_custodyitem_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_custodyitem_id_seq', 1, true);


--
-- Name: operations_customcardtheme_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_customcardtheme_id_seq', 1, false);


--
-- Name: operations_dailyattendance_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_dailyattendance_id_seq', 1, false);


--
-- Name: operations_evictionchecklistitem_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_evictionchecklistitem_id_seq', 1, false);


--
-- Name: operations_evictionclearance_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_evictionclearance_id_seq', 1, false);


--
-- Name: operations_finesettlement_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_finesettlement_id_seq', 1, false);


--
-- Name: operations_guardiancontactlog_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_guardiancontactlog_id_seq', 1, false);


--
-- Name: operations_guesthostingrequest_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_guesthostingrequest_id_seq', 1, false);


--
-- Name: operations_guestresidentapproval_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_guestresidentapproval_id_seq', 1, false);


--
-- Name: operations_housingcardglobaltheme_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_housingcardglobaltheme_id_seq', 1, false);


--
-- Name: operations_housingcardrecord_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_housingcardrecord_id_seq', 1, true);


--
-- Name: operations_latepermit_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_latepermit_id_seq', 1, true);


--
-- Name: operations_leavedecision_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_leavedecision_id_seq', 1, false);


--
-- Name: operations_leaverequest_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_leaverequest_id_seq', 1, false);


--
-- Name: operations_leavetype_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_leavetype_id_seq', 2, true);


--
-- Name: operations_residencebedassignment_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_residencebedassignment_id_seq', 2, true);


--
-- Name: operations_residencecheckin_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_residencecheckin_id_seq', 1, false);


--
-- Name: operations_residencemovement_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_residencemovement_id_seq', 1, true);


--
-- Name: operations_residency_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_residency_id_seq', 1, true);


--
-- Name: operations_roomtransferrequest_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_roomtransferrequest_id_seq', 2, true);


--
-- Name: operations_studentpersonalitem_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_studentpersonalitem_id_seq', 1, true);


--
-- Name: operations_violation_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_violation_id_seq', 1, false);


--
-- Name: operations_violationtype_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_violationtype_id_seq', 2, true);


--
-- Name: operations_violationyearfee_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.operations_violationyearfee_id_seq', 4, true);


--
-- PostgreSQL database dump complete
--

\unrestrict QnrnSpyhHfOGlZMKyRBU19rvF0Cgep6ZS4D0V0IGItMxdcNAxkdmy2usWdNAjE1

