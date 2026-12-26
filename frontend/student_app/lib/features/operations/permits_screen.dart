import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import 'package:qr_flutter/qr_flutter.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/formatters.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/providers/app_state_provider.dart';

class PermitsScreen extends StatefulWidget {
  const PermitsScreen({super.key});

  @override
  State<PermitsScreen> createState() => _PermitsScreenState();
}

class _PermitsScreenState extends State<PermitsScreen> {
  final _reasonController = TextEditingController();
  final _timeController = TextEditingController(text: '11:00 م');

  @override
  void dispose() {
    _reasonController.dispose();
    _timeController.dispose();
    super.dispose();
  }

  void _showNewPermitModal(BuildContext context) {
    bool submitting = false;
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModalState) {
          final isDark = Theme.of(context).brightness == Brightness.dark;
          return Container(
            padding: EdgeInsets.only(
              top: 20,
              left: 20,
              right: 20,
              bottom: MediaQuery.of(context).viewInsets.bottom + 20,
            ),
            decoration: BoxDecoration(
              color: isDark ? AppTheme.darkSurface : Colors.white,
              borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
            ),
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Center(child: Container(width: 40, height: 4, decoration: BoxDecoration(color: Colors.grey.shade400, borderRadius: BorderRadius.circular(2)))),
                  const SizedBox(height: 16),
                  Text('طلب تصريح تأخير / إذن بوابة مؤقت', style: GoogleFonts.cairo(fontSize: 17, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 4),
                  Text(
                    'يُرفع الطلب لمراجعة مشرف المبنى واعتماد مدير الفرع؛ ويُفعّل رمز البوابة QR فور الاعتماد الرسمي (FR-OPS-10 / C-03).',
                    style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary),
                  ),
                  const SizedBox(height: 16),
                  CustomTextField(
                    label: 'الوقت المتوقع للوصول *',
                    controller: _timeController,
                    prefixIcon: Icons.access_time,
                  ),
                  const SizedBox(height: 12),
                  CustomTextField(
                    label: 'سبب التأخر *',
                    hint: 'معمل كلية، مناقشة مشروع، مراجعة مستشفى...',
                    controller: _reasonController,
                    prefixIcon: Icons.edit_note,
                  ),
                  const SizedBox(height: 20),
                  CustomButton(
                    text: 'إرسال طلب التصريح للاعتماد',
                    icon: Icons.send,
                    isLoading: submitting,
                    onPressed: () async {
                      setModalState(() => submitting = true);
                      try {
                        await context.read<AppStateProvider>().submitLatePermitToServer(
                              permitDate: DateTime.now(),
                              expectedReturnTime: _timeController.text.trim(),
                              reason: _reasonController.text.trim().isEmpty
                                  ? 'التزام أكاديمي جامعي'
                                  : _reasonController.text.trim(),
                            );
                        _reasonController.clear();
                        if (ctx.mounted) Navigator.pop(ctx);
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(
                              content: Text('تم إرسال طلب تصريح التأخير وبانتظار اعتماد مدير الفرع.', style: GoogleFonts.cairo()),
                              backgroundColor: AppTheme.success,
                            ),
                          );
                        }
                      } catch (e) {
                        setModalState(() => submitting = false);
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
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final permits = state.permits;

    return Scaffold(
      appBar: AppBar(
        title: const Text('تصاريح التأخير وأذونات البوابة'),
      ),
      floatingActionButton: FloatingActionButton.extended(
        backgroundColor: AppTheme.goldDark,
        foregroundColor: Colors.white,
        icon: const Icon(Icons.add),
        label: Text('طلب تصريح تأخير', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
        onPressed: () => _showNewPermitModal(context),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('التصاريح السارية والسابقة (${permits.length})', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 12),
            if (permits.isEmpty)
              GlassCard(
                padding: const EdgeInsets.all(28),
                child: Center(
                  child: Text('لا توجد تصاريح دخول متأخر مسجلة حالياً.', style: GoogleFonts.cairo(fontSize: 13, color: AppTheme.lightTextSecondary)),
                ),
              )
            else
              ListView.separated(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: permits.length,
                separatorBuilder: (ctx, i) => const SizedBox(height: 12),
                itemBuilder: (ctx, i) {
                  final p = permits[i];
                  final hasValidQr = p.qrCode != null && p.qrCode!.isNotEmpty;
                  return GlassCard(
                    padding: const EdgeInsets.all(16),
                    child: Row(
                      children: [
                        if (hasValidQr)
                          Container(
                            width: 65,
                            height: 65,
                            padding: const EdgeInsets.all(4),
                            decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(8)),
                            child: QrImageView(data: p.qrCode!, size: 55),
                          )
                        else
                          Container(
                            width: 56,
                            height: 56,
                            decoration: BoxDecoration(
                              color: AppTheme.warning.withValues(alpha: 0.12),
                              borderRadius: BorderRadius.circular(10),
                            ),
                            child: const Icon(Icons.hourglass_top, color: AppTheme.warning),
                          ),
                        const SizedBox(width: 14),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Expanded(
                                    child: Text('موعد العودة: ${p.expectedTime}', style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold)),
                                  ),
                                  AppBadge(text: p.status),
                                ],
                              ),
                              const SizedBox(height: 4),
                              Text('التاريخ: ${Formatters.formatDate(p.expectedDate)}', style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary)),
                              Text('السبب: ${p.reason}', style: GoogleFonts.cairo(fontSize: 12)),
                              if (!hasValidQr)
                                Text(
                                  'يُفعّل رمز QR للبوابة تلقائياً بعد اعتماد مدير الفرع.',
                                  style: GoogleFonts.cairo(fontSize: 10.5, color: AppTheme.warning, fontWeight: FontWeight.w600),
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
      ),
    );
  }
}
