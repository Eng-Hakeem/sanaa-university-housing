import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../../core/network/api_client.dart';
import '../mock/demo_backend_payload.dart';
import '../models/student_model.dart';
import '../models/application_model.dart';
import '../models/housing_card_model.dart';
import '../models/request_models.dart';

/// Enterprise Dual-Mode State Provider:
/// 1. Live Backend Mode: Backed 100% by REST API (/api/v1/student/) & PostgreSQL with persisted JWT session & configurable API URL.
/// 2. Interactive Standalone Demo Mode: Full in-memory interactive state for showcasing all 25 screens even without a running server.
class AppStateProvider extends ChangeNotifier {
  static const String _prefDemoModeKey = 'su_is_demo_mode';
  static const String _prefDarkModeKey = 'su_is_dark_mode';

  final HousingApiClient _apiClient = HousingApiClient();

  bool _isDarkMode = false;
  bool _isDemoMode = false;
  Map<String, dynamic>? _demoPayload;
  int _demoSeq = 900;
  bool _isLoggedIn = false;
  bool _isLoading = false;
  bool _isSyncedWithServer = false;
  String? _lastSyncError;

  String _academicYearName = 'العام السكني الحالي';
  bool _isFreshmenWindowOpen = true;
  bool _isRenewalWindowOpen = true;
  bool _digitalCardEnabled = false; // محكوم بقرار التفعيل الرسمي من الخادم (FR-FUT-03 / C-08)
  bool _requireGuardianData = true;
  bool _requireProxyData = false;
  int _maxLeaveDays = 14;
  bool _hasSubmittedApplication = false;
  bool _hasActiveResidency = false;
  bool _hasCheckinRecord = false;
  bool _mustChangePassword = false;

  StudentModel _currentStudent = StudentModel(
    universityId: '',
    nationalId: '',
    fullName: 'طالب جامعة صنعاء',
    gender: 'ذكر',
    college: 'جامعة صنعاء',
    major: '',
    level: '',
    gpa: '',
    enrollmentStatus: 'مقيد منتظم',
    governorate: '',
    address: '',
    phone: '',
    email: '',
    bloodType: 'O+',
    branchName: 'السكن الجامعي',
  );

  HousingApplicationModel _application = HousingApplicationModel(
    id: '',
    studentId: '',
    academicYear: '',
    applicationType: '',
    status: 'لم يُقدم طلب بعد',
    currentStep: 1,
    submissionDate: DateTime.now(),
  );

  HousingCardModel _housingCard = HousingCardModel(
    cardNumber: '--',
    studentName: '',
    universityId: '',
    nationalId: '',
    college: '',
    major: '',
    branchName: 'السكن الجامعي',
    buildingName: 'غير مخصص بعد',
    roomNumber: '--',
    bedNumber: '--',
    academicYear: '',
    issueDate: DateTime.now(),
    expiryDate: DateTime.now().add(const Duration(days: 300)),
    cardStatus: 'غير صادرة بعد',
    qrCodePayload: '',
    barcode: '',
  );

  Map<String, dynamic>? _waitlistEntry;
  Map<String, dynamic>? _previousResidency;
  Map<String, dynamic>? _evictionReadiness;
  List<Map<String, dynamic>> _roommates = [];
  List<Map<String, dynamic>> _leaveTypes = [];
  List<Map<String, dynamic>> _hostingRequests = [];
  List<Map<String, dynamic>> _pendingHostingConsents = [];
  List<Map<String, dynamic>> _transferRequests = [];
  List<Map<String, dynamic>> _availableTransferBeds = [];
  List<Map<String, dynamic>> _announcements = [];

  List<LeaveRequestModel> _leaves = [];
  List<LatePermitModel> _permits = [];
  List<CustodyItemModel> _custodyList = [];
  List<ViolationModel> _violations = [];
  List<AttendanceRecordModel> _attendanceList = [];
  List<AppealModel> _appeals = [];
  List<PersonalItemModel> _personalItems = [];
  CheckinRecordModel _checkinRecord = CheckinRecordModel(
    id: '--',
    checkinDate: DateTime.now(),
    keyReceived: false,
    roomInspected: false,
    custodyConfirmed: false,
    processedBy: 'بانتظار إتمام محضر الاستلام من مشرف المبنى',
    notes: 'يُعتمد محضر استلام الغرفة والمفتاح حصراً من مشرف المبنى عند الاستلام الفعلي (FR-HOU-13).',
  );
  List<GuardianSummonsModel> _guardianSummons = [];
  List<NotificationItemModel> _notifications = [];
  List<OfficialCertificateModel> _certificates = [];
  List<StatusHistoryItemModel> _statusHistory = [];

  // Getters
  bool get isDarkMode => _isDarkMode;
  bool get isDemoMode => _isDemoMode;
  String get activeApiBaseUrl => _apiClient.activeBaseUrl;
  bool get isLoggedIn => _isLoggedIn;
  bool get isLoading => _isLoading;
  bool get isSyncedWithServer => _isSyncedWithServer;
  String? get lastSyncError => _lastSyncError;
  String get academicYearName => _academicYearName;
  bool get isFreshmenWindowOpen => _isFreshmenWindowOpen;
  bool get isRenewalWindowOpen => _isRenewalWindowOpen;
  bool get digitalCardEnabled => _digitalCardEnabled;
  bool get requireGuardianData => _requireGuardianData;
  bool get requireProxyData => _requireProxyData;
  int get maxLeaveDays => _maxLeaveDays;
  bool get hasSubmittedApplication => _hasSubmittedApplication;
  bool get hasActiveResidency => _hasActiveResidency;
  bool get hasCheckinRecord => _hasCheckinRecord;
  bool get mustChangePassword => _mustChangePassword;

