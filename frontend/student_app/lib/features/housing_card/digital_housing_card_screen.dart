import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import 'package:qr_flutter/qr_flutter.dart';
import '../../core/theme/app_theme.dart';
import '../../core/constants/app_constants.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/models/housing_card_model.dart';
import '../../data/providers/app_state_provider.dart';

/// كلاس مساعد لإدارة ثيمات البطاقة الذكية وألوانها وتنسيقها البصري
class CardThemeData {
  final String code;
  final String name;
  final String tag;
  final List<Color> gradientColors;
  final Color accentColor;
  final Color chipColor;
  final Color badgeBg;
  final Color badgeTextColor;

  const CardThemeData({
    required this.code,
    required this.name,
    required this.tag,
    required this.gradientColors,
    required this.accentColor,
    required this.chipColor,
    required this.badgeBg,
    required this.badgeTextColor,
  });

  static const Map<String, CardThemeData> allThemes = {
    'CLASSIC_GREEN': CardThemeData(
      code: 'CLASSIC_GREEN',
      name: 'الأخضر والذهبي الكلاسيكي',
      tag: 'هوية جامعة صنعاء',
      gradientColors: [Color(0xFF063822), Color(0xFF0D5C3A), Color(0xFF1E8252)],
      accentColor: AppTheme.gold,
      chipColor: Color(0xFFFFD700),
      badgeBg: AppTheme.gold,
      badgeTextColor: Colors.black,
    ),
    'ROYAL_NAVY': CardThemeData(
      code: 'ROYAL_NAVY',
      name: 'الأزرق الملكي الأكاديمي',
      tag: 'أزرق ملكي',
      gradientColors: [Color(0xFF0A192F), Color(0xFF1E3A8A), Color(0xFF2563EB)],
      accentColor: Color(0xFF60A5FA),
      chipColor: Color(0xFF93C5FD),
      badgeBg: Color(0xFF60A5FA),
      badgeTextColor: Color(0xFF0F172A),
    ),
    'EMERALD_LUXURY': CardThemeData(
      code: 'EMERALD_LUXURY',
      name: 'الزمردي الإمبراطوري الفاخر',
      tag: 'زمردي فاخر',
      gradientColors: [Color(0xFF022C22), Color(0xFF065F46), Color(0xFF059669)],
      accentColor: Color(0xFF34D399),
      chipColor: Color(0xFFFDE68A),
      badgeBg: Color(0xFF34D399),
      badgeTextColor: Color(0xFF022C22),
    ),
    'GOLD_PRESIDENTIAL': CardThemeData(
      code: 'GOLD_PRESIDENTIAL',
      name: 'الذهبي الرئاسي المميز',
      tag: 'رئاسي ذهبي',
      gradientColors: [Color(0xFF451A03), Color(0xFF78350F), Color(0xFFB45309), Color(0xFFD97706)],
      accentColor: Color(0xFFFEF08A),
      chipColor: Color(0xFFFDE047),
      badgeBg: Color(0xFFFDE047),
      badgeTextColor: Color(0xFF451A03),
    ),
    'DARK_PLATINUM': CardThemeData(
      code: 'DARK_PLATINUM',
      name: 'البلاتيني الداكن الحديث',
      tag: 'بلاتيني داكن',
      gradientColors: [Color(0xFF111827), Color(0xFF1F2937), Color(0xFF374151)],
      accentColor: Color(0xFFE5E7EB),
      chipColor: Color(0xFFD1D5DB),
      badgeBg: Color(0xFFE5E7EB),
      badgeTextColor: Color(0xFF111827),
    ),
    'BURGUNDY_RUBY': CardThemeData(
      code: 'BURGUNDY_RUBY',
      name: 'العنابي الياقوتي الماسي',
      tag: 'عنابي ياقوتي',
      gradientColors: [Color(0xFF450A0A), Color(0xFF7F1D1D), Color(0xFF991B1B)],
      accentColor: Color(0xFFFCA5A5),
      chipColor: Color(0xFFFDE68A),
      badgeBg: Color(0xFFFCA5A5),
      badgeTextColor: Color(0xFF450A0A),
    ),
  };

