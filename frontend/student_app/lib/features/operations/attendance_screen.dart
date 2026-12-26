import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/formatters.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/providers/app_state_provider.dart';

class AttendanceScreen extends StatelessWidget {
  const AttendanceScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final records = state.attendanceList;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('كشف وسجل الحضور والغياب'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // إحصائيات سريعة
            Row(
              children: [
                Expanded(
                  child: _buildStatCard('أيام الحضور', '24 يوم', AppTheme.success, Icons.check_circle_outline, isDark),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: _buildStatCard('إجازات مصرحة', '4 أيام', AppTheme.infoBlue, Icons.beach_access, isDark),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: _buildStatCard('غياب غير مصرح', '0 يوم', AppTheme.crimson, Icons.cancel_outlined, isDark),
                ),
              ],
            ),
            const SizedBox(height: 20),

            // تنبيه الربط التلقائي بالإجازات
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppTheme.primaryGreen.withOpacity(0.08),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.primaryGreen.withOpacity(0.3)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.info_outline, color: AppTheme.primaryGreen, size: 22),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'تُسجل حالة "في إجازة" آلياً دون احتساب غياب عند توافق اليوم مع إجازة معتمدة من مدير الفرع.',
                      style: GoogleFonts.cairo(fontSize: 11.5, color: isDark ? Colors.white70 : Colors.black87),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            Text('سجل كشوفات الورديات اليومية', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 12),
            ListView.separated(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: records.length,
              separatorBuilder: (ctx, i) => const SizedBox(height: 10),
              itemBuilder: (ctx, i) {
                final r = records[i];
                return GlassCard(
                  padding: const EdgeInsets.all(14),
                  child: Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(10),
                        decoration: BoxDecoration(
                          color: Formatters.getStatusColor(r.status).withOpacity(0.12),
                          shape: BoxShape.circle,
                        ),
                        child: Icon(
                          r.status == 'حاضر'
                              ? Icons.check
                              : (r.status == 'في إجازة معتمدة' ? Icons.beach_access : Icons.close),
                          color: Formatters.getStatusColor(r.status),
                          size: 20,
                        ),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Text(Formatters.formatDate(r.date), style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold)),
                                AppBadge(text: r.status),
                              ],
                            ),
                            const SizedBox(height: 4),
                            Text('${r.shift} • المشرف: ${r.supervisorName}', style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary)),
                            if (r.notes != null)
                              Text(r.notes!, style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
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
      ),
    );
  }

  Widget _buildStatCard(String title, String count, Color color, IconData icon, bool isDark) {
    return GlassCard(
      padding: const EdgeInsets.all(12),
      child: Column(
        children: [
          Icon(icon, color: color, size: 24),
          const SizedBox(height: 6),
          Text(count, style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold, color: color)),
          Text(title, style: GoogleFonts.cairo(fontSize: 10.5, color: AppTheme.lightTextSecondary)),
        ],
      ),
    );
  }
}