  StudentModel get currentStudent => _currentStudent;
  HousingApplicationModel get application => _application;
  HousingCardModel get housingCard => _housingCard;
  Map<String, dynamic>? get waitlistEntry => _waitlistEntry;
  Map<String, dynamic>? get previousResidency => _previousResidency;
  Map<String, dynamic>? get evictionReadiness => _evictionReadiness;
  List<Map<String, dynamic>> get roommates => _roommates;
  List<Map<String, dynamic>> get leaveTypes => _leaveTypes;
  List<Map<String, dynamic>> get hostingRequests => _hostingRequests;
  List<Map<String, dynamic>> get pendingHostingConsents => _pendingHostingConsents;
  List<Map<String, dynamic>> get transferRequests => _transferRequests;
  List<Map<String, dynamic>> get availableTransferBeds => _availableTransferBeds;
  List<Map<String, dynamic>> get announcements => _announcements;

  List<LeaveRequestModel> get leaves => _leaves;
  List<LatePermitModel> get permits => _permits;
  List<CustodyItemModel> get custodyList => _custodyList;
  List<ViolationModel> get violations => _violations;
  List<AttendanceRecordModel> get attendanceList => _attendanceList;
  List<AppealModel> get appeals => _appeals;
  List<PersonalItemModel> get personalItems => _personalItems;
  CheckinRecordModel get checkinRecord => _checkinRecord;
  List<GuardianSummonsModel> get guardianSummons => _guardianSummons;
  List<NotificationItemModel> get notifications => _notifications;
  List<OfficialCertificateModel> get certificates => _certificates;
  List<StatusHistoryItemModel> get statusHistory => _statusHistory;

  int get unreadNotificationsCount => _notifications.where((n) => !n.isRead).length;

