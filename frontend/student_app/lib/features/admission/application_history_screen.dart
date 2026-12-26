import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/formatters.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/providers/app_state_provider.dart';

class ApplicationHistoryScreen extends StatelessWidget {
  const ApplicationHistoryScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final app = state.application;
    final history = state.statusHistory;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('سجل تتبع الطلب وتاريخ الحالات'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // بطاقة ملخص الطلب الحالي
            GlassCard(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Row(
                        children: [
                          const Icon(Icons.assignment, color: AppTheme.primaryGreen, size: 22),
                          const SizedBox(width: 8),
                          Text(app.id, style: GoogleFonts.cairo(fontSize: 14, fontWeight: FontWeight.bold)),
                        ],
                      ),
                      AppBadge(text: app.status),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text('نوع الطلب: ${app.applicationType} • العام الجامعي: ${app.academicYear}', style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary)),
                  Text('تاريخ الإنشاء الأولي: ${Formatters.formatDate(app.submissionDate)}', style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary)),
                  Text('درجة المفاضلة المعتمدة: ${app.score} نقطة', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen)),
                ],
              ),
            ),
            const SizedBox(height: 20),

            // لافتة توجيهية عن عدم الحذف الصلب وتوثيق التاريخ
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppTheme.primaryGreen.withOpacity(0.08),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.primaryGreen.withOpacity(0.3)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.history_toggle_off, color: AppTheme.primaryGreen, size: 24),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'سجل التدقيق والتتبع التاريخي للطلب (FR-APP-09/10)',
                          style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold, color: AppTheme.primaryGreen),
                        ),
                        Text(
                          'يوثق النظام كل انتقال للحالة ومراجعة للوثائق وقرارات الفحص الطبي والأمني والسداد مع الفاعل والوقت والسبب لضمان الشفافية وقابلية التدقيق.',
                          style: GoogleFonts.cairo(fontSize: 11.5, color: isDark ? Colors.white70 : Colors.black87),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),

            Text('المسار الزمني التفصيلي لانتقالات الحالة:', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 14),

            // خط زمني عمودي تفاعلي
            ListView.builder(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: history.length,
              itemBuilder: (ctx, index) {
                final h = history[index];
                final isLatest = index == 0;

                return Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // الدائرة والخط العمودي
                    Column(
                      children: [
                        Container(
                          width: 28,
                          height: 28,
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            color: isLatest ? AppTheme.primaryGreen : Colors.grey.shade300,
                            border: Border.all(
                              color: isLatest ? AppTheme.gold : Colors.grey.shade400,
                              width: isLatest ? 2 : 1,
                            ),
                          ),
                          child: Center(
                            child: Icon(
                              isLatest ? Icons.check : Icons.circle,
                              size: isLatest ? 16 : 8,
                              color: isLatest ? Colors.white : Colors.grey.shade600,
                            ),
                          ),
                        ),
                        if (index < history.length - 1)
                          Container(
                            width: 2.5,
                            height: 110,
                            color: isLatest ? AppTheme.primaryGreen.withOpacity(0.5) : Colors.grey.shade300,
                          ),
                      ],
                    ),
                    const SizedBox(width: 14),

                    // محتوى البطاقة
                    Expanded(
                      child: Container(
                        margin: const EdgeInsets.only(bottom: 16),
                        child: GlassCard(
                          padding: const EdgeInsets.all(14),
                          border: isLatest
                              ? Border.all(color: AppTheme.primaryGreen.withOpacity(0.5), width: 1.2)
                              : null,
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Text(
                                    h.stage,
                                    style: GoogleFonts.cairo(
                                      fontSize: 13,
                                      fontWeight: FontWeight.bold,
                                      color: isLatest ? AppTheme.primaryGreen : (isDark ? AppTheme.goldLight : AppTheme.goldDark),
                                    ),
                                  ),
                                  Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1.5),
                                    decoration: BoxDecoration(
                                      color: isLatest ? AppTheme.success.withOpacity(0.12) : Colors.grey.withOpacity(0.15),
                                      borderRadius: BorderRadius.circular(4),
                                    ),
                                    child: Text(
                                      'إصدار v${h.revisionNumber}',
                                      style: GoogleFonts.cairo(fontSize: 10, fontWeight: FontWeight.bold, color: isLatest ? AppTheme.success : Colors.grey.shade700),
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 6),
                              Row(
                                children: [
                                  Expanded(
                                    child: Text(
                                      'من: "${h.fromStatus}" ← إلى: "${h.toStatus}"',
                                      style: GoogleFonts.cairo(fontSize: 11.5, fontWeight: FontWeight.w600),
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 6),
                              Container(
                                padding: const EdgeInsets.all(8),
                                decoration: BoxDecoration(
                                  color: isDark ? Colors.black26 : const Color(0xFFF8FAFC),
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: Text(
                                  h.reason,
                                  style: GoogleFonts.cairo(fontSize: 11.5, color: isDark ? Colors.white70 : Colors.black87),
                                ),
                              ),
                              const SizedBox(height: 8),
                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Row(
                                    children: [
                                      const Icon(Icons.person_pin, size: 14, color: AppTheme.primaryGreen),
                                      const SizedBox(width: 4),
                                      Text(
                                        h.changedBy,
                                        style: GoogleFonts.cairo(fontSize: 10.5, color: AppTheme.lightTextSecondary),
                                      ),
                                    ],
                                  ),
                                  Text(
                                    Formatters.formatDate(h.changedAt),
                                    style: GoogleFonts.cairo(fontSize: 10.5, color: AppTheme.lightTextSecondary),
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ],
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}
