import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/formatters.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/providers/app_state_provider.dart';

class FinesInventoryScreen extends StatelessWidget {
  const FinesInventoryScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final custody = state.custodyList;
    final violations = state.violations;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('العهد والأثاث والغرامات السكنية'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppTheme.gold.withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.gold.withValues(alpha: 0.4)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.gavel, color: AppTheme.goldDark, size: 24),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      'تُسوى الغرامات السكنية إدارياً داخل إدارة السكن الجامعي ولا تعتمد تسويتها على تأكيد مالي من نظام سار (FR-VIA-09).',
                      style: GoogleFonts.cairo(fontSize: 12, color: isDark ? Colors.white70 : Colors.black87),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            Text('الأثاث والعهد المسلمة للطالب (${custody.length})', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            if (custody.isEmpty)
              GlassCard(
                padding: const EdgeInsets.all(18),
                child: Text(
                  'لا توجد عهد فردية مسجلة على إقامتك حالياً.',
                  style: GoogleFonts.cairo(fontSize: 12.5, color: AppTheme.lightTextSecondary),
                ),
              )
            else
              ListView.separated(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: custody.length,
                separatorBuilder: (ctx, i) => const SizedBox(height: 10),
                itemBuilder: (ctx, i) {
                  final c = custody[i];
                  return GlassCard(
                    padding: const EdgeInsets.all(14),
                    child: Row(
                      children: [
                        Container(
                          padding: const EdgeInsets.all(10),
                          decoration: BoxDecoration(
                            color: AppTheme.primaryGreen.withValues(alpha: 0.1),
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: const Icon(Icons.chair, color: AppTheme.primaryGreen, size: 22),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(c.itemName, style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold)),
                              Text('كود العهدة: ${c.itemCode}', style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
                              Text('الموقع: ${c.buildingSupervisor}', style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
                            ],
                          ),
                        ),
                        AppBadge(text: 'الحالة: ${c.condition}', color: AppTheme.success),
                      ],
                    ),
                  );
                },
              ),
            const SizedBox(height: 24),

            Text('سجل المخالفات والغرامات المسجلة (${violations.length})', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            if (violations.isEmpty)
              GlassCard(
                padding: const EdgeInsets.all(16),
                child: Row(
                  children: [
                    const Icon(Icons.verified_user, color: AppTheme.success, size: 30),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('السجل السلوكي خالٍ من المخالفات', style: GoogleFonts.cairo(fontSize: 14, fontWeight: FontWeight.bold, color: AppTheme.success)),
                          Text('لا توجد أي مخالفات أو غرامات مسجلة على ملفك السكني في قاعدة البيانات.', style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary)),
                        ],
                      ),
                    ),
                  ],
                ),
              )
            else
              ListView.separated(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: violations.length,
                separatorBuilder: (ctx, i) => const SizedBox(height: 10),
                itemBuilder: (ctx, i) {
                  final v = violations[i];
                  return GlassCard(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(
                              child: Text(v.violationType, style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold)),
                            ),
                            AppBadge(
                              text: v.settlementStatus,
                              color: v.settlementStatus.contains('مسواة') ? AppTheme.success : AppTheme.crimson,
                            ),
                          ],
                        ),
                        const SizedBox(height: 4),
                        Text(v.description, style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary)),
                        const SizedBox(height: 6),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              'الغرامة: ${Formatters.formatCurrency(v.fineAmount)}',
                              style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold, color: AppTheme.crimson),
                            ),
                            Text(
                              Formatters.formatDate(v.date),
                              style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary),
                            ),
                          ],
                        ),
                      ],
                    ),
                  );
                },
              ),
          ],
        ),
      ),
    );
  }
}
