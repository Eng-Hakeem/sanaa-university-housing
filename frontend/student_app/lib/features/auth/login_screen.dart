import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/constants/app_constants.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/hci_components.dart';
import '../../data/providers/app_state_provider.dart';
import '../home/main_navigation_shell.dart';
import 'forgot_password_screen.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _idController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _obscurePassword = true;
  bool _rememberMe = true;
  bool _isLoading = false;

  void _handleLogin() async {
    if (_formKey.currentState!.validate()) {
      setState(() => _isLoading = true);
      final state = context.read<AppStateProvider>();
      final ok = await state.loginWithServer(
        _idController.text.trim(),
        _passwordController.text,
      );
      if (!mounted) return;
      setState(() => _isLoading = false);

      if (ok) {
        Navigator.pushReplacement(
          context,
          MaterialPageRoute(builder: (_) => const MainNavigationShell()),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              state.lastSyncError ?? 'تعذر تسجيل الدخول؛ تحقق من الرقم الجامعي وكلمة المرور.',
              style: GoogleFonts.cairo(),
            ),
            backgroundColor: AppTheme.crimson,
          ),
        );
      }
    }
  }

  @override
  void dispose() {
    _idController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  void _showApiConnectionSettingsDialog() {
    final state = context.read<AppStateProvider>();
    final urlCtrl = TextEditingController(text: state.activeApiBaseUrl);
    String? pingMessage;
    bool pingSuccess = false;
    bool pinging = false;

    showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModalState) => AlertDialog(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
          title: Row(
            children: [
              const Icon(Icons.settings_ethernet, color: AppTheme.primaryGreen, size: 22),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'إعدادات اتصال الـ API والوضع المزدوج',
                  style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold),
                ),
              ),
            ],
          ),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'يمكنك ربط التطبيق بخادم الـ Backend الحالي أو تغيير الرابط فوراً عند استلام API سار الرسمي:',
                  style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary),
                ),
                const SizedBox(height: 12),
                CustomTextField(
                  label: 'رابط خادم الـ Backend (API Base URL)',
                  hint: 'http://127.0.0.1:8001/api/v1',
                  controller: urlCtrl,
                  prefixIcon: Icons.link,
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    ActionChip(
                      label: Text('حاسوب / ويب محلي', style: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold)),
                      onPressed: () => setModalState(() => urlCtrl.text = 'http://127.0.0.1:8001/api/v1'),
                    ),
                    ActionChip(
                      label: Text('محاكي أندرويد', style: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold)),
                      onPressed: () => setModalState(() => urlCtrl.text = 'http://10.0.2.2:8001/api/v1'),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton.icon(
                    icon: pinging
                        ? const SizedBox(width: 15, height: 15, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.wifi_find, size: 18),
                    label: Text('فحص الاتصال بالخادم (Ping)', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold)),
                    onPressed: pinging
                        ? null
                        : () async {
                            setModalState(() {
                              pinging = true;
                              pingMessage = null;
                            });
                            await state.setCustomApiBaseUrl(urlCtrl.text.trim());
                            try {
                              final res = await state.pingServerHealth();
                              setModalState(() {
                                pinging = false;
                                pingSuccess = true;
                                pingMessage = 'متصل بالخادم بنجاح ✓ (العام المفتوح: ${res['open_academic_year'] ?? 'متاح'})';
                              });
                            } catch (_) {
                              setModalState(() {
                                pinging = false;
                                pingSuccess = false;
                                pingMessage = 'تعذر الوصول للخادم حالياً — يمكنك حفظ الرابط أو استخدام الوضع التجريبي المستقل.';
                              });
                            }
                          },
                  ),
                ),
                if (pingMessage != null) ...[
                  const SizedBox(height: 8),
                  Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: (pingSuccess ? AppTheme.success : AppTheme.goldDark).withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(
                      pingMessage!,
                      style: GoogleFonts.cairo(
                        fontSize: 11.5,
                        fontWeight: FontWeight.bold,
                        color: pingSuccess ? AppTheme.success : AppTheme.goldDark,
                      ),
                    ),
                  ),
                ],
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: Text('إغلاق', style: GoogleFonts.cairo()),
            ),
            ElevatedButton(
              style: ElevatedButton.styleFrom(backgroundColor: AppTheme.primaryGreen, foregroundColor: Colors.white),
              onPressed: () async {
                await state.setCustomApiBaseUrl(urlCtrl.text.trim());
                if (ctx.mounted) Navigator.pop(ctx);
                if (mounted) {
                  HciFeedback.success(context, 'تم حفظ رابط الخادم: ${state.activeApiBaseUrl}');
                }
              },
              child: Text('حفظ الرابط', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _handleEnterDemoMode() async {
    final state = context.read<AppStateProvider>();
    await state.loginInDemoMode(universityId: _idController.text.trim());
    if (!mounted) return;
    HciFeedback.info(context, 'تم الدخول بالوضع التجريبي التفاعلي المستقل (بدون خادم) ✓');
    Navigator.pushReplacement(
      context,
      MaterialPageRoute(builder: (_) => const MainNavigationShell()),
    );
  }

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final activeUrl = context.watch<AppStateProvider>().activeApiBaseUrl;

    return Scaffold(
      body: SingleChildScrollView(
        child: Column(
          children: [
            // ترويسة علوية فاخرة مع زر إعدادات رابط الـ API
            Container(
              width: double.infinity,
              padding: const EdgeInsets.only(top: 44, bottom: 32, left: 20, right: 20),
              decoration: const BoxDecoration(
                gradient: AppTheme.primaryGradient,
                borderRadius: BorderRadius.only(
                  bottomLeft: Radius.circular(32),
                  bottomRight: Radius.circular(32),
                ),
              ),
              child: Column(
                children: [
                  Align(
                    alignment: AlignmentDirectional.topEnd,
                    child: TextButton.icon(
                      style: TextButton.styleFrom(
                        foregroundColor: Colors.white,
                        backgroundColor: Colors.white.withValues(alpha: 0.14),
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
                      ),
                      icon: const Icon(Icons.settings_ethernet, size: 16, color: AppTheme.goldLight),
                      label: Text(
                        'إعدادات API',
                        style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.bold, color: Colors.white),
                      ),
                      onPressed: _showApiConnectionSettingsDialog,
                    ),
                  ),
                  Container(
                    width: 90,
                    height: 90,
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      shape: BoxShape.circle,
                      boxShadow: [
                        BoxShadow(
                          color: Colors.black.withValues(alpha: 0.15),
                          blurRadius: 15,
                          offset: const Offset(0, 5),
                        ),
                      ],
                    ),
                    child: Image.asset(
                      AppConstants.universityLogo,
                      fit: BoxFit.contain,
                    ),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    AppConstants.universityName,
                    style: GoogleFonts.cairo(
                      fontSize: 22,
                      fontWeight: FontWeight.bold,
                      color: Colors.white,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    'تسجيل الدخول - بوابة الطالب الموحدة',
                    style: GoogleFonts.cairo(
                      fontSize: 13,
                      color: AppTheme.goldLight,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ),
            ),

            // نموذج الدخول المتجاوب لجميع الشاشات (هواتف، أجهزة لوحية، سطح المكتب)
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 520),
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Form(
                    key: _formKey,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                    Text(
                      'أهلاً بك مجدداً',
                      style: GoogleFonts.cairo(
                        fontSize: 20,
                        fontWeight: FontWeight.bold,
                        color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'سجل دخولك باستخدام الرقم الجامعي المعتمد في نظام سار (SAR)',
                      style: GoogleFonts.cairo(
                        fontSize: 13,
                        color: AppTheme.lightTextSecondary,
                      ),
                    ),
                    const SizedBox(height: 24),

                    // حقل الرقم الجامعي
                    CustomTextField(
                      label: 'الرقم الجامعي (SAR ID)',
                      hint: 'مثال: 44102938',
                      controller: _idController,
                      prefixIcon: Icons.badge_outlined,
                      keyboardType: TextInputType.number,
                      validator: (val) {
                        if (val == null || val.isEmpty) return 'الرجاء إدخال الرقم الجامعي';
                        return null;
                      },
                    ),
                    const SizedBox(height: 18),

                    // حقل كلمة المرور
                    CustomTextField(
                      label: 'كلمة المرور',
                      hint: '••••••••',
                      controller: _passwordController,
                      prefixIcon: Icons.lock_outline,
                      obscureText: _obscurePassword,
                      suffixIcon: IconButton(
                        icon: Icon(
                          _obscurePassword ? Icons.visibility_outlined : Icons.visibility_off_outlined,
                          color: AppTheme.lightTextSecondary,
                          size: 20,
                        ),
                        onPressed: () => setState(() => _obscurePassword = !_obscurePassword),
                      ),
                      validator: (val) {
                        if (val == null || val.isEmpty) return 'الرجاء إدخال كلمة المرور';
                        return null;
                      },
                    ),
                    const SizedBox(height: 12),

                    // تذكرني ونسيت كلمة المرور
                    Wrap(
                      alignment: WrapAlignment.spaceBetween,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      spacing: 8,
                      children: [
                        Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Checkbox(
                              value: _rememberMe,
                              activeColor: AppTheme.primaryGreen,
                              onChanged: (val) => setState(() => _rememberMe = val ?? true),
                            ),
                            Text(
                              'تذكر الحساب',
                              style: GoogleFonts.cairo(
                                fontSize: 13,
                                color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                              ),
                            ),
                          ],
                        ),
                        TextButton(
                          onPressed: () {
                            Navigator.push(
                              context,
                              MaterialPageRoute(builder: (_) => const ForgotPasswordScreen()),
                            );
                          },
                          child: Text(
                            'نسيت كلمة المرور؟',
                            style: GoogleFonts.cairo(
                              fontSize: 13,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.primaryGreen,
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 24),

                    // زر الدخول بالخادم الحي
                    CustomButton(
                      text: 'تسجيل الدخول عبر الخادم',
                      icon: Icons.login,
                      isLoading: _isLoading,
                      onPressed: _handleLogin,
                    ),
                    const SizedBox(height: 12),

                    // زر الوضع المزدوج: المعاينة التفاعلية المستقلة بدون خادم
                    CustomButton(
                      text: 'معاينة الواجهات بالوضع التجريبي المستقل',
                      icon: Icons.play_circle_outline,
                      isOutlined: true,
                      backgroundColor: AppTheme.goldDark,
                      onPressed: _handleEnterDemoMode,
                    ),
                    const SizedBox(height: 8),
                    Center(
                      child: Text(
                        'الخادم المربوط: $activeUrl',
                        style: GoogleFonts.cairo(fontSize: 10.5, color: AppTheme.lightTextSecondary),
                      ),
                    ),
                    const SizedBox(height: 18),

                    // شريط التكامل الجامعي
                    Container(
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(
                        color: isDark ? AppTheme.darkSurfaceElevated : const Color(0xFFF1F5F9),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(
                          color: isDark ? AppTheme.darkBorder : AppTheme.lightBorder,
                        ),
                      ),
                      child: Row(
                        children: [
                          const Icon(Icons.verified, color: AppTheme.primaryGreen, size: 22),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Text(
                              'يتم التحقق من بيانات القيد والحالة الأكاديمية لحظياً عبر واجهة الربط المباشر مع نظام سار (SAR API).',
                              style: GoogleFonts.cairo(
                                fontSize: 11.5,
                                color: isDark ? AppTheme.darkTextSecondary : AppTheme.lightTextSecondary,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
