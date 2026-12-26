import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/glass_card.dart';
import '../../core/widgets/hci_components.dart';
import '../../data/providers/app_state_provider.dart';
import '../auth/login_screen.dart';
import '../notifications/notifications_screen.dart';
import '../clearance/official_certificates_screen.dart';
import '../clearance/appeals_screen.dart';
import '../operations/personal_items_checkin_screen.dart';
import '../operations/guardian_summons_screen.dart';

class StudentProfileScreen extends StatelessWidget {
  const StudentProfileScreen({super.key});

  static Future<void> showChangePasswordDialog(BuildContext context) async {
    final state = context.read<AppStateProvider>();
    final currentCtrl = TextEditingController();
    final newCtrl = TextEditingController();
    final confirmCtrl = TextEditingController();
    bool obscureCurrent = true;
    bool obscureNew = true;
    bool obscureConfirm = true;
    bool submitting = false;
    String? errorMsg;

    await showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModalState) => AlertDialog(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
          title: Row(
            children: [
              const Icon(Icons.lock_reset, color: AppTheme.primaryGreen, size: 24),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'تغيير كلمة المرور وأمان الحساب',
                  style: GoogleFonts.cairo(fontSize: 15.5, fontWeight: FontWeight.bold),
                ),
              ),
            ],
          ),
          content: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 430),
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (state.mustChangePassword) ...[
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: AppTheme.gold.withValues(alpha: 0.14),
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: AppTheme.goldDark.withValues(alpha: 0.4)),
                      ),
                      child: Row(
                        children: [
                          const Icon(Icons.warning_amber_rounded, color: AppTheme.goldDark, size: 20),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              'حسابك مضبوط حالياً على كلمة المرور الافتراضية المؤقتة (123456)؛ يرجى تعيين كلمة مرور شخصية جديدة.',
                              style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.w600),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 14),
                  ],
                  CustomTextField(
                    label: 'كلمة المرور الحالية',
                    hint: state.mustChangePassword ? 'الافتراضية الحالية: 123456' : 'أدخل كلمة المرور الحالية',
                    controller: currentCtrl,
                    prefixIcon: Icons.lock_outline,
                    obscureText: obscureCurrent,
                    suffixIcon: IconButton(
                      icon: Icon(
                        obscureCurrent ? Icons.visibility_outlined : Icons.visibility_off_outlined,
                        size: 19,
                        color: AppTheme.lightTextSecondary,
                      ),
                      onPressed: () => setModalState(() => obscureCurrent = !obscureCurrent),
                    ),
                  ),
                  const SizedBox(height: 12),
                  CustomTextField(
                    label: 'كلمة المرور الجديدة (6 خانات على الأقل)',
                    hint: 'أدخل كلمة مرور شخصية جديدة',
                    controller: newCtrl,
                    prefixIcon: Icons.vpn_key_outlined,
                    obscureText: obscureNew,
                    suffixIcon: IconButton(
                      icon: Icon(
                        obscureNew ? Icons.visibility_outlined : Icons.visibility_off_outlined,
                        size: 19,
                        color: AppTheme.lightTextSecondary,
                      ),
                      onPressed: () => setModalState(() => obscureNew = !obscureNew),
                    ),
                  ),
                  const SizedBox(height: 12),
                  CustomTextField(
                    label: 'تأكيد كلمة المرور الجديدة',
                    hint: 'أعد إدخال كلمة المرور الجديدة',
                    controller: confirmCtrl,
                    prefixIcon: Icons.verified_user_outlined,
                    obscureText: obscureConfirm,
                    suffixIcon: IconButton(
                      icon: Icon(
                        obscureConfirm ? Icons.visibility_outlined : Icons.visibility_off_outlined,
                        size: 19,
                        color: AppTheme.lightTextSecondary,
                      ),
                      onPressed: () => setModalState(() => obscureConfirm = !obscureConfirm),
                    ),
                  ),
                  if (errorMsg != null) ...[
                    const SizedBox(height: 10),
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: AppTheme.crimson.withValues(alpha: 0.1),
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Text(
                        errorMsg!,
                        style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.bold, color: AppTheme.crimson),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: submitting ? null : () => Navigator.pop(ctx),
              child: Text('إلغاء', style: GoogleFonts.cairo()),
            ),
            ElevatedButton.icon(
              style: ElevatedButton.styleFrom(
                backgroundColor: AppTheme.primaryGreen,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
              ),
              icon: submitting
                  ? const SizedBox(width: 15, height: 15, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : const Icon(Icons.check_circle_outline, size: 18),
              label: Text('حفظ كلمة المرور', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
              onPressed: submitting
                  ? null
                  : () async {
                      setModalState(() {
                        submitting = true;
                        errorMsg = null;
                      });
                      try {
                        await state.changePasswordOnServer(
                          currentPassword: currentCtrl.text,
                          newPassword: newCtrl.text,
                          confirmPassword: confirmCtrl.text,
                        );
                        if (ctx.mounted) Navigator.pop(ctx);
                        if (context.mounted) {
                          HciFeedback.success(context, 'تم تغيير كلمة المرور وتأمين حسابك بنجاح ✓');
                        }
                      } catch (e) {
                        setModalState(() {
                          submitting = false;
                          errorMsg = e.toString().replaceFirst('Exception: ', '');
                        });
                      }
                    },
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final student = state.currentStudent;
    final card = state.housingCard;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('الملف التعريفي والبيانات الأكاديمية'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (state.mustChangePassword) ...[
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(14),
                margin: const EdgeInsets.only(bottom: 18),
                decoration: BoxDecoration(
                  color: AppTheme.gold.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: AppTheme.goldDark.withValues(alpha: 0.45)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.key, color: AppTheme.goldDark, size: 22),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            'مطلوب تغيير كلمة المرور الافتراضية (123456)',
                            style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold, color: AppTheme.goldDark),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'أنت تستخدم كلمة المرور الافتراضية المؤقتة (123456). يرجى تعيين كلمة مرور شخصية جديدة لتأمين حسابك السكني.',
                      style: GoogleFonts.cairo(fontSize: 11.5),
                    ),
                    const SizedBox(height: 10),
                    Align(
                      alignment: AlignmentDirectional.centerEnd,
                      child: ElevatedButton.icon(
                        style: ElevatedButton.styleFrom(
                          backgroundColor: AppTheme.primaryGreen,
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        ),
                        icon: const Icon(Icons.lock_reset, size: 16),
                        label: Text('تغيير كلمة المرور الآن', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold)),
                        onPressed: () => showChangePasswordDialog(context),
                      ),
                    ),
                  ],
                ),
              ),
            ],

            // بطاقة رأس الملف الشخصي
            Center(
              child: Column(
                children: [
                  Container(
                    width: 90,
                    height: 90,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: Colors.white,
                      border: Border.all(color: AppTheme.gold, width: 2.5),
                      boxShadow: [
                        BoxShadow(
                          color: Colors.black.withOpacity(0.08),
                          blurRadius: 15,
                        ),
                      ],
                    ),
                    child: Icon(
                      student.isFemale ? Icons.female : Icons.person,
                      size: 55,
                      color: AppTheme.primaryGreen,
                    ),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    student.fullName,
                    style: GoogleFonts.cairo(
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                      color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Wrap(
                    alignment: WrapAlignment.center,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    spacing: 8,
                    runSpacing: 6,
                    children: [
                      AppBadge(text: student.enrollmentStatus, color: AppTheme.success),
                      HciCopyChip(code: student.universityId, label: 'الرقم الجامعي'),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),

            // 1. البيانات الأكاديمية الواردة من سار (للقراءة فقط)
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  'البيانات الأكاديمية الرسمية (نظام سار)',
                  style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(
                    color: AppTheme.infoBlue.withOpacity(0.12),
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text(
                    'للقراءة فقط (SAR)',
                    style: GoogleFonts.cairo(fontSize: 10.5, fontWeight: FontWeight.bold, color: AppTheme.infoBlue),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            GlassCard(
              padding: const EdgeInsets.all(14),
              child: Column(
                children: [
                  _buildProfileRow('الكلية:', student.college),
                  _buildProfileRow('التخصص الدراسي:', student.major),
                  _buildProfileRow('المستوى الدراسي:', student.level),
                  _buildProfileRow('المعدل التراكمي:', student.gpa),
                  _buildProfileRow('الرقم الوطني:', student.nationalId),
                ],
              ),
            ),
            const SizedBox(height: 20),

            // 2. البيانات السكنية والتواصل
            Text('البيانات السكنية والتواصل', style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            GlassCard(
              padding: const EdgeInsets.all(14),
              child: Column(
                children: [
                  _buildProfileRow('الفرع السكني:', student.branchName),
                  _buildProfileRow('المبنى والغرفة والسرير:', '${card.buildingName} - غرفة (${card.roomNumber}) - سرير (${card.bedNumber})'),
                  _buildProfileRow('رقم الهاتف:', student.phone),
                  _buildProfileRow('البريد الإلكتروني:', student.email),
                  _buildProfileRow('العنوان الدائم:', student.address),
                  _buildProfileRow('فصيلة الدم:', student.bloodType),
                ],
              ),
            ),
            const SizedBox(height: 20),

            // 3. قسم ولي الأمر والوكيل المعتمد (إلزامي للجميع)
            if (student.guardian != null) ...[
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    'بيانات ولي الأمر والوكيل الشرعي',
                    style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                    decoration: BoxDecoration(
                      color: student.isFemale ? Colors.pink.shade50 : AppTheme.primaryGreen.withOpacity(0.1),
                      borderRadius: BorderRadius.circular(6),
                      border: Border.all(color: student.isFemale ? Colors.pink.shade300 : AppTheme.primaryGreen.withOpacity(0.3)),
                    ),
                    child: Text(
                      student.isFemale ? 'إلزامي ومحمي (طالبات)' : 'معتمد رسمي (طلاب)',
                      style: GoogleFonts.cairo(
                        fontSize: 10.5,
                        fontWeight: FontWeight.bold,
                        color: student.isFemale ? Colors.pink.shade800 : AppTheme.primaryGreen,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              GlassCard(
                padding: const EdgeInsets.all(14),
                child: Column(
                  children: [
                    _buildProfileRow('اسم ولي الأمر:', student.guardian!.fullName),
                    _buildProfileRow('صلة القرابة:', student.guardian!.relation),
                    _buildProfileRow('رقم بطاقة الولي:', student.guardian!.nationalId),
                    _buildProfileRow('هاتف ولي الأمر:', student.guardian!.phone),
                    const Divider(height: 16),
                    _buildProfileRow(
                      'الوكيل الشرعي المعتمد:',
                      student.proxy?.isGuardian == true
                          ? '${student.guardian!.fullName} (هو نفسه ولي الأمر)'
                          : (student.proxy?.fullName ?? 'لم يُحدد (اختياري للطلاب)'),
                    ),
                    if (student.proxy != null)
                      _buildProfileRow('صلاحيات الوكيل:', 'المخول الرسمي بالتواصل، الاستلام، الإجازات، والطوارئ'),
                  ],
                ),
              ),
              const SizedBox(height: 20),
            ],

            // قائمة الزوار المصرح لهم (للطالبات في حال وجود زوار معتمدين)
            if (student.approvedVisitors.isNotEmpty) ...[
              Text('قائمة الزوار المصرح لهم بالزيارة', style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold)),
              const SizedBox(height: 10),
              ListView.separated(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: student.approvedVisitors.length,
                separatorBuilder: (ctx, i) => const SizedBox(height: 8),
                itemBuilder: (ctx, i) {
                  final v = student.approvedVisitors[i];
                  return GlassCard(
                    padding: const EdgeInsets.all(12),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Row(
                          children: [
                            const Icon(Icons.person_pin, color: AppTheme.primaryGreen, size: 20),
                            const SizedBox(width: 8),
                            Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(v.name, style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold)),
                                Text('الصلة: ${v.relation} • ${v.phone}', style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
                              ],
                            ),
                          ],
                        ),
                        AppBadge(text: 'مصرح رسمياً', color: AppTheme.success),
                      ],
                    ),
                  );
                },
              ),
              const SizedBox(height: 20),
            ],

            // 4. خدمات ووثائق الطالب الرسمية
            Text('الخدمات والوثائق الرسمية', style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            GlassCard(
              padding: const EdgeInsets.all(4),
              child: Column(
                children: [
                  ListTile(
                    leading: Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(color: AppTheme.gold.withOpacity(0.12), borderRadius: BorderRadius.circular(8)),
                      child: const Icon(Icons.verified_outlined, color: AppTheme.goldDark, size: 20),
                    ),
                    title: Text('الوثائق والإفادات السكنية الرسمية', style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold)),
                    subtitle: Text('استعراض وتحميل إفادة السكن وعقد التعهد بختم QR', style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
                    trailing: const Icon(Icons.arrow_forward_ios, size: 14),
                    onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const OfficialCertificatesScreen())),
                  ),
                  const Divider(height: 1),
                  ListTile(
                    leading: Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(color: AppTheme.crimson.withOpacity(0.1), borderRadius: BorderRadius.circular(8)),
                      child: const Icon(Icons.gavel, color: AppTheme.crimson, size: 20),
                    ),
                    title: Text('مركز التظلمات والاعتراضات', style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold)),
                    subtitle: Text('متابعة قرارات البت الصادرة من نيابة شؤون الطلاب', style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
                    trailing: const Icon(Icons.arrow_forward_ios, size: 14),
                    onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const AppealsScreen())),
                  ),
                  const Divider(height: 1),
                  ListTile(
                    leading: Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(color: const Color(0xFF0F766E).withOpacity(0.1), borderRadius: BorderRadius.circular(8)),
                      child: const Icon(Icons.devices_other, color: Color(0xFF0F766E), size: 20),
                    ),
                    title: Text('الأغراض الشخصية ومحضر استلام الغرفة', style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold)),
                    subtitle: Text('إثبات ملكية الأجهزة الشخصية ومحضر فحص المفتاح', style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
                    trailing: const Icon(Icons.arrow_forward_ios, size: 14),
                    onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const PersonalItemsCheckinScreen())),
                  ),
                  const Divider(height: 1),
                  ListTile(
                    leading: Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(color: const Color(0xFF9333EA).withOpacity(0.1), borderRadius: BorderRadius.circular(8)),
                      child: const Icon(Icons.family_restroom, color: Color(0xFF9333EA), size: 20),
                    ),
                    title: Text('استدعاءات ولي الأمر والوكيل', style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold)),
                    subtitle: Text('متابعة مواعيد الجلسات ونتائج المقابلات الرسمية', style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
                    trailing: const Icon(Icons.arrow_forward_ios, size: 14),
                    onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const GuardianSummonsScreen())),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            // 5. إعدادات الأمان والتطبيق
            Text('إعدادات الأمان والتطبيق والمظهر', style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            GlassCard(
              padding: const EdgeInsets.all(8),
              child: Column(
                children: [
                  ListTile(
                    leading: Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: (state.mustChangePassword ? AppTheme.crimson : AppTheme.primaryGreen).withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Icon(
                        Icons.lock_reset,
                        color: state.mustChangePassword ? AppTheme.crimson : AppTheme.primaryGreen,
                        size: 20,
                      ),
                    ),
                    title: Text('تغيير كلمة المرور وأمان الحساب', style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold)),
                    subtitle: Text(
                      state.mustChangePassword
                          ? 'تنبيه: حسابك مضبوط على الكلمة الافتراضية (123456) — اضغط لتغييرها'
                          : 'تحديث كلمة مرور الدخول الخاصة بحسابك السكني في أي وقت',
                      style: GoogleFonts.cairo(
                        fontSize: 11,
                        color: state.mustChangePassword ? AppTheme.crimson : AppTheme.lightTextSecondary,
                        fontWeight: state.mustChangePassword ? FontWeight.bold : FontWeight.normal,
                      ),
                    ),
                    trailing: const Icon(Icons.arrow_forward_ios, size: 14),
                    onTap: () => showChangePasswordDialog(context),
                  ),
                  const Divider(height: 8),
                  SwitchListTile(
                    title: Text('الوضع الداكن (Dark Mode)', style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold)),
                    secondary: Icon(isDark ? Icons.dark_mode : Icons.light_mode, color: AppTheme.gold),
                    value: state.isDarkMode,
                    activeThumbColor: AppTheme.primaryGreen,
                    onChanged: (val) => state.toggleTheme(),
                  ),
                  const Divider(height: 8),
                  ListTile(
                    leading: const Icon(Icons.sync, color: AppTheme.primaryGreen),
                    title: Text('مزامنة البيانات مع خادم الجامعة', style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold)),
                    subtitle: Text(
                      'تحديث فوري لبيانات الطلب، الإقامة، الحافظة، والإشعارات من قاعدة البيانات',
                      style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary),
                    ),
                    trailing: ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppTheme.primaryGreen,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                        minimumSize: Size.zero,
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                      ),
                      onPressed: () async {
                        await state.syncFromServer();
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(
                              content: Text('تم تحديث كافة بياناتك من قاعدة البيانات بنجاح.', style: GoogleFonts.cairo()),
                              backgroundColor: AppTheme.success,
                            ),
                          );
                        }
                      },
                      child: Text('تحديث الآن', style: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold)),
                    ),
                  ),
                  const Divider(height: 8),
                  ListTile(
                    leading: const Icon(Icons.notifications_outlined, color: AppTheme.primaryGreen),
                    title: Text('مركز الإشعارات والتنبيهات', style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold)),
                    subtitle: Text('استقبال إشعارات القبول، الحافظة، وموافقة الإجازات', style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
                    trailing: const Icon(Icons.arrow_forward_ios, size: 14),
                    onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const NotificationsScreen())),
                  ),
                  const Divider(height: 8),
                  ListTile(
                    leading: Icon(
                      state.isDemoMode ? Icons.play_circle_fill : Icons.cloud_done,
                      color: state.isDemoMode ? AppTheme.goldDark : AppTheme.success,
                    ),
                    title: Text(
                      state.isDemoMode ? 'وضع التشغيل: تجريبي تفاعلي مستقل' : 'وضع التشغيل: متصل بالخادم الحي',
                      style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold),
                    ),
                    subtitle: Text(
                      state.isDemoMode
                          ? 'يعمل بدون خادم لعرض الواجهات؛ سجّل الخروج للربط بخادم الـ Backend'
                          : state.activeApiBaseUrl,
                      style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),

            // زر تسجيل الخروج المحمي بنافذة تأكيد (القاعدة 6 و7)
            CustomButton(
              text: state.isDemoMode ? 'إنهاء الوضع التجريبي والعودة للدخول' : 'تسجيل الخروج من الحساب',
              backgroundColor: AppTheme.crimson,
              icon: Icons.logout,
              onPressed: () async {
                final ok = await HciConfirmDialog.show(
                  context,
                  title: 'تأكيد تسجيل الخروج',
                  message: 'هل أنت متأكد من رغبتك في تسجيل الخروج والعودة لشاشة الدخول؟',
                  confirmLabel: 'تسجيل الخروج',
                );
                if (!ok || !context.mounted) return;
                state.logout();
                Navigator.pushReplacement(
                  context,
                  MaterialPageRoute(builder: (_) => const LoginScreen()),
                );
              },
            ),
            const SizedBox(height: 30),
          ],
        ),
      ),
    );
  }

  Widget _buildProfileRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary)),
          Flexible(
            child: Text(
              value,
              style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold),
              textAlign: TextAlign.end,
            ),
          ),
        ],
      ),
    );
  }
}