  void toggleTheme() async {
    _isDarkMode = !_isDarkMode;
    notifyListeners();
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setBool(_prefDarkModeKey, _isDarkMode);
    } catch (_) {}
  }

  /// Restores persisted theme, custom API URL, and active JWT or Demo session on app startup.
  Future<bool> restorePersistedSession() async {
    await _apiClient.initFromStorage();
    try {
      final prefs = await SharedPreferences.getInstance();
      _isDarkMode = prefs.getBool(_prefDarkModeKey) ?? false;
      final savedDemo = prefs.getBool(_prefDemoModeKey) ?? false;
      if (savedDemo) {
        await loginInDemoMode();
        return true;
      }
    } catch (_) {}

    if (_apiClient.hasToken) {
      await syncFromServer();
      if (_isSyncedWithServer) {
        _isLoggedIn = true;
        notifyListeners();
        return true;
      } else {
        await _apiClient.clearTokens();
      }
    }
    notifyListeners();
    return false;
  }

  Future<void> setCustomApiBaseUrl(String? url) async {
    await _apiClient.setCustomBaseUrl(url);
    notifyListeners();
  }

  Future<Map<String, dynamic>> pingServerHealth() => _apiClient.pingHealth();

  /// Enters Interactive Standalone Demo Mode (1-tap showcase without requiring backend server).
  Future<void> loginInDemoMode({String universityId = '202610001'}) async {
    _isDemoMode = true;
    _isLoggedIn = true;
    _demoPayload = DemoBackendPayload.buildInitial(
      universityId: universityId.trim().isEmpty ? '202610001' : universityId.trim(),
    );
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setBool(_prefDemoModeKey, true);
    } catch (_) {}
    _applyDashboardPayload(_demoPayload!);
  }

  Future<Map<String, dynamic>> requestPasswordReset({
    required String universityId,
    required String phone,
    String targetAuthority = 'ALL',
    String note = '',
  }) async {
    try {
      return await _apiClient.requestPasswordReset(
        universityId: universityId,
        phone: phone,
        targetAuthority: targetAuthority,
        note: note,
      );
    } catch (e) {
      if (_isDemoMode) {
        return {
          'ok': true,
          'reference_code': 'SU-PWD-DEMO01',
          'target_authority': targetAuthority,
          'default_password_after_approval': '123456',
          'detail': 'تم تسجيل طلب تغيير كلمة المرور في الوضع التجريبي بنجاح (الكلمة الافتراضية: 123456).',
        };
      }
      rethrow;
    }
  }

  Future<Map<String, dynamic>> checkPasswordResetStatus({
    required String universityId,
    required String phone,
  }) async {
    try {
      return await _apiClient.checkPasswordResetStatus(
        universityId: universityId,
        phone: phone,
      );
    } catch (_) {
      if (_isDemoMode) {
        return {
          'ok': true,
          'status': 'APPROVED_RESET_TO_DEFAULT',
          'default_password': '123456',
          'notification_title': 'تم تغيير كلمة المرور الخاصة بك إلى (123456)',
          'notification_message':
              'وضع العرض المستقل (Frontend): تمت الاستجابة لطلبك وتغيير كلمة المرور افتراضياً إلى (123456).',
        };
      }
      rethrow;
    }
  }

  Future<void> changePasswordOnServer({
    required String currentPassword,
    required String newPassword,
    required String confirmPassword,
  }) async {
    if (currentPassword.isEmpty || newPassword.isEmpty) {
      throw Exception('يرجى إدخال كلمة المرور الحالية وكلمة المرور الجديدة.');
    }
    if (newPassword != confirmPassword) {
      throw Exception('كلمة المرور الجديدة وتأكيدها غير متطابقين.');
    }
    if (newPassword.length < 6) {
      throw Exception('يجب ألا تقل كلمة المرور الجديدة عن 6 خانات.');
    }
    if (currentPassword == newPassword) {
      throw Exception('يجب أن تختلف كلمة المرور الجديدة عن كلمة المرور الحالية.');
    }

    if (_isDemoMode && _demoPayload != null) {
      final st = (_demoPayload!['student'] as Map<String, dynamic>?);
      if (st != null) {
        st['must_change_password'] = false;
      }
      _mustChangePassword = false;
      notifyListeners();
      return;
    }

    await _apiClient.changePassword(
      currentPassword: currentPassword,
      newPassword: newPassword,
      confirmPassword: confirmPassword,
    );
    _mustChangePassword = false;
    await syncFromServer();
    notifyListeners();
  }

  DateTime _parseDate(dynamic val) {
    if (val == null) return DateTime.now();
    return DateTime.tryParse(val.toString()) ?? DateTime.now();
  }

  String _mapNotifCategory(String rawType) {
    switch (rawType) {
      case 'SAAR_VOUCHER':
      case 'VIOLATION_FINE':
        return 'مالي';
      case 'MEDICAL_SECURITY':
        return 'صحي';
      default:
        return 'إداري';
    }
  }

  /// Real JWT Authentication + Live Dashboard Sync from Django REST API (/api/v1/)
  Future<bool> loginWithServer(String universityId, String password) async {
    _isLoading = true;
    _lastSyncError = null;
    notifyListeners();
    try {
      final loginRes = await _apiClient.login(universityId: universityId, password: password);
      final userMap = loginRes['user'] as Map<String, dynamic>?;
      _mustChangePassword = userMap?['must_change_password'] == true;
      _isDemoMode = false;
      _demoPayload = null;
      try {
        final prefs = await SharedPreferences.getInstance();
        await prefs.setBool(_prefDemoModeKey, false);
      } catch (_) {}
      _isLoggedIn = true;
      await syncFromServer();
      return true;
    } catch (e) {
      _isLoggedIn = false;
      _lastSyncError = e.toString().replaceFirst('Exception: ', '');
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void logout() async {
    _isLoggedIn = false;
    _isDemoMode = false;
    _demoPayload = null;
    _isSyncedWithServer = false;
    _hasSubmittedApplication = false;
    _hasActiveResidency = false;
    _mustChangePassword = false;
    await _apiClient.clearTokens();
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setBool(_prefDemoModeKey, false);
    } catch (_) {}
    notifyListeners();
  }

  /// Full live synchronization with PostgreSQL 18 via GET /api/v1/student/dashboard/ (or Demo state)
  Future<void> syncFromServer() async {
    if (_isDemoMode && _demoPayload != null) {
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    if (!_apiClient.hasToken) return;
    try {
      final data = await _apiClient.getJson('/student/dashboard/');
      _applyDashboardPayload(data);
    } catch (e) {
      _lastSyncError = e.toString().replaceFirst('Exception: ', '');
      notifyListeners();
    }
  }

  void _applyDashboardPayload(Map<String, dynamic> data) {
    try {
      final st = (data['student'] as Map<String, dynamic>?) ?? {};
      final yearData = data['academic_year'] as Map<String, dynamic>?;
      final policyData = data['branch_policy'] as Map<String, dynamic>?;
      final appData = data['application'] as Map<String, dynamic>?;
      final resData = data['residency'] as Map<String, dynamic>?;

      _academicYearName = (yearData?['name'] ?? 'العام السكني الحالي').toString();
      _isFreshmenWindowOpen = yearData?['is_freshmen_active'] != false;
      _isRenewalWindowOpen = yearData?['is_renewal_active'] != false;
      _digitalCardEnabled = yearData?['digital_card_enabled'] == true;

      _requireGuardianData = policyData?['require_guardian_data'] != false;
      _requireProxyData = policyData?['require_proxy_data'] == true;
      _maxLeaveDays = (policyData?['max_leave_days'] as num?)?.toInt() ?? 14;
      _mustChangePassword = st['must_change_password'] == true;

      // 1. Student + Guardian + Proxy
      final gName = (st['guardian_name'] ?? '').toString();
      final pName = (st['proxy_name'] ?? '').toString();
      _currentStudent = StudentModel(
        universityId: (st['university_id'] ?? '').toString(),
        nationalId: (st['national_id'] ?? '').toString(),
        fullName: (st['full_name'] ?? '').toString(),
        gender: (st['gender'] ?? 'ذكر').toString(),
        college: (st['college'] ?? '').toString(),
        major: (st['major'] ?? '').toString(),
        level: (st['level'] ?? '').toString(),
        gpa: '${st['gpa'] ?? ''}%',
        enrollmentStatus: (st['enrollment_status'] ?? 'مقيد منتظم').toString(),
        governorate: (st['governorate'] ?? '').toString(),
        address: (st['address'] ?? '').toString(),
        phone: (st['phone'] ?? '').toString(),
        email: '${st['university_id'] ?? 'student'}@su.edu.ye',
        bloodType: (st['blood_type'] ?? 'O+').toString(),
        branchName: (st['branch_name'] ?? 'السكن الجامعي').toString(),
        guardian: gName.isNotEmpty
            ? GuardianModel(
                fullName: gName,
                nationalId: (st['guardian_national_id'] ?? '').toString(),
                relation: (st['guardian_relationship'] ?? 'أب').toString(),
                phone: (st['guardian_phone'] ?? '').toString(),
                governorate: (st['governorate'] ?? '').toString(),
              )
            : null,
        proxy: (pName.isNotEmpty || gName.isNotEmpty)
            ? ProxyModel(
                fullName: pName.isNotEmpty ? pName : gName,
                nationalId: (st['proxy_national_id'] ?? st['guardian_national_id'] ?? '').toString(),
                phone: (st['proxy_phone'] ?? st['guardian_phone'] ?? '').toString(),
                relation: (st['proxy_relationship'] ?? st['guardian_relationship'] ?? '').toString(),
                isGuardian: pName.isEmpty || pName == gName,
              )
            : null,
      );

      // 2. Waitlist, Previous Residency, Eviction Readiness
      _waitlistEntry = data['waitlist_entry'] as Map<String, dynamic>?;
      _previousResidency = data['previous_residency'] as Map<String, dynamic>?;
      _evictionReadiness = data['eviction_readiness'] as Map<String, dynamic>?;

      // 3. Residency, Check-in & Housing Card
      _hasActiveResidency = resData != null &&
          (resData['status'] == 'ACTIVE' || resData['status'] == 'PENDING_CHECKIN');
      AllocatedBedModel? allocatedBed;
      if (resData != null) {
        _roommates = ((resData['roommates'] as List?) ?? [])
            .map((e) => Map<String, dynamic>.from(e as Map))
            .toList();
        allocatedBed = AllocatedBedModel(
          buildingName: (resData['building_name'] ?? '').toString(),
          floorNumber: '1',
          roomNumber: (resData['room_number'] ?? '').toString(),
          bedNumber: (resData['bed_number'] ?? '').toString(),
          allocatedDate: _parseDate(resData['start_date']),
        );

        final chk = resData['checkin'] as Map<String, dynamic>?;
        _hasCheckinRecord = chk != null;
        if (chk != null) {
          _checkinRecord = CheckinRecordModel(
            id: 'CHK-${chk['id']}',
            checkinDate: _parseDate(chk['checked_in_at']),
            keyReceived: chk['keys_handed_over'] == true,
            roomInspected: true,
            custodyConfirmed: true,
            processedBy: (chk['supervisor_name'] ?? 'مشرف المبنى').toString(),
            notes: (chk['room_condition_notes'] ?? '').toString(),
          );
        }

        final c = resData['card'] as Map<String, dynamic>?;
        _housingCard = HousingCardModel(
          cardNumber: (c?['card_number'] ?? 'RES-${resData['id']}').toString(),
          studentName: _currentStudent.fullName,
          universityId: _currentStudent.universityId,
          nationalId: _currentStudent.nationalId,
          college: _currentStudent.college,
          major: _currentStudent.major,
          level: _currentStudent.level,
          housingNumber: 'RES-${resData['id']}',
          gregorianIssueDate: (c?['issued_at'] ?? resData['start_date'] ?? '').toString().split('T').first,
          hijriIssueDate: (resData['academic_year'] ?? _academicYearName).toString(),
          branchName: (resData['branch_name'] ?? _currentStudent.branchName).toString(),
          buildingName: (resData['building_name'] ?? '').toString(),
          roomNumber: (resData['room_number'] ?? '').toString(),
          bedNumber: (resData['bed_number'] ?? '').toString(),
          academicYear: (resData['academic_year'] ?? _academicYearName).toString(),
          issueDate: _parseDate(c?['issued_at']),
          expiryDate: _parseDate(resData['end_date']),
          cardStatus: (c?['status_display'] ?? resData['status_display'] ?? '').toString(),
          qrCodePayload: 'SU-CARD|${_currentStudent.universityId}|${c?['card_number'] ?? ''}',
          barcode: (c?['barcode'] ?? 'SU-${_currentStudent.universityId}').toString(),
          cardTheme: (c?['theme'] ?? 'CLASSIC_GREEN').toString(),
        );
      } else {
        _roommates = [];
        _hasCheckinRecord = false;
      }

      // 4. Application, Documents, Medical, Security, SAAR Voucher, Status History
      _hasSubmittedApplication = appData != null;
      if (appData != null) {
        final rawDocs = (appData['documents'] as List?) ?? [];
        final docs = rawDocs.map((d) {
          final dm = d as Map<String, dynamic>;
          return DocumentItemModel(
            id: dm['id'].toString(),
            title: (dm['title'] ?? '').toString(),
            type: (dm['doc_type_display'] ?? dm['doc_type'] ?? 'PDF').toString(),
            fileUrl: dm['has_file'] == true ? 'uploaded' : '',
            status: (dm['status_display'] ?? '').toString(),
            rejectReason: (dm['reject_reason'] ?? '').toString().isEmpty
                ? null
                : dm['reject_reason'].toString(),
            version: (dm['version'] as num?)?.toInt() ?? 1,
            uploadedAt: _parseDate(dm['uploaded_at']),
          );
        }).toList();

        final rawVouchers = (appData['vouchers'] as List?) ?? [];
        HafithaModel? hafitha;
        if (rawVouchers.isNotEmpty) {
          final vm = rawVouchers.first as Map<String, dynamic>;
          hafitha = HafithaModel(
            id: (vm['id'] as num?)?.toInt(),
            hafithaNumber: (vm['hafitha_number'] ?? '').toString(),
            amount: (vm['amount'] as num?)?.toDouble() ?? 0.0,
            academicYear: (vm['academic_year'] ?? _academicYearName).toString(),
            issueDate: _parseDate(vm['issued_at']),
            expiryDate: _parseDate(vm['expires_at']),
            status: (vm['status_display'] ?? vm['status'] ?? '').toString(),
            paymentChannel: (vm['payment_channel'] ?? '').toString(),
            paymentConfirmedDate: vm['paid_at'] != null ? _parseDate(vm['paid_at']) : null,
            saarTransactionRef: (vm['saar_transaction_ref'] ?? '').toString(),
            hasExceptionReceipt: vm['has_exception_receipt'] == true,
            exceptionReceiptNotes: (vm['exception_receipt_notes'] ?? '').toString(),
          );
        }

        final rawBreakdown = (appData['score_breakdown'] as Map<String, dynamic>?) ?? {};
        final breakdown = <String, double>{};
        rawBreakdown.forEach((k, v) {
          breakdown[k] = (v as num?)?.toDouble() ?? 0.0;
        });

        _application = HousingApplicationModel(
          id: (appData['application_number'] ?? '').toString(),
          studentId: _currentStudent.universityId,
          academicYear: (appData['academic_year_name'] ?? _academicYearName).toString(),
          applicationType: (appData['application_type_display'] ?? '').toString(),
          status: (appData['status_display'] ?? '').toString(),
          currentStep: (appData['current_step'] as num?)?.toInt() ?? 1,
          submissionDate: _parseDate(appData['submitted_at']),
          score: (appData['merit_score'] as num?)?.toDouble() ?? 0.0,
          scoreBreakdown: breakdown,
          documents: docs,
          medicalCheck: MedicalCheckModel(
            status: (appData['medical_status_display'] ?? 'بانتظار الفحص').toString(),
            hospitalName: (appData['medical_hospital'] ?? 'مستشفى جامعة صنعاء').toString(),
            checkDate: _parseDate(appData['medical_date']),
            doctorNotes: 'التفاصيل السريرية محفوظة سرياً بمستشفى الجامعة (FR-EXT-02).',
          ),
          securityCheck: SecurityCheckModel(
            status: (appData['security_status_display'] ?? 'بانتظار المراجعة').toString(),
            reviewerName: 'إدارة أمن الحرس الجامعي',
            reviewDate: _parseDate(appData['security_date']),
            notes: 'يُعرض قرار المراجعة الأمنية النهائي فقط وفق سياسة تقليص البيانات.',
          ),
          hafitha: hafitha,
          allocatedBed: allocatedBed,
        );

        final rawHistory = (appData['status_history'] as List?) ?? [];
        _statusHistory = rawHistory.asMap().entries.map((entry) {
          final hm = entry.value as Map<String, dynamic>;
          return StatusHistoryItemModel(
            id: hm['id'].toString(),
            fromStatus: (hm['from_status'] ?? '').toString(),
            toStatus: (hm['to_status_display'] ?? hm['to_status'] ?? '').toString(),
            stage: (hm['to_status_display'] ?? '').toString(),
            reason: (hm['reason'] ?? '').toString(),
            changedBy: (hm['actor_role'] ?? 'النظام').toString(),
            changedAt: _parseDate(hm['changed_at']),
            revisionNumber: rawHistory.length - entry.key,
          );
        }).toList();
      } else {
        _statusHistory = [];
      }

      // 5. Lookup & Operational Collections
      _leaveTypes = ((data['leave_types'] as List?) ?? [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList();

      _leaves = ((data['leaves'] as List?) ?? []).map((e) {
        final m = e as Map<String, dynamic>;
        return LeaveRequestModel(
          id: 'LV-${m['id']}',
          rawId: (m['id'] as num?)?.toInt(),
          leaveType: (m['leave_type'] ?? '').toString(),
          startDate: _parseDate(m['start_date']),
          endDate: _parseDate(m['end_date']),
          reason: (m['reason'] ?? '').toString(),
          destinationAddress: (m['destination'] ?? '').toString(),
          status: (m['status_display'] ?? '').toString(),
          statusCode: (m['status'] ?? '').toString(),
          rejectReason: (m['reject_reason'] ?? '').toString().isEmpty ? null : m['reject_reason'].toString(),
          submittedAt: _parseDate(m['submitted_at']),
        );
      }).toList();

      _permits = ((data['late_permits'] as List?) ?? []).map((e) {
        final m = e as Map<String, dynamic>;
        final qr = (m['qr_token'] ?? '').toString();
        return LatePermitModel(
          id: 'LP-${m['id']}',
          expectedDate: _parseDate(m['permit_date']),
          expectedTime: (m['expected_return_time'] ?? '').toString(),
          reason: (m['reason'] ?? '').toString(),
          status: (m['status_display'] ?? '').toString(),
          qrCode: qr.isNotEmpty ? qr : null,
          submittedAt: _parseDate(m['created_at']),
        );
      }).toList();

      _custodyList = ((data['custody_items'] as List?) ?? []).map((e) {
        final m = e as Map<String, dynamic>;
        return CustodyItemModel(
          id: m['id'].toString(),
          itemName: (m['item_name'] ?? '').toString(),
          itemCode: (m['item_code'] ?? '').toString(),
          condition: (m['condition'] ?? 'ممتاز').toString(),
          assignedDate: _parseDate(m['assigned_at']),
          buildingSupervisor: '${m['building_name'] ?? ''} - غرفة (${m['room_number'] ?? ''})',
        );
      }).toList();

      _violations = ((data['violations'] as List?) ?? []).map((e) {
        final m = e as Map<String, dynamic>;
        return ViolationModel(
          id: m['id'].toString(),
          violationType: (m['violation_type'] ?? '').toString(),
          description: (m['description'] ?? '').toString(),
          fineAmount: (m['fine_amount'] as num?)?.toDouble() ?? 0.0,
          settlementStatus: (m['settlement_status_display'] ?? '').toString(),
          date: _parseDate(m['created_at']),
        );
      }).toList();

      _attendanceList = ((data['attendance'] as List?) ?? []).map((e) {
        final m = e as Map<String, dynamic>;
        return AttendanceRecordModel(
          date: _parseDate(m['date']),
          status: (m['status_display'] ?? '').toString(),
          shift: (m['shift_name'] ?? '').toString(),
          supervisorName: (m['building_name'] ?? 'مشرف المبنى').toString(),
          notes: (m['notes'] ?? '').toString(),
        );
      }).toList();

      _appeals = ((data['appeals'] as List?) ?? []).map((e) {
        final m = e as Map<String, dynamic>;
        final decReason = (m['decision_reason'] ?? '').toString();
        return AppealModel(
          id: 'APL-${m['id']}',
          appealType: (m['appeal_type_display'] ?? '').toString(),
          targetDecision: _application.id.isNotEmpty ? 'طلب ${_application.id}' : 'ملف الطالب السكني',
          reason: (m['statement'] ?? '').toString(),
          status: (m['status_display'] ?? '').toString(),
          decisionReason: decReason.isEmpty ? null : decReason,
          decidedBy: 'مسؤول النظام / نيابة شؤون الطلاب',
          submittedAt: _parseDate(m['submitted_at']),
          decidedAt: m['decided_at'] != null ? _parseDate(m['decided_at']) : null,
        );
      }).toList();

      _personalItems = ((data['personal_items'] as List?) ?? []).map((e) {
        final m = e as Map<String, dynamic>;
        return PersonalItemModel(
          id: m['id'].toString(),
          itemName: (m['item_name'] ?? '').toString(),
          itemCategory: 'متعلق شخصي مصرح به',
          serialNumber: (m['serial_or_description'] ?? 'غير محدد').toString(),
          condition: m['is_cleared_for_exit'] == true ? 'تم إخراجه' : 'مصرح داخل الغرفة',
          registeredAt: _parseDate(m['declared_at']),
        );
      }).toList();

      _hostingRequests = ((data['hosting_requests'] as List?) ?? [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList();
      _pendingHostingConsents = ((data['pending_hosting_consents'] as List?) ?? [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList();
      _transferRequests = ((data['transfer_requests'] as List?) ?? [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList();
      _availableTransferBeds = ((data['available_transfer_beds'] as List?) ?? [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList();
      _announcements = ((data['announcements'] as List?) ?? [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList();

      _guardianSummons = ((data['guardian_summons'] as List?) ?? []).map((e) {
        final m = e as Map<String, dynamic>;
        final dt = _parseDate(m['created_at']);
        return GuardianSummonsModel(
          id: 'SUM-${m['id']}',
          summonsFor: 'ولي الأمر',
          contactPersonName: (m['guardian_name'] ?? '').toString(),
          contactPhone: _currentStudent.guardian?.phone ?? '',
          reason: (m['reason_display'] ?? '').toString(),
          appointmentDate: dt,
          appointmentTime: '10:00 صباحاً',
          status: 'موثق في سجل الفرع (${m['branch_name'] ?? ''})',
          issuedAt: dt,
        );
      }).toList();

      _certificates = ((data['certificates'] as List?) ?? []).map((e) {
        final m = e as Map<String, dynamic>;
        final dt = _parseDate(m['issued_at']);
        final ref = (m['reference_number'] ?? '').toString();
        return OfficialCertificateModel(
          id: m['id'].toString(),
          title: (m['doc_category_display'] ?? '').toString(),
          documentType: (m['doc_category_display'] ?? '').toString(),
          certificateNumber: ref,
          verificationCode: ref,
          academicYear: _academicYearName,
          issueDate: dt,
          hijriDate: dt.toIso8601String().split('T').first,
          qrPayload: 'SU-DOC|$ref|${_currentStudent.universityId}',
        );
      }).toList();

      _notifications = ((data['notifications'] as List?) ?? []).map((e) {
        final m = e as Map<String, dynamic>;
        return NotificationItemModel(
          id: m['id'].toString(),
          title: (m['title'] ?? '').toString(),
          content: (m['message'] ?? '').toString(),
          category: _mapNotifCategory((m['type'] ?? '').toString()),
          isRead: m['is_read'] == true,
          createdAt: _parseDate(m['created_at']),
        );
      }).toList();

      _isSyncedWithServer = true;
      _lastSyncError = null;
      notifyListeners();
    } catch (e) {
      _lastSyncError = e.toString().replaceFirst('Exception: ', '');
      notifyListeners();
    }
  }

  // ================== Real PostgreSQL Mutations ==================

  Future<Map<String, dynamic>> submitFreshmenApplicationToServer({
    required String phone,
    required String governorate,
    required String address,
    required String bloodType,
    required String guardianName,
    required String guardianRelation,
    required String guardianPhone,
    required String guardianNationalId,
    required bool proxyIsGuardian,
    required String proxyName,
    required String proxyRelation,
    required String proxyPhone,
    required String proxyNationalId,
  }) async {
    if (_isDemoMode && _demoPayload != null) {
      final appNum = 'APP-2026-00${++_demoSeq}';
      final st = _demoPayload!['student'] as Map<String, dynamic>;
      st['phone'] = phone;
      st['governorate'] = governorate;
      st['address'] = address;
      st['blood_type'] = bloodType;
      st['guardian_name'] = guardianName;
      st['guardian_relationship'] = guardianRelation;
      st['guardian_phone'] = guardianPhone;
      final app = _demoPayload!['application'] as Map<String, dynamic>;
      app['application_number'] = appNum;
      app['status'] = 'SUBMITTED';
      app['status_display'] = 'مقدم بانتظار المراجعة والتدقيق';
      app['current_step'] = 1;
      _applyDashboardPayload(_demoPayload!);
      return {'application_number': appNum, 'status_display': 'مقدم بانتظار المراجعة والتدقيق'};
    }
    final res = await _apiClient.postJson('/student/applications/', {
      'application_type': 'FRESHMEN',
      'phone': phone,
      'governorate': governorate,
      'address': address,
      'blood_type': bloodType,
      'guardian_name': guardianName,
      'guardian_relationship': guardianRelation,
      'guardian_phone': guardianPhone,
      'guardian_national_id': guardianNationalId,
      'proxy_is_guardian': proxyIsGuardian,
      'proxy_name': proxyName,
      'proxy_relationship': proxyRelation,
      'proxy_phone': proxyPhone,
      'proxy_national_id': proxyNationalId,
    });
    await syncFromServer();
    return res;
  }

  Future<Map<String, dynamic>> submitRenewalToServer({bool preferSameRoom = true}) async {
    if (_isDemoMode && _demoPayload != null) {
      final appNum = 'APP-2026-R${++_demoSeq}';
      final app = _demoPayload!['application'] as Map<String, dynamic>;
      app['application_number'] = appNum;
      app['application_type'] = 'RENEWAL';
      app['application_type_display'] = 'تجديد تسكين قديم';
      app['status'] = 'PAYMENT_PENDING';
      app['status_display'] = 'بانتظار سداد حافظة التجديد في سار';
      app['current_step'] = 6;
      _applyDashboardPayload(_demoPayload!);
      return {'application_number': appNum, 'status_display': app['status_display']};
    }
    final res = await _apiClient.postJson('/student/applications/', {
      'application_type': 'RENEWAL',
      'prefer_same_room': preferSameRoom,
    });
    await syncFromServer();
    return res;
  }

  Future<void> uploadDocumentVersionToServer({
    required String docId,
    required String filename,
    required String fileBase64,
  }) async {
    if (_isDemoMode && _demoPayload != null) {
      final app = _demoPayload!['application'] as Map<String, dynamic>?;
      final docs = (app?['documents'] as List?) ?? [];
      for (final d in docs) {
        final dm = d as Map<String, dynamic>;
        if (dm['id'].toString() == docId) {
          dm['version'] = ((dm['version'] as num?)?.toInt() ?? 1) + 1;
          dm['status'] = 'PENDING';
          dm['status_display'] = 'قيد المراجعة ($filename)';
          dm['uploaded_at'] = DateTime.now().toIso8601String();
        }
      }
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    await _apiClient.postJson('/student/documents/$docId/upload/', {
      'filename': filename,
      'file_base64': fileBase64,
    });
    await syncFromServer();
  }

  Future<Map<String, dynamic>> syncVoucherStatusFromSaar(int hafithaId) async {
    if (_isDemoMode && _demoPayload != null) {
      return {'status': 'PAID', 'status_display': 'مسددة ومؤكدة رسمياً من سار (وضع تجريبي)'};
    }
    final res = await _apiClient.postJson('/student/vouchers/$hafithaId/sync/', {});
    await syncFromServer();
    return res;
  }

  Future<void> submitVoucherExceptionReceipt({
    required int hafithaId,
    required String notes,
    String? filename,
    String? fileBase64,
  }) async {
    if (_isDemoMode && _demoPayload != null) {
      final app = _demoPayload!['application'] as Map<String, dynamic>?;
      final vouchers = (app?['vouchers'] as List?) ?? [];
      for (final v in vouchers) {
        final vm = v as Map<String, dynamic>;
        if ((vm['id'] as num?)?.toInt() == hafithaId) {
          vm['has_exception_receipt'] = true;
          vm['exception_receipt_notes'] = notes;
        }
      }
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    final body = <String, dynamic>{'notes': notes};
    if (filename != null && fileBase64 != null) {
      body['filename'] = filename;
      body['file_base64'] = fileBase64;
    }
    await _apiClient.postJson('/student/vouchers/$hafithaId/exception-receipt/', body);
    await syncFromServer();
  }

  Future<void> respondToWaitlistNomination(int entryId, String decision) async {
    if (_isDemoMode && _demoPayload != null) {
      final wl = _demoPayload!['waitlist_entry'] as Map<String, dynamic>?;
      if (wl != null) {
        wl['status'] = decision == 'CONFIRM' ? 'CONFIRMED' : 'DECLINED';
        wl['can_confirm'] = false;
      }
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    await _apiClient.postJson('/student/waitlist/$entryId/respond/', {'decision': decision});
    await syncFromServer();
  }

  Future<void> submitLeaveRequestToServer({
    int? leaveTypeId,
    required String leaveType,
    required DateTime startDate,
    required DateTime endDate,
    required String destination,
    required String reason,
  }) async {
    if (_isDemoMode && _demoPayload != null) {
      final list = (_demoPayload!['leaves'] as List);
      list.insert(0, {
        'id': ++_demoSeq,
        'leave_type': leaveType,
        'start_date': startDate.toIso8601String().split('T').first,
        'end_date': endDate.toIso8601String().split('T').first,
        'destination': destination,
        'reason': reason,
        'status': 'PENDING',
        'status_display': 'قيد مراجعة مدير الفرع',
        'reject_reason': '',
        'submitted_at': DateTime.now().toIso8601String(),
      });
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    await _apiClient.postJson('/student/leaves/', {
      if (leaveTypeId != null) 'leave_type_id': leaveTypeId,
      'leave_type': leaveType,
      'start_date': startDate.toIso8601String().split('T').first,
      'end_date': endDate.toIso8601String().split('T').first,
      'destination': destination,
      'reason': reason,
    });
    await syncFromServer();
  }

  Future<void> submitLatePermitToServer({
    required DateTime permitDate,
    required String expectedReturnTime,
    required String reason,
  }) async {
    if (_isDemoMode && _demoPayload != null) {
      final list = (_demoPayload!['late_permits'] as List);
      list.insert(0, {
        'id': ++_demoSeq,
        'permit_category': 'LATE_RETURN',
        'permit_category_display': 'تصريح عودة متأخرة',
        'permit_date': permitDate.toIso8601String().split('T').first,
        'expected_return_time': expectedReturnTime,
        'reason': reason,
        'qr_token': '',
        'supervisor_review_display': 'قيد المراجعة',
        'status': 'PENDING',
        'status_display': 'بانتظار اعتماد مدير الفرع',
        'reject_reason': '',
        'created_at': DateTime.now().toIso8601String(),
      });
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    await _apiClient.postJson('/student/late-permits/', {
      'permit_date': permitDate.toIso8601String().split('T').first,
      'expected_return_time': expectedReturnTime,
      'reason': reason,
    });
    await syncFromServer();
  }

  Future<void> submitAppealToServer({
    required String appealTypeCode,
    required String statement,
    int? violationId,
  }) async {
    if (_isDemoMode && _demoPayload != null) {
      final list = (_demoPayload!['appeals'] as List);
      list.insert(0, {
        'id': ++_demoSeq,
        'appeal_type': appealTypeCode,
        'appeal_type_display': 'تظلم مرفوع لشؤون الطلاب',
        'statement': statement,
        'status': 'PENDING',
        'status_display': 'قيد الدراسة والبت',
        'decision_reason': '',
        'submitted_at': DateTime.now().toIso8601String(),
        'decided_at': null,
      });
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    await _apiClient.postJson('/student/appeals/', {
      'appeal_type': appealTypeCode,
      'statement': statement,
      if (violationId != null) 'violation_id': violationId,
    });
    await syncFromServer();
  }

  Future<void> submitHostingRequestToServer({
    required String guestUniversityId,
    required String guestNationalId,
    required String guestFullName,
    required String guestPhone,
    required String guestGovernorate,
    required String justification,
  }) async {
    if (_isDemoMode && _demoPayload != null) {
      final list = (_demoPayload!['hosting_requests'] as List);
      list.insert(0, {
        'id': ++_demoSeq,
        'guest_full_name': guestFullName,
        'guest_university_id': guestUniversityId,
        'guest_governorate': guestGovernorate,
        'room_number': '101',
        'justification': justification,
        'status': 'PENDING_RESIDENTS',
        'status_display': 'بانتظار موافقة شاغلي الغرفة',
        'rejection_reason': '',
        'created_at': DateTime.now().toIso8601String(),
        'approvals': [],
      });
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    await _apiClient.postJson('/student/hosting/', {
      'guest_university_id': guestUniversityId,
      'guest_national_id': guestNationalId,
      'guest_full_name': guestFullName,
      'guest_phone': guestPhone,
      'guest_governorate': guestGovernorate,
      'justification': justification,
    });
    await syncFromServer();
  }

  Future<void> respondToHostingConsentOnServer({
    required int approvalId,
    required String decision,
    String notes = '',
  }) async {
    if (_isDemoMode && _demoPayload != null) {
      (_demoPayload!['pending_hosting_consents'] as List?)?.removeWhere(
        (e) => ((e as Map)['id'] as num?)?.toInt() == approvalId,
      );
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    await _apiClient.postJson('/student/hosting/approvals/$approvalId/respond/', {
      'decision': decision,
      'notes': notes,
    });
    await syncFromServer();
  }

  Future<void> submitRoomTransferToServer({
    required int targetBedId,
    required String reason,
  }) async {
    if (_isDemoMode && _demoPayload != null) {
      final list = (_demoPayload!['transfer_requests'] as List);
      list.insert(0, {
        'id': ++_demoSeq,
        'source_room': '101',
        'source_bed': 'B1',
        'target_building': 'مبنى الفاروق (أ)',
        'target_room': '202',
        'target_bed': 'B2',
        'reason': reason,
        'status': 'PENDING',
        'status_display': 'قيد المراجعة والاعتماد',
        'reject_reason': '',
        'requested_at': DateTime.now().toIso8601String(),
      });
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    await _apiClient.postJson('/student/transfers/', {
      'target_bed_id': targetBedId,
      'reason': reason,
    });
    await syncFromServer();
  }

  Future<void> addPersonalItemToServer({
    required String itemName,
    required String serialOrDescription,
  }) async {
    if (_isDemoMode && _demoPayload != null) {
      final list = (_demoPayload!['personal_items'] as List);
      list.insert(0, {
        'id': ++_demoSeq,
        'item_name': itemName,
        'serial_or_description': serialOrDescription.isEmpty ? 'غير محدد' : serialOrDescription,
        'is_cleared_for_exit': false,
        'declared_at': DateTime.now().toIso8601String(),
      });
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    await _apiClient.postJson('/student/personal-items/', {
      'item_name': itemName,
      'serial_or_description': serialOrDescription,
    });
    await syncFromServer();
  }

  Future<void> reportCardLossToServer(String reason) async {
    if (_isDemoMode && _demoPayload != null) {
      final notifs = (_demoPayload!['notifications'] as List);
      notifs.insert(0, {
        'id': ++_demoSeq,
        'type': 'HOUSING_ALLOCATION',
        'type_display': 'بطاقة السكن',
        'title': 'تم استلام بلاغ فقدان/تلف البطاقة',
        'message': 'تم تحويل بلاغك لوحدة نظم المعلومات: $reason',
        'is_read': false,
        'created_at': DateTime.now().toIso8601String(),
      });
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    await _apiClient.postJson('/student/card-loss-report/', {'reason': reason});
    await syncFromServer();
  }

  /// Shneiderman Rule 6: Reverses/cancels a pending student request on PostgreSQL (or Demo state).
  Future<void> cancelPendingRequestOnServer(String kind, int objId) async {
    if (_isDemoMode && _demoPayload != null) {
      final keyMap = {
        'leave': 'leaves',
        'permit': 'late_permits',
        'transfer': 'transfer_requests',
        'hosting': 'hosting_requests',
      };
      if (kind == 'personal-item') {
        (_demoPayload!['personal_items'] as List?)?.removeWhere(
          (e) => ((e as Map)['id'] as num?)?.toInt() == objId,
        );
      } else if (keyMap.containsKey(kind)) {
        for (final item in ((_demoPayload![keyMap[kind]] as List?) ?? [])) {
          final m = item as Map<String, dynamic>;
          if ((m['id'] as num?)?.toInt() == objId) {
            m['status'] = 'CANCELLED';
            m['status_display'] = 'ملغى من الطالب قبل الاعتماد';
          }
        }
      }
      _applyDashboardPayload(_demoPayload!);
      return;
    }
    await _apiClient.postJson('/student/cancel/$kind/$objId/', {});
    await syncFromServer();
  }

  void markNotificationAsRead(String id) {
    final index = _notifications.indexWhere((n) => n.id == id);
    if (index != -1) {
      _notifications[index] = _notifications[index].copyWith(isRead: true);
      notifyListeners();
    }
    if (_apiClient.hasToken) {
      _apiClient.postJson('/student/notifications/$id/read/', {}).catchError((_) => <String, dynamic>{});
    }
  }

  void markAllNotificationsAsRead() {
    _notifications = _notifications.map((n) => n.copyWith(isRead: true)).toList();
    notifyListeners();
    if (_apiClient.hasToken) {
      _apiClient.postJson('/student/notifications/read-all/', {}).catchError((_) => <String, dynamic>{});
    }
  }
}
