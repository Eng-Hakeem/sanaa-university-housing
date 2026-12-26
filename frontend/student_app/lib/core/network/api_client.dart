import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

/// Enterprise Dual-Mode HTTP/JWT Client connecting Flutter Student App to Backend REST API (/api/v1/).
/// - Auto-detects Android Emulator (10.0.2.2:8001) vs Desktop/Web/iOS (127.0.0.1:8001).
/// - Allows runtime reconfiguration of the Backend API URL (saved in SharedPreferences)
///   for real device Wi-Fi testing or switching to the teammate's production SAAR backend.
/// - Persists JWT access & refresh tokens across app restarts.
class HousingApiClient {
  static const String _prefAccessKey = 'su_jwt_access_token';
  static const String _prefRefreshKey = 'su_jwt_refresh_token';
  static const String _prefBaseUrlKey = 'su_custom_api_base_url';

  static const String _envBaseUrl = String.fromEnvironment('API_BASE_URL', defaultValue: '');

  String? _customBaseUrl;
  String? _accessToken;
  String? _refreshToken;

  static String get defaultPlatformBaseUrl {
    if (_envBaseUrl.isNotEmpty) return _envBaseUrl;
    if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:8001/api/v1';
    }
    return 'http://127.0.0.1:8001/api/v1';
  }

  String get activeBaseUrl {
    final raw = (_customBaseUrl != null && _customBaseUrl!.trim().isNotEmpty)
        ? _customBaseUrl!.trim()
        : defaultPlatformBaseUrl;
    return raw.endsWith('/') ? raw.substring(0, raw.length - 1) : raw;
  }

  bool get hasToken => _accessToken != null && _accessToken!.isNotEmpty;
  String? get refreshToken => _refreshToken;

  Future<void> initFromStorage() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      _customBaseUrl = prefs.getString(_prefBaseUrlKey);
      _accessToken = prefs.getString(_prefAccessKey);
      _refreshToken = prefs.getString(_prefRefreshKey);
    } catch (_) {}
  }

  Future<void> setCustomBaseUrl(String? url) async {
    final cleaned = (url ?? '').trim();
    _customBaseUrl = cleaned.isEmpty ? null : cleaned;
    try {
      final prefs = await SharedPreferences.getInstance();
      if (_customBaseUrl == null) {
        await prefs.remove(_prefBaseUrlKey);
      } else {
        await prefs.setString(_prefBaseUrlKey, _customBaseUrl!);
      }
    } catch (_) {}
  }

  Future<void> saveTokens(String access, String refresh) async {
    _accessToken = access;
    _refreshToken = refresh;
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_prefAccessKey, access);
      await prefs.setString(_prefRefreshKey, refresh);
    } catch (_) {}
  }

  Future<void> clearTokens() async {
    _accessToken = null;
    _refreshToken = null;
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.remove(_prefAccessKey);
      await prefs.remove(_prefRefreshKey);
    } catch (_) {}
  }

  Map<String, String> _headers({bool authenticated = true}) {
    final headers = <String, String>{
      'Content-Type': 'application/json; charset=utf-8',
      'Accept': 'application/json',
    };
    if (authenticated && _accessToken != null && _accessToken!.isNotEmpty) {
      headers['Authorization'] = 'Bearer $_accessToken';
    }
    return headers;
  }

  /// Pings /api/v1/health/ to check whether the Backend server is online.
  Future<Map<String, dynamic>> pingHealth() async {
    final uri = Uri.parse('$activeBaseUrl/health/');
    final resp = await http
        .get(uri, headers: _headers(authenticated: false))
        .timeout(const Duration(seconds: 5));
    final decoded = jsonDecode(utf8.decode(resp.bodyBytes)) as Map<String, dynamic>;
    if (resp.statusCode == 200) {
      return decoded;
    }
    throw Exception('استجاب الخادم برمز (${resp.statusCode}).');
  }

  Future<Map<String, dynamic>> login({
    required String universityId,
    required String password,
  }) async {
    final uri = Uri.parse('$activeBaseUrl/auth/login/');
    final resp = await http
        .post(
          uri,
          headers: _headers(authenticated: false),
          body: jsonEncode({
            'university_id': universityId.trim(),
            'password': password,
          }),
        )
        .timeout(const Duration(seconds: 12));

    final decoded = jsonDecode(utf8.decode(resp.bodyBytes)) as Map<String, dynamic>;
    if (resp.statusCode == 200 && decoded['access'] != null) {
      await saveTokens(
        decoded['access'].toString(),
        (decoded['refresh'] ?? '').toString(),
      );
      return decoded;
    }
    throw Exception(decoded['detail'] ?? 'فشل تسجيل الدخول عبر الخادم.');
  }

  Future<Map<String, dynamic>> requestPasswordReset({
    required String universityId,
    required String phone,
    String targetAuthority = 'ALL',
    String note = '',
  }) async {
    final uri = Uri.parse('$activeBaseUrl/auth/forgot-password/');
    final resp = await http
        .post(
          uri,
          headers: _headers(authenticated: false),
          body: jsonEncode({
            'university_id': universityId.trim(),
            'phone': phone.trim(),
            'target_authority': targetAuthority,
            'note': note.trim(),
          }),
        )
        .timeout(const Duration(seconds: 10));
    final decoded = jsonDecode(utf8.decode(resp.bodyBytes)) as Map<String, dynamic>;
    if (resp.statusCode >= 200 && resp.statusCode < 300) {
      return decoded;
    }
    throw Exception(decoded['detail'] ?? 'تعذر إرسال طلب استعادة كلمة المرور.');
  }

  Future<Map<String, dynamic>> checkPasswordResetStatus({
    required String universityId,
    required String phone,
  }) async {
    final uri = Uri.parse('$activeBaseUrl/auth/forgot-password/').replace(
      queryParameters: {
        'university_id': universityId.trim(),
        'phone': phone.trim(),
      },
    );
    final resp = await http
        .get(uri, headers: _headers(authenticated: false))
        .timeout(const Duration(seconds: 10));
    final decoded = jsonDecode(utf8.decode(resp.bodyBytes)) as Map<String, dynamic>;
    if (resp.statusCode >= 200 && resp.statusCode < 300) {
      return decoded;
    }
    throw Exception(decoded['detail'] ?? 'تعذر التحقق من حالة الطلب.');
  }

  Future<Map<String, dynamic>> changePassword({
    required String currentPassword,
    required String newPassword,
    required String confirmPassword,
  }) async {
    return postJson('/auth/change-password/', {
      'current_password': currentPassword,
      'new_password': newPassword,
      'confirm_password': confirmPassword,
    });
  }

  Future<Map<String, dynamic>> getJson(String path) async {
    final uri = Uri.parse('$activeBaseUrl$path');
    final resp = await http
        .get(uri, headers: _headers())
        .timeout(const Duration(seconds: 12));

    final decoded = jsonDecode(utf8.decode(resp.bodyBytes)) as Map<String, dynamic>;
    if (resp.statusCode >= 200 && resp.statusCode < 300) {
      return decoded;
    }
    throw Exception(decoded['detail'] ?? 'تعذر جلب البيانات من الخادم (${resp.statusCode}).');
  }

  Future<Map<String, dynamic>> postJson(
    String path,
    Map<String, dynamic> body,
  ) async {
    final uri = Uri.parse('$activeBaseUrl$path');
    final resp = await http
        .post(uri, headers: _headers(), body: jsonEncode(body))
        .timeout(const Duration(seconds: 12));

    final decoded = jsonDecode(utf8.decode(resp.bodyBytes)) as Map<String, dynamic>;
    if (resp.statusCode >= 200 && resp.statusCode < 300) {
      return decoded;
    }
    throw Exception(decoded['detail'] ?? 'تعذر تنفيذ العملية على الخادم (${resp.statusCode}).');
  }
}