  static CardThemeData get(String? code) {
    if (code == null) return allThemes['CLASSIC_GREEN']!;
    if (allThemes.containsKey(code)) return allThemes[code]!;

    if (code.startsWith('CUSTOM')) {
      return const CardThemeData(
        code: 'CUSTOM',
        name: 'ثيم مخصص مستورد',
        tag: 'مستورد',
        gradientColors: [Color(0xFF1E1B4B), Color(0xFF312E81), Color(0xFF4338CA)],
        accentColor: Color(0xFFFDE047),
        chipColor: Color(0xFFFFD700),
        badgeBg: Color(0xFFFDE047),
        badgeTextColor: Colors.black,
      );
    }
    return allThemes['CLASSIC_GREEN']!;
  }
}

class DigitalHousingCardScreen extends StatefulWidget {
  const DigitalHousingCardScreen({super.key});

  @override
  State<DigitalHousingCardScreen> createState() => _DigitalHousingCardScreenState();
}

class _DigitalHousingCardScreenState extends State<DigitalHousingCardScreen> {
  bool _showBack = false;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final card = state.housingCard;
    final student = state.currentStudent;
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final themeData = CardThemeData.get(card.cardTheme);

    return Scaffold(
      appBar: AppBar(
        title: const Text('بطاقة السكن الجامعي الرسمية'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          children: [
            // بوابة التفعيل الرسمي للبطاقة الرقمية (FR-FUT-03 / C-08)
            if (!state.digitalCardEnabled)
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(14),
                margin: const EdgeInsets.only(bottom: 16),
                decoration: BoxDecoration(
                  color: AppTheme.gold.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: AppTheme.gold),
                ),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Icon(Icons.verified_user_outlined, color: AppTheme.primaryGreenDark, size: 22),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        'تنويه رسمي (FR-FUT-03): البطاقة المعتمدة حالياً للدخول والتحقق هي البطاقة الورقية الصادرة من وحدة نظم المعلومات، وتُعرض هذه النسخة للمعاينة الإرشادية فقط لحين تفعيل البطاقة الرقمية رسمياً من إدارة السكن.',
                        style: GoogleFonts.cairo(
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                          color: isDark ? Colors.white : AppTheme.primaryGreenDark,
                        ),
                      ),
                    ),
                  ],
                ),
              ),

            // شريط توضيح الثيم المعتمد من وحدة نظم المعلومات
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              margin: const EdgeInsets.only(bottom: 14),
              decoration: BoxDecoration(
                color: isDark ? AppTheme.darkSurface : Colors.white,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: themeData.accentColor.withValues(alpha: 0.5)),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withValues(alpha: 0.04),
                    blurRadius: 10,
                    offset: const Offset(0, 4),
                  ),
                ],
              ),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Row(
                    children: [
                      Icon(Icons.palette_outlined, size: 18, color: themeData.accentColor),
                      const SizedBox(width: 8),
                      Text(
                        'ثيم البطاقة المعتمد من نظم المعلومات:',
                        style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.w600),
                      ),
                    ],
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
                    decoration: BoxDecoration(
                      color: themeData.badgeBg.withValues(alpha: 0.2),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: themeData.accentColor),
                    ),
                    child: Text(
                      themeData.name,
                      style: GoogleFonts.cairo(
                        fontSize: 11,
                        fontWeight: FontWeight.bold,
                        color: isDark ? themeData.accentColor : themeData.badgeTextColor,
                      ),
                    ),
                  ),
                ],
              ),
            ),

            // بطاقة السكن ثلاثية الأبعاد التفاعلية بالثيم المختار وشعار خافت وصورة مكبرة
            GestureDetector(
              onTap: () => setState(() => _showBack = !_showBack),
              child: AnimatedSwitcher(
                duration: const Duration(milliseconds: 500),
                transitionBuilder: (child, animation) {
                  return ScaleTransition(scale: animation, child: child);
                },
                child: _showBack
                    ? _buildCardBack(card, themeData, isDark)
                    : _buildCardFront(card, student, themeData, isDark),
              ),
            ),
            const SizedBox(height: 12),

            // إرشاد النقر للقلب
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Icon(Icons.touch_app, size: 16, color: themeData.accentColor),
                const SizedBox(width: 6),
                Text(
                  'انقر على البطاقة لقلبها وعرض الـ QR والباركود وتوقيع المدير',
                  style: GoogleFonts.cairo(
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                    color: isDark ? AppTheme.goldLight : AppTheme.goldDark,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 18),

            // تنبيه أن ثيم البطاقة يُدار مركزياً من وحدة نظم المعلومات (FR-HOU-15)
            const SizedBox(height: 6),

            // تفاصيل وبيانات البطاقة الأكاديمية والرسمية الشاملة
            GlassCard(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        'بيانات الإقامة والاعتماد الرسمي',
                        style: GoogleFonts.cairo(fontSize: 14, fontWeight: FontWeight.bold),
                      ),
                      AppBadge(text: card.cardStatus, isFilled: true),
                    ],
                  ),
                  const Divider(height: 20),
                  _buildDetailItem(Icons.school, 'الكلية:', card.college),
                  _buildDetailItem(Icons.psychology, 'التخصص:', card.major),
                  _buildDetailItem(Icons.grade, 'المستوى:', card.level.replaceAll('المستوى ', '').replaceAll('المستوى', '')),
                  _buildDetailItem(Icons.tag, 'رقم التسكين:', card.housingNumber),
                  _buildDetailItem(Icons.apartment, 'المبنى والمجمع:', '${card.buildingName} - ${card.branchName}'),
                  _buildDetailItem(Icons.meeting_room, 'رقم الغرفة والسرير:', 'غرفة (${card.roomNumber}) - السرير (${card.bedNumber})'),
                  _buildDetailItem(Icons.qr_code_scanner, 'الباركود الأمني للطالب:', card.barcode),
                  _buildDetailItem(Icons.calendar_month, 'تاريخ الإصدار:', '${card.hijriIssueDate} (الموافق: ${card.gregorianIssueDate})'),
                  _buildDetailItem(Icons.draw, 'منطقة توقيع المدير:', 'مدير عام الإسكان الجامعي (${card.directorName})'),
                  _buildDetailItem(Icons.verified, 'جهة الاعتماد والتسليم:', 'وحدة نظم المعلومات - الإدارة العامة للإسكان'),
                ],
              ),
            ),
            const SizedBox(height: 20),

            // أزرار الإجراءات على البطاقة
            Row(
              children: [
                Expanded(
                  child: CustomButton(
                    text: 'مزامنة البطاقة',
                    icon: Icons.sync,
                    isOutlined: true,
                    onPressed: () async {
                      await state.syncFromServer();
                      if (context.mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(
                          SnackBar(
                            content: Text('تمت مزامنة بيانات البطاقة والثيم المركزي مع خادم الجامعة.', style: GoogleFonts.cairo()),
                            backgroundColor: AppTheme.primaryGreen,
                          ),
                        );
                      }
                    },
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: CustomButton(
                    text: 'إبلاغ عن فقدان',
                    icon: Icons.credit_card_off,
                    backgroundColor: AppTheme.crimson,
                    onPressed: () {
                      _showLostCardDialog(context);
                    },
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  // ================= الوجه الأمامي للبطاقة الذكية =================
  Widget _buildCardFront(HousingCardModel card, dynamic student, CardThemeData themeData, bool isDark) {
    return Container(
      key: const ValueKey('FrontCard'),
      width: double.infinity,
      height: 260,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: themeData.gradientColors,
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: themeData.accentColor, width: 1.8),
        boxShadow: [
          BoxShadow(
            color: themeData.accentColor.withValues(alpha: 0.25),
            blurRadius: 20,
            offset: const Offset(0, 8),
          ),
        ],
      ),
      child: Stack(
        children: [
          // شعار جامعة صنعاء الخافت في وسط خلفية البطاقة (Watermark)
          Positioned.fill(
            child: Center(
              child: Opacity(
                opacity: 0.14,
                child: Image.asset(AppConstants.universityLogo, width: 160, height: 160, fit: BoxFit.contain),
              ),
            ),
          ),

          // شريط الهولوجرام الأمني العمودي
          Positioned(
            left: 18,
            top: 0,
            bottom: 0,
            width: 12,
            child: Container(
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  colors: [
                    Colors.white.withValues(alpha: 0.35),
                    Colors.white.withValues(alpha: 0.08),
                    Colors.white.withValues(alpha: 0.4),
                  ],
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                ),
              ),
            ),
          ),

          // المحتوى الأساسي للوجه الأمامي
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              // ترويسة البطاقة
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Row(
                    children: [
                      Container(
                        width: 36,
                        height: 36,
                        padding: const EdgeInsets.all(3),
                        decoration: const BoxDecoration(shape: BoxShape.circle, color: Colors.white),
                        child: Image.asset(AppConstants.universityLogo, fit: BoxFit.contain),
                      ),
                      const SizedBox(width: 8),
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            AppConstants.universityName,
                            style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold, color: Colors.white),
                          ),
                          Text(
                            'نيابة شؤون الطلاب - الإسكان الجامعي',
                            style: GoogleFonts.cairo(fontSize: 9.5, color: themeData.accentColor, fontWeight: FontWeight.w600),
                          ),
                        ],
                      ),
                    ],
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                    decoration: BoxDecoration(
                      color: themeData.badgeBg,
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      card.academicYear,
                      style: GoogleFonts.cairo(fontSize: 9.5, fontWeight: FontWeight.bold, color: themeData.badgeTextColor),
                    ),
                  ),
                ],
              ),

              // بيانات الطالب وصورته المكبرة والحقول الأكاديمية
              Row(
                crossAxisAlignment: CrossAxisAlignment.center,
                children: [
                  // صورة الطالب المكبرة
                  Container(
                    width: 76,
                    height: 92,
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(12),
                      color: Colors.white,
                      border: Border.all(color: themeData.accentColor, width: 1.8),
                      boxShadow: [
                        BoxShadow(
                          color: Colors.black.withValues(alpha: 0.2),
                          blurRadius: 8,
                          offset: const Offset(0, 3),
                        ),
                      ],
                    ),
                    child: Icon(
                      student.isFemale ? Icons.female : Icons.person,
                      size: 52,
                      color: themeData.gradientColors[1],
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          student.fullName,
                          style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold, color: Colors.white),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              'الرقم الجامعي: ${student.universityId}',
                              style: GoogleFonts.cairo(fontSize: 10.5, color: themeData.accentColor, fontWeight: FontWeight.bold),
                            ),
                            Text(
                              'رقم التسكين: ${card.housingNumber}',
                              style: GoogleFonts.cairo(fontSize: 10, color: Colors.white, fontWeight: FontWeight.bold),
                            ),
                          ],
                        ),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(
                              child: Text(
                                'الكلية: ${card.college}',
                                style: GoogleFonts.cairo(fontSize: 9.5, color: Colors.white),
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                            const SizedBox(width: 4),
                            Expanded(
                              child: Text(
                                'التخصص: ${card.major}',
                                style: GoogleFonts.cairo(fontSize: 9.5, color: Colors.white70),
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                          ],
                        ),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              'المستوى: ${card.level.replaceAll("المستوى ", "").replaceAll("المستوى", "")}',
                              style: GoogleFonts.cairo(fontSize: 9.5, color: themeData.accentColor, fontWeight: FontWeight.bold),
                            ),
                            Text(
                              'العام السكني: ${card.academicYear}',
                              style: GoogleFonts.cairo(fontSize: 9.5, color: Colors.white70),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                  // شريحة البطاقة الذكية (Smart Chip)
                  if (themeData.chipColor != Colors.transparent)
                    Container(
                      width: 28,
                      height: 22,
                      margin: const EdgeInsets.only(right: 4),
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(4),
                        gradient: LinearGradient(
                          colors: [themeData.chipColor, themeData.chipColor.withValues(alpha: 0.6)],
                        ),
                        border: Border.all(color: Colors.black.withValues(alpha: 0.2)),
                      ),
                    ),
                ],
              ),

              // شريط الموقع السكني والتسكين
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                decoration: BoxDecoration(
                  color: Colors.black.withValues(alpha: 0.4),
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: themeData.accentColor.withValues(alpha: 0.4)),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text('المبنى: ${card.buildingName}', style: GoogleFonts.cairo(fontSize: 10.5, color: Colors.white)),
                    Text('الغرفة: ${card.roomNumber}', style: GoogleFonts.cairo(fontSize: 10.5, fontWeight: FontWeight.bold, color: themeData.accentColor)),
                    Text('السرير: (${card.bedNumber})', style: GoogleFonts.cairo(fontSize: 10.5, fontWeight: FontWeight.bold, color: Colors.white)),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  // ================= الوجه الخلفي للبطاقة (مع الباركود والـ QR وتوقيع المدير) =================
  Widget _buildCardBack(HousingCardModel card, CardThemeData themeData, bool isDark) {
    return Container(
      key: const ValueKey('BackCard'),
      width: double.infinity,
      height: 260,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            themeData.gradientColors[0],
            themeData.gradientColors.length > 1 ? themeData.gradientColors[1] : themeData.gradientColors[0],
          ],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: themeData.accentColor, width: 1.8),
        boxShadow: [
          BoxShadow(
            color: themeData.accentColor.withValues(alpha: 0.25),
            blurRadius: 20,
            offset: const Offset(0, 8),
          ),
        ],
      ),
      child: Stack(
        children: [
          // شعار خافت في الخلفية
          Positioned.fill(
            child: Center(
              child: Opacity(
                opacity: 0.14,
                child: Image.asset(AppConstants.universityLogo, width: 160, height: 160, fit: BoxFit.contain),
              ),
            ),
          ),

          // المحتوى
          Column(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              // شريط التواريخ العلوية
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    'تاريخ الإصدار: ${card.hijriIssueDate}',
                    style: GoogleFonts.cairo(fontSize: 10, color: themeData.accentColor, fontWeight: FontWeight.bold),
                  ),
                  Text(
                    'الموافق: ${card.gregorianIssueDate}',
                    style: GoogleFonts.cairo(fontSize: 10, color: Colors.white),
                  ),
                ],
              ),
              const Divider(height: 8, color: Colors.white24),

              // محتوى الـ QR Code والتعليمات
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(6),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: QrImageView(
                      data: card.qrCodePayload,
                      version: QrVersions.auto,
                      size: 78.0,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'تعليمات الاستخدام والانضباط:',
                          style: GoogleFonts.cairo(fontSize: 10.5, fontWeight: FontWeight.bold, color: themeData.accentColor),
                        ),
                        Text(
                          '1. تُبرز البطاقة عند البوابات والمطعم والمكتبة.\n2. البطاقة شخصية ولا يجوز إعارتها.\n3. عند الفقدان يُرجى الإبلاغ فوراً لإلغائها.',
                          style: GoogleFonts.cairo(fontSize: 9, color: Colors.white.withValues(alpha: 0.9), height: 1.35),
                        ),
                      ],
                    ),
                  ),
                ],
              ),

              // شريط الباركود الأمني المخصص + منطقة توقيع مدير عام الإسكان
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  // شريط الباركود الخاص بالطالب داخل البطاقة
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(6),
                      boxShadow: [
                        BoxShadow(color: Colors.black.withValues(alpha: 0.2), blurRadius: 4),
                      ],
                    ),
                    child: Column(
                      children: [
                        Row(
                          mainAxisSize: MainAxisSize.min,
                          children: List.generate(24, (i) => Container(
                            width: (i % 3 == 0) ? 2.5 : ((i % 2 == 0) ? 1.2 : 1.8),
                            height: 14,
                            margin: const EdgeInsets.symmetric(horizontal: 0.8),
                            color: Colors.black,
                          )),
                        ),
                        const SizedBox(height: 1),
                        Text(
                          card.barcode,
                          style: GoogleFonts.sourceCodePro(
                            fontSize: 8.5,
                            fontWeight: FontWeight.bold,
                            color: Colors.black,
                            letterSpacing: 1.1,
                          ),
                        ),
                      ],
                    ),
                  ),

                  // منطقة توقيع مدير عام الإسكان الجامعي
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.center,
                    children: [
                      Text(
                        'توقيع مدير عام الإسكان الجامعي',
                        style: GoogleFonts.cairo(fontSize: 8.5, color: Colors.white70),
                      ),
                      Text(
                        'Dr. M. Al-Shameeri',
                        style: GoogleFonts.caveat(
                          fontSize: 13,
                          fontWeight: FontWeight.bold,
                          color: themeData.accentColor,
                        ),
                      ),
                      Text(
                        card.directorName,
                        style: GoogleFonts.cairo(fontSize: 8.5, fontWeight: FontWeight.bold, color: Colors.white),
                      ),
                    ],
                  ),
                ],
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildDetailItem(IconData icon, String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3.5),
      child: Row(
        children: [
          Icon(icon, size: 17, color: AppTheme.primaryGreen),
          const SizedBox(width: 8),
          Text(label, style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary)),
          const SizedBox(width: 8),
          Expanded(
            child: Text(value, style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
    );
  }

  void _showLostCardDialog(BuildContext context) {
    final reasonCtrl = TextEditingController(text: 'فقدان البطاقة السكنية وطلب إصدار بدل فاقد');
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        title: Text('إبلاغ وحدة نظم المعلومات عن فقدان/تلف البطاقة', style: GoogleFonts.cairo(fontWeight: FontWeight.bold, fontSize: 15)),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              'سيتم تسجيل بلاغ رسمي لدى وحدة نظم المعلومات لإلغاء البطاقة السابقة وإصدار بطاقة ورقية بديلة (FR-HOU-16).',
              style: GoogleFonts.cairo(fontSize: 12.5),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: reasonCtrl,
              decoration: const InputDecoration(labelText: 'سبب البلاغ'),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: Text('إلغاء', style: GoogleFonts.cairo())),
          ElevatedButton(
            style: ElevatedButton.styleFrom(backgroundColor: AppTheme.crimson),
            onPressed: () async {
              try {
                await context.read<AppStateProvider>().reportCardLossToServer(reasonCtrl.text.trim());
                if (ctx.mounted) Navigator.pop(ctx);
                if (context.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(
                      content: Text('تم إرسال البلاغ رسمياً لوحدة نظم المعلومات.', style: GoogleFonts.cairo()),
                      backgroundColor: AppTheme.success,
                    ),
                  );
                }
              } catch (e) {
                if (ctx.mounted) Navigator.pop(ctx);
                if (context.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(
                      content: Text(e.toString().replaceFirst('Exception: ', ''), style: GoogleFonts.cairo()),
                      backgroundColor: AppTheme.crimson,
                    ),
                  );
                }
              }
            },
            child: Text('إرسال البلاغ', style: GoogleFonts.cairo(color: Colors.white)),
          ),
        ],
      ),
    );
  }
}
