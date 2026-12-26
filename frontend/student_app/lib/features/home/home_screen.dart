import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/constants/app_constants.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/glass_card.dart';
import '../../core/widgets/hci_components.dart';
import '../../data/providers/app_state_provider.dart';
import '../admission/freshmen_apply_screen.dart';
import '../admission/renewal_screen.dart';
import '../admission/third_party_host_screen.dart';
import '../admission/document_management_screen.dart';
import '../clearance/hafitha_payment_screen.dart';
import '../clearance/medical_security_screen.dart';
import '../housing_card/digital_housing_card_screen.dart';
import '../operations/leaves_screen.dart';
import '../operations/attendance_screen.dart';
import '../operations/fines_inventory_screen.dart';
import '../operations/permits_screen.dart';
import '../operations/transfer_eviction_screen.dart';
import '../clearance/appeals_screen.dart';
import '../operations/personal_items_checkin_screen.dart';
import '../notifications/notifications_screen.dart';
import '../clearance/official_certificates_screen.dart';
import '../operations/guardian_summons_screen.dart';
import '../admission/application_history_screen.dart';
import '../profile/student_profile_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  bool _showAllServices = false;
  String _serviceSearchQuery = '';
  final _serviceSearchController = TextEditingController();

  @override
  void dispose() {
    _serviceSearchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final student = state.currentStudent;
    final application = state.application;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      body: SafeArea(
        child: RefreshIndicator(
          color: AppTheme.primaryGreen,
          onRefresh: () async {
            await state.syncFromServer();
            if (context.mounted) {
              HciFeedback.success(context, 'تم تحديث البيانات لحظياً من الخادم ✓');
            }
          },
          child: SingleChildScrollView(
            physics: const AlwaysScrollableScrollPhysics(),
            child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 1180),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // ترويسة الصفحة والترحيب بالطالب
                  _buildTopHeader(context, state, student, isDark),

                  // تنبيه تغيير كلمة المرور الافتراضية المؤقتة (123456) فور الدخول
                  if (state.mustChangePassword)
                    Padding(
                      padding: const EdgeInsets.fromLTRB(20, 14, 20, 4),
                      child: Container(
                        padding: const EdgeInsets.all(14),
                        decoration: BoxDecoration(
                          color: AppTheme.gold.withValues(alpha: 0.14),
                          borderRadius: BorderRadius.circular(14),
                          border: Border.all(color: AppTheme.goldDark.withValues(alpha: 0.45)),
                        ),
                        child: Row(
                          children: [
                            const Icon(Icons.key, color: AppTheme.goldDark, size: 24),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    'أنت تستخدم كلمة المرور الافتراضية المؤقتة (123456)',
                                    style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold, color: AppTheme.goldDark),
                                  ),
                                  Text(
                                    'يرجى تعيين كلمة مرور شخصية جديدة لتأمين حسابك السكني.',
                                    style: GoogleFonts.cairo(fontSize: 11.5),
                                  ),
                                ],
                              ),
                            ),
                            const SizedBox(width: 8),
                            ElevatedButton(
                              style: ElevatedButton.styleFrom(
                                backgroundColor: AppTheme.primaryGreen,
                                foregroundColor: Colors.white,
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                              ),
                              onPressed: () => StudentProfileScreen.showChangePasswordDialog(context),
                              child: Text('تغيير الآن', style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.bold)),
                            ),
                          ],
                        ),
                      ),
                    ),

                  // تنبيه تأكيد ترشيح قائمة الانتظار خلال المهلة (FR-MER-08)
                  if (state.waitlistEntry != null && state.waitlistEntry!['status'] == 'NOMINATED')
                    _buildWaitlistNominationCard(context, state, isDark),

                  // بطاقة المخطط الزمني الحي للطلب (تظهر فقط بعد تقديم الطلب)
                  if (state.hasSubmittedApplication)
                    _buildLiveApplicationTimeline(context, state, application, isDark)
                  else
                    _buildNoApplicationCard(context, state, isDark),

                  // شبكة الخدمات السكنية السريعة
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                    child: Wrap(
                      alignment: WrapAlignment.spaceBetween,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      spacing: 8,
                      runSpacing: 6,
                      children: [
                        Text(
                          'الخدمات السكنية والمعاملات',
                          style: GoogleFonts.cairo(
                            fontSize: 17,
                            fontWeight: FontWeight.bold,
                            color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                          ),
                        ),
                        AppBadge(
                          text: state.academicYearName,
                          color: AppTheme.primaryGreen,
                        ),
                      ],
                    ),
                  ),

                  _buildServicesGrid(context),

                  // شريط التعاميم والتنبيهات الرسمية المقروءة من PostgreSQL
                  _buildAnnouncementsSection(context, state, isDark),

                  const SizedBox(height: 30),
                ],
              ),
            ),
          ),
          ),
        ),
      ),
    );
  }

  Widget _buildWaitlistNominationCard(BuildContext context, AppStateProvider state, bool isDark) {
    final wl = state.waitlistEntry!;
    final entryId = (wl['id'] as num).toInt();
    final deadline = (wl['response_deadline'] ?? '').toString().replaceAll('T', ' ').split('.').first;
    final canConfirm = wl['can_confirm'] == true;

    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
      child: GlassCard(
        padding: const EdgeInsets.all(16),
        border: Border.all(color: AppTheme.gold, width: 1.5),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(Icons.stars, color: AppTheme.goldDark, size: 24),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'تم ترشيحك من قائمة الانتظار لشغل مقعد شاغر!',
                    style: GoogleFonts.cairo(fontSize: 14, fontWeight: FontWeight.bold, color: AppTheme.goldDark),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Text(
              'الموعد النهائي لتأكيد الترشيح قبل الإزاحة التلقائية: $deadline',
              style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.crimson, fontWeight: FontWeight.w700),
            ),
            if (canConfirm) ...[
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: ElevatedButton.icon(
                      style: ElevatedButton.styleFrom(backgroundColor: AppTheme.primaryGreen, foregroundColor: Colors.white),
                      icon: const Icon(Icons.check_circle_outline, size: 18),
                      label: Text('تأكيد القبول', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold)),
                      onPressed: () async {
                        try {
                          await state.respondToWaitlistNomination(entryId, 'CONFIRM');
                          if (context.mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(content: Text('تم تأكيد الترشيح والانتقال لمرحلة الفحص الطبي.', style: GoogleFonts.cairo()), backgroundColor: AppTheme.success),
                            );
                          }
                        } catch (e) {
                          if (context.mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(content: Text(e.toString(), style: GoogleFonts.cairo()), backgroundColor: AppTheme.crimson),
                            );
                          }
                        }
                      },
                    ),
                  ),
                  const SizedBox(width: 10),
                  OutlinedButton(
                    onPressed: () async {
                      await state.respondToWaitlistNomination(entryId, 'DECLINE');
                    },
                    child: Text('اعتذار', style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.crimson)),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }

  // بطاقة دعوة تقديم طلب تسكين (عند عدم وجود طلب مقدم)
  Widget _buildNoApplicationCard(BuildContext context, AppStateProvider state, bool isDark) {
    return Padding(
      padding: const EdgeInsets.all(16),
      child: GlassCard(
        padding: const EdgeInsets.all(20),
        gradient: isDark ? AppTheme.darkCardGradient : null,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppTheme.primaryGreen.withValues(alpha: 0.12),
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(Icons.assignment_outlined, color: AppTheme.primaryGreen, size: 28),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'طلب التسكين (${state.academicYearName})',
                        style: GoogleFonts.cairo(
                          fontSize: 15.5,
                          fontWeight: FontWeight.bold,
                          color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                        ),
                      ),
                      Text(
                        'لم تقم بتقديم طلب تسكين مستجد بعد',
                        style: GoogleFonts.cairo(
                          fontSize: 12,
                          color: AppTheme.crimson,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Text(
              'للبدء في إجراءات ومسار القبول السكني المعتمد بجامعة صنعاء، يرجى تعبئة استمارة التقديم ورفع الوثائق المطلوبة.',
              style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary),
            ),
            const SizedBox(height: 16),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.primaryGreen,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                ),
                icon: const Icon(Icons.person_add_alt_1, size: 20),
                label: Text(
                  'تقديم طلب تسكين مستجد الآن',
                  style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold),
                ),
                onPressed: () => Navigator.push(
                  context,
                  MaterialPageRoute(builder: (_) => const FreshmenApplyScreen()),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // 1. الترويسة العلوية
  Widget _buildTopHeader(BuildContext context, AppStateProvider state, dynamic student, bool isDark) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: isDark ? AppTheme.darkSurface : Colors.white,
        border: Border(
          bottom: BorderSide(color: isDark ? AppTheme.darkBorder : AppTheme.lightBorder),
        ),
      ),
      child: Column(
        children: [
          Row(
            children: [
              // صورة وشعار الجامعة
              Container(
                width: 52,
                height: 52,
                padding: const EdgeInsets.all(4),
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  border: Border.all(color: AppTheme.gold, width: 1.5),
                  color: Colors.white,
                ),
                child: Image.asset(AppConstants.universityLogo, fit: BoxFit.contain),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Flexible(
                          child: Text(
                            student.fullName,
                            style: GoogleFonts.cairo(
                              fontSize: 16,
                              fontWeight: FontWeight.bold,
                              color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                            ),
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                        const SizedBox(width: 6),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                          decoration: BoxDecoration(
                            color: student.isFemale ? Colors.pink.shade50 : Colors.blue.shade50,
                            borderRadius: BorderRadius.circular(6),
                            border: Border.all(
                              color: student.isFemale ? Colors.pink.shade300 : Colors.blue.shade300,
                              width: 0.8,
                            ),
                          ),
                          child: Text(
                            student.isFemale ? 'طالبة' : 'طالب',
                            style: GoogleFonts.cairo(
                              fontSize: 10,
                              fontWeight: FontWeight.bold,
                              color: student.isFemale ? Colors.pink.shade800 : Colors.blue.shade800,
                            ),
                          ),
                        ),
                      ],
                    ),
                    Text(
                      '${student.college} • ${student.major}',
                      style: GoogleFonts.cairo(
                        fontSize: 12,
                        color: AppTheme.lightTextSecondary,
                      ),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ],
                ),
              ),
              Stack(
                children: [
                  IconButton(
                    icon: Icon(
                      Icons.notifications_outlined,
                      color: isDark ? AppTheme.gold : AppTheme.primaryGreen,
                    ),
                    onPressed: () => Navigator.push(
                      context,
                      MaterialPageRoute(builder: (_) => const NotificationsScreen()),
                    ),
                  ),
                  if (state.unreadNotificationsCount > 0)
                    Positioned(
                      top: 6,
                      right: 6,
                      child: Container(
                        padding: const EdgeInsets.all(4),
                        decoration: const BoxDecoration(
                          shape: BoxShape.circle,
                          color: AppTheme.crimson,
                        ),
                        child: Text(
                          '${state.unreadNotificationsCount}',
                          style: GoogleFonts.cairo(
                            fontSize: 9.5,
                            fontWeight: FontWeight.bold,
                            color: Colors.white,
                          ),
                        ),
                      ),
                    ),
                ],
              ),
              IconButton(
                icon: Icon(
                  state.isDarkMode ? Icons.light_mode : Icons.dark_mode_outlined,
                  color: isDark ? AppTheme.gold : AppTheme.primaryGreen,
                ),
                onPressed: () => state.toggleTheme(),
              ),
            ],
          ),

          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            decoration: BoxDecoration(
              color: isDark ? AppTheme.darkSurfaceElevated : const Color(0xFFF8FAFC),
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: isDark ? AppTheme.darkBorder : AppTheme.lightBorder),
            ),
            child: Row(
              children: [
                const Icon(Icons.location_city, size: 16, color: AppTheme.primaryGreen),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    student.branchName,
                    style: GoogleFonts.cairo(
                      fontSize: 11.5,
                      fontWeight: FontWeight.w600,
                      color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                    ),
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                  decoration: BoxDecoration(
                    color: AppTheme.success.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(4),
                  ),
                  child: Text(
                    'SAR: ${student.universityId}',
                    style: GoogleFonts.cairo(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.success,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // 2. المخطط الزمني الحي لمسار القبول والاعتمادات
  Widget _buildLiveApplicationTimeline(
      BuildContext context, AppStateProvider state, dynamic application, bool isDark) {
    final currentStep = application.currentStep;

    return Padding(
      padding: const EdgeInsets.all(16),
      child: GlassCard(
        padding: const EdgeInsets.all(18),
        gradient: isDark ? AppTheme.darkCardGradient : null,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(6),
                      decoration: BoxDecoration(
                        color: AppTheme.gold.withValues(alpha: 0.15),
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: const Icon(Icons.timeline, color: AppTheme.gold, size: 20),
                    ),
                    const SizedBox(width: 10),
                    Text(
                      'مسار طلب التسكين والاعتمادات',
                      style: GoogleFonts.cairo(
                        fontSize: 15,
                        fontWeight: FontWeight.bold,
                        color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                      ),
                    ),
                  ],
                ),
                AppBadge(text: application.status),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  'طلب رقم: ${application.id} • العام السكني: ${application.academicYear}',
                  style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary),
                ),
                InkWell(
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => const ApplicationHistoryScreen()),
                  ),
                  child: Row(
                    children: [
                      Text(
                        'سجل التتبع والتاريخ',
                        style: GoogleFonts.cairo(
                          fontSize: 11,
                          fontWeight: FontWeight.bold,
                          color: isDark ? AppTheme.gold : AppTheme.primaryGreen,
                        ),
                      ),
                      const SizedBox(width: 2),
                      Icon(
                        Icons.arrow_back_ios_new,
                        size: 10,
                        color: isDark ? AppTheme.gold : AppTheme.primaryGreen,
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),


            // القاعدة 4 (الإغلاق المنطقي): شريط نسبة الإنجاز المئوية للمراحل الثماني
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  'تقدم المسار: المرحلة $currentStep من 8',
                  style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen),
                ),
                Text(
                  '${((currentStep / 8) * 100).round()}% مكتمل',
                  style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.bold, color: AppTheme.goldDark),
                ),
              ],
            ),
            const SizedBox(height: 6),
            ClipRRect(
              borderRadius: BorderRadius.circular(99),
              child: LinearProgressIndicator(
                value: (currentStep / 8).clamp(0.0, 1.0),
                minHeight: 7,
                backgroundColor: isDark ? AppTheme.darkSurfaceElevated : Colors.grey.shade200,
                valueColor: const AlwaysStoppedAnimation<Color>(AppTheme.primaryGreen),
              ),
            ),
            const SizedBox(height: 14),

            // شريط التقدم المرئي (Visual Pipeline)
            SizedBox(
              height: 62,
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                itemCount: AppConstants.admissionPipelineSteps.length,
                separatorBuilder: (ctx, i) => Container(
                  width: 24,
                  alignment: Alignment.center,
                  child: Divider(
                    color: (i + 1) < currentStep ? AppTheme.primaryGreen : Colors.grey.shade300,
                    thickness: 2.5,
                  ),
                ),
                itemBuilder: (ctx, i) {
                  final step = AppConstants.admissionPipelineSteps[i];
                  final stepNum = step['step'] as int;
                  final isDone = stepNum < currentStep;
                  final isCurrent = stepNum == currentStep;

                  Color circleBg = isDone
                      ? AppTheme.primaryGreen
                      : (isCurrent ? AppTheme.gold : (isDark ? AppTheme.darkSurfaceElevated : Colors.grey.shade200));
                  Color textColor = isDone || isCurrent ? Colors.white : Colors.grey;

                  return Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Container(
                          width: 32,
                          height: 32,
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            color: circleBg,
                            border: Border.all(
                              color: isCurrent ? AppTheme.goldDark : Colors.transparent,
                              width: 1.5,
                            ),
                          ),
                          child: Center(
                            child: isDone
                                ? const Icon(Icons.check, size: 18, color: Colors.white)
                                : Text(
                                    '$stepNum',
                                    style: GoogleFonts.cairo(
                                      fontSize: 13,
                                      fontWeight: FontWeight.bold,
                                      color: textColor,
                                    ),
                                  ),
                          ),
                        ),
                        const SizedBox(height: 4),
                        SizedBox(
                          width: 68,
                          child: Text(
                            step['title'],
                            textAlign: TextAlign.center,
                            style: GoogleFonts.cairo(
                              fontSize: 10,
                              fontWeight: isCurrent ? FontWeight.bold : FontWeight.w500,
                              color: isCurrent
                                  ? AppTheme.gold
                                  : (isDone ? AppTheme.primaryGreen : AppTheme.lightTextSecondary),
                            ),
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                      ],
                    );
                },
              ),
            ),
            const SizedBox(height: 14),

            // البطاقة التوجيهية للخطوة الحالية
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: isDark ? AppTheme.darkSurfaceElevated : const Color(0xFFF1F5F9),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(
                  color: isDark ? AppTheme.darkBorder : AppTheme.lightBorder,
                ),
              ),
              child: Row(
                children: [
                  const Icon(Icons.info_outline, color: AppTheme.primaryGreen, size: 22),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'المرحلة الحالية: ${AppConstants.admissionPipelineSteps[currentStep - 1]['title']}',
                          style: GoogleFonts.cairo(
                            fontSize: 12.5,
                            fontWeight: FontWeight.bold,
                            color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                          ),
                        ),
                        Text(
                          AppConstants.admissionPipelineSteps[currentStep - 1]['desc'],
                          style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary),
                        ),
                      ],
                    ),
                  ),
                  _buildStageActionButton(context, currentStep),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStageActionButton(BuildContext context, int step) {
    if (step == 4 || step == 5) {
      return ElevatedButton(
        style: ElevatedButton.styleFrom(
          backgroundColor: AppTheme.primaryGreen,
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
          minimumSize: Size.zero,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        ),
        onPressed: () => Navigator.push(
          context,
          MaterialPageRoute(builder: (_) => const MedicalSecurityScreen()),
        ),
        child: Text('عرض الفحص', style: GoogleFonts.cairo(fontSize: 11, color: Colors.white)),
      );
    } else if (step == 6) {
      return ElevatedButton(
        style: ElevatedButton.styleFrom(
          backgroundColor: AppTheme.goldDark,
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
          minimumSize: Size.zero,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        ),
        onPressed: () => Navigator.push(
          context,
          MaterialPageRoute(builder: (_) => const HafithaPaymentScreen()),
        ),
        child: Text('سداد الحافظة', style: GoogleFonts.cairo(fontSize: 11, color: Colors.white)),
      );
    } else if (step >= 7) {
      return ElevatedButton(
        style: ElevatedButton.styleFrom(
          backgroundColor: AppTheme.primaryGreen,
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
          minimumSize: Size.zero,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        ),
        onPressed: () => Navigator.push(
          context,
          MaterialPageRoute(builder: (_) => const DigitalHousingCardScreen()),
        ),
        child: Text('عرض البطاقة', style: GoogleFonts.cairo(fontSize: 11, color: Colors.white)),
      );
    }

    return ElevatedButton(
      style: ElevatedButton.styleFrom(
        backgroundColor: AppTheme.primaryGreen,
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        minimumSize: Size.zero,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
      ),
      onPressed: () => Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => const DocumentManagementScreen()),
      ),
      child: Text('الوثائق', style: GoogleFonts.cairo(fontSize: 11, color: Colors.white)),
    );
  }

  // 3. شبكة الخدمات
  Widget _buildServicesGrid(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final services = [
      {
        'title': 'تسكين مستجد',
        'subtitle': 'تقديم طلب جديد',
        'icon': Icons.person_add_alt_1,
        'color': AppTheme.primaryGreen,
        'screen': const FreshmenApplyScreen(),
      },
      {
        'title': 'تجديد تسكين',
        'subtitle': 'للطلاب القدامى',
        'icon': Icons.autorenew,
        'color': AppTheme.goldDark,
        'screen': const RenewalScreen(),
      },
      {
        'title': 'استضافة طرف ثالث',
        'subtitle': 'موافقة ثنائية للغرفة',
        'icon': Icons.group_add,
        'color': const Color(0xFF0284C7),
        'screen': const ThirdPartyHostScreen(),
      },
      {
        'title': 'بطاقة السكن الذكية',
        'subtitle': 'الهوية الرقمية و QR',
        'icon': Icons.badge,
        'color': const Color(0xFF7C3AED),
        'screen': const DigitalHousingCardScreen(),
      },
      {
        'title': 'إصدار حافظة وسداد',
        'subtitle': 'نظام سار المالي',
        'icon': Icons.receipt_long,
        'color': const Color(0xFF059669),
        'screen': const HafithaPaymentScreen(),
      },
      {
        'title': 'طلب إجازة',
        'subtitle': 'نهاية أسبوع وطوارئ',
        'icon': Icons.beach_access,
        'color': const Color(0xFFEA580C),
        'screen': const LeavesScreen(),
      },
      {
        'title': 'تصريح تأخير / بوابة',
        'subtitle': 'أذونات الدخول المتأخر',
        'icon': Icons.access_time_filled,
        'color': const Color(0xFFD97706),
        'screen': const PermitsScreen(),
      },
      {
        'title': 'نقل أو إخلاء طرف',
        'subtitle': 'تغيير غرفة أو تسليم عهد',
        'icon': Icons.swap_horiz,
        'color': const Color(0xFF475569),
        'screen': const TransferEvictionScreen(),
      },
      {
        'title': 'كشف الحضور والغياب',
        'subtitle': 'سجل الورديات اليومي',
        'icon': Icons.fact_check,
        'color': const Color(0xFF2563EB),
        'screen': const AttendanceScreen(),
      },
      {
        'title': 'العهد والمخالفات',
        'subtitle': 'أثاث الغرفة والغرامات',
        'icon': Icons.inventory_2,
        'color': const Color(0xFFDC2626),
        'screen': const FinesInventoryScreen(),
      },
      {
        'title': 'التظلمات والاعتراضات',
        'subtitle': 'قرارات شؤون الطلاب',
        'icon': Icons.gavel,
        'color': const Color(0xFFB91C1C),
        'screen': const AppealsScreen(),
      },
      {
        'title': 'الأغراض واستلام الغرفة',
        'subtitle': 'الأجهزة ومحضر الدخول',
        'icon': Icons.devices_other,
        'color': const Color(0xFF0F766E),
        'screen': const PersonalItemsCheckinScreen(),
      },
      {
        'title': 'الوثائق والإفادات الرسمية',
        'subtitle': 'شهادات سكنية وختم QR',
        'icon': Icons.verified_outlined,
        'color': const Color(0xFF854D0E),
        'screen': const OfficialCertificatesScreen(),
      },
      {
        'title': 'استدعاءات ولي الأمر',
        'subtitle': 'مواعيد وجلسات رسمية',
        'icon': Icons.family_restroom,
        'color': const Color(0xFF9333EA),
        'screen': const GuardianSummonsScreen(),
      },
      {
        'title': 'سجل ومسار الطلب',
        'subtitle': 'المسار التاريخي والإصدارات',
        'icon': Icons.history_edu,
        'color': const Color(0xFF0369A1),
        'screen': const ApplicationHistoryScreen(),
      },
      {
        'title': 'مركز الإشعارات',
        'subtitle': 'التنبيهات والتعاميم الحية',
        'icon': Icons.notifications_active_outlined,
        'color': const Color(0xFF15803D),
        'screen': const NotificationsScreen(),
      },
    ];


    final query = _serviceSearchQuery.trim();
    final filteredServices = query.isEmpty
        ? services
        : services.where((s) {
            final t = (s['title'] as String);
            final sub = (s['subtitle'] as String);
            return t.contains(query) || sub.contains(query);
          }).toList();
    final displayedServices = (query.isNotEmpty || _showAllServices)
        ? filteredServices
        : filteredServices.take(8).toList();

    return Column(
      children: [
        // القاعدة 2 و8: اختصار بحث وتصفية فورية للخدمات لتقليل زمن الوصول وعبء التذكر
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
          child: TextField(
            controller: _serviceSearchController,
            onChanged: (val) => setState(() => _serviceSearchQuery = val),
            style: GoogleFonts.cairo(fontSize: 13),
            decoration: InputDecoration(
              hintText: 'ابحث سريعاً عن خدمة (حافظة، إجازة، بطاقة، تظلم...)',
              hintStyle: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary),
              prefixIcon: const Icon(Icons.search, size: 20, color: AppTheme.primaryGreen),
              suffixIcon: _serviceSearchQuery.isNotEmpty
                  ? IconButton(
                      tooltip: 'مسح البحث',
                      icon: const Icon(Icons.clear, size: 18),
                      onPressed: () {
                        _serviceSearchController.clear();
                        setState(() => _serviceSearchQuery = '');
                      },
                    )
                  : null,
              contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              filled: true,
              fillColor: isDark ? AppTheme.darkSurfaceElevated : Colors.white,
            ),
          ),
        ),
        if (displayedServices.isEmpty)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 20),
            child: Text(
              'لا توجد خدمة مطابقة لـ "$_serviceSearchQuery"',
              style: GoogleFonts.cairo(fontSize: 13, color: AppTheme.lightTextSecondary),
            ),
          )
        else
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: LayoutBuilder(
            builder: (context, constraints) {
              final w = constraints.maxWidth;
              final cols = w >= 900 ? 4 : (w >= 580 ? 3 : (w < 300 ? 1 : 2));
              return GridView.builder(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: displayedServices.length,
                gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: cols,
                  mainAxisExtent: 114,
                  crossAxisSpacing: 12,
                  mainAxisSpacing: 12,
                ),
                itemBuilder: (ctx, i) {
              final s = displayedServices[i];
              final color = s['color'] as Color;

              return GlassCard(
                padding: const EdgeInsets.all(12),
                onTap: () => Navigator.push(
                  context,
                  MaterialPageRoute(builder: (_) => s['screen'] as Widget),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Container(
                          padding: const EdgeInsets.all(8),
                          decoration: BoxDecoration(
                            color: color.withValues(alpha: 0.12),
                            borderRadius: BorderRadius.circular(10),
                          ),
                          child: Icon(s['icon'] as IconData, color: color, size: 22),
                        ),
                        Icon(
                          Icons.arrow_forward_ios,
                          size: 13,
                          color: isDark ? Colors.white24 : Colors.black26,
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    Text(
                      s['title'] as String,
                      style: GoogleFonts.cairo(
                        fontSize: 13.5,
                        fontWeight: FontWeight.bold,
                        color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                      ),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                    Text(
                      s['subtitle'] as String,
                      style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ],
                ),
              );
                },
              );
            },
          ),
        ),
        const SizedBox(height: 8),
        Center(
          child: TextButton.icon(
            style: TextButton.styleFrom(
              foregroundColor: isDark ? AppTheme.gold : AppTheme.primaryGreen,
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
              backgroundColor: isDark ? AppTheme.darkSurfaceElevated : const Color(0xFFF1F5F9),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(20),
                side: BorderSide(
                  color: (isDark ? AppTheme.gold : AppTheme.primaryGreen).withValues(alpha: 0.3),
                ),
              ),
            ),
            icon: Icon(
              _showAllServices ? Icons.expand_less : Icons.expand_more,
              size: 20,
            ),
            label: Text(
              _showAllServices ? 'عرض أقل (8 خدمات أساسية)' : 'عرض كافة الخدمات (16 خدمة)',
              style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold),
            ),
            onPressed: () {
              setState(() {
                _showAllServices = !_showAllServices;
              });
            },
          ),
        ),
      ],
    );
  }

  // 4. قسم التعاميم والإعلانات المقروءة فعلياً من PostgreSQL
  Widget _buildAnnouncementsSection(BuildContext context, AppStateProvider state, bool isDark) {
    final items = state.announcements;
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'التعاميم والتنبيهات الرسمية',
                style: GoogleFonts.cairo(
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                  color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                ),
              ),
              Text(
                'شؤون الطلاب',
                style: GoogleFonts.cairo(
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  color: AppTheme.primaryGreen,
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          if (items.isEmpty)
            GlassCard(
              padding: const EdgeInsets.all(16),
              child: Center(
                child: Text(
                  'لا توجد تعاميم رسمية منشورة حالياً.',
                  style: GoogleFonts.cairo(fontSize: 12.5, color: AppTheme.lightTextSecondary),
                ),
              ),
            )
          else
            ListView.separated(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: items.length,
              separatorBuilder: (ctx, i) => const SizedBox(height: 10),
              itemBuilder: (ctx, i) {
                final a = items[i];
                final dateStr = (a['created_at'] ?? '').toString().split('T').first;
                return GlassCard(
                  padding: const EdgeInsets.all(14),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        padding: const EdgeInsets.all(8),
                        decoration: BoxDecoration(
                          color: AppTheme.gold.withValues(alpha: 0.12),
                          shape: BoxShape.circle,
                        ),
                        child: const Icon(Icons.campaign, color: AppTheme.goldDark, size: 20),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                  decoration: BoxDecoration(
                                    color: AppTheme.crimson.withValues(alpha: 0.1),
                                    borderRadius: BorderRadius.circular(4),
                                  ),
                                  child: Text(
                                    (a['priority_display'] ?? a['priority'] ?? 'عام').toString(),
                                    style: GoogleFonts.cairo(
                                      fontSize: 10,
                                      fontWeight: FontWeight.bold,
                                      color: AppTheme.crimson,
                                    ),
                                  ),
                                ),
                                Text(
                                  dateStr,
                                  style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary),
                                ),
                              ],
                            ),
                            const SizedBox(height: 4),
                            Text(
                              (a['title'] ?? '').toString(),
                              style: GoogleFonts.cairo(
                                fontSize: 13,
                                fontWeight: FontWeight.bold,
                                color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              (a['content'] ?? '').toString(),
                              style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                );
              },
            ),
        ],
      ),
    );
  }
}
