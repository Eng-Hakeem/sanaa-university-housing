import 'dart:convert';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/formatters.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/glass_card.dart';
import '../../core/widgets/hci_components.dart';
import '../../data/providers/app_state_provider.dart';

class HafithaPaymentScreen extends StatefulWidget {
  const HafithaPaymentScreen({super.key});

  @override
  State<HafithaPaymentScreen> createState() => _HafithaPaymentScreenState();
}

class _HafithaPaymentScreenState extends State<HafithaPaymentScreen> {
  bool _isChecking = false;
  final _receiptNotesController = TextEditingController();

  @override
  void dispose() {
    _receiptNotesController.dispose();
    super.dispose();
  }

  Future<void> _handleSyncFromSaar(AppStateProvider state, int hafithaId) async {
    setState(() => _isChecking = true);
    try {
      final res = await state.syncVoucherStatusFromSaar(hafithaId);
      if (!mounted) return;
      setState(() => _isChecking = false);
      final statusDisp = (res['status_display'] ?? '').toString();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('تم الاستعلام من نظام سار؛ حالة الحافظة: $statusDisp', style: GoogleFonts.cairo()),
          backgroundColor: AppTheme.primaryGreen,
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _isChecking = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.toString().replaceFirst('Exception: ', ''), style: GoogleFonts.cairo()),
          backgroundColor: AppTheme.crimson,
        ),
      );
    }
  }

  void _showExceptionReceiptDialog(BuildContext context, AppStateProvider state, int hafithaId) {
    PlatformFile? pickedReceipt;
    bool sending = false;

    showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
          title: Text(
            'إرفاق إيصال السداد الورقي (FR-EXT-18)',
            style: GoogleFonts.cairo(fontWeight: FontWeight.bold, fontSize: 15),
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                'يُستخدم هذا المسار عند سداد الحافظة فعلياً وتأخر انعكاس السداد من نظام سار؛ يُحال الإيصال لمسؤول مطابقة الحوافظ.',
                style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary),
              ),
              const SizedBox(height: 12),
              OutlinedButton.icon(
                icon: const Icon(Icons.upload_file, size: 18),
                label: Text(
                  pickedReceipt == null ? 'إرفاق صورة أو ملف الإيصال (PDF / JPG / PNG)' : pickedReceipt!.name,
                  style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold),
                  overflow: TextOverflow.ellipsis,
                ),
                onPressed: sending
                    ? null
                    : () async {
                        final res = await FilePicker.platform.pickFiles(
                          type: FileType.custom,
                          allowedExtensions: ['pdf', 'jpg', 'jpeg', 'png'],
                          withData: true,
                        );
                        if (res != null && res.files.isNotEmpty) {
                          setDialogState(() => pickedReceipt = res.files.first);
                        }
                      },
              ),
              const SizedBox(height: 10),
              CustomTextField(
                label: 'رقم الإيصال البنكي / مرجع السداد *',
                hint: 'مثال: سند كريمي رقم 9928172 بتاريخ اليوم',
                controller: _receiptNotesController,
                prefixIcon: Icons.receipt,
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: sending ? null : () => Navigator.pop(ctx), child: Text('إلغاء', style: GoogleFonts.cairo())),
            ElevatedButton(
              style: ElevatedButton.styleFrom(backgroundColor: AppTheme.goldDark, foregroundColor: Colors.white),
              onPressed: sending
                  ? null
                  : () async {
                      if (_receiptNotesController.text.trim().isEmpty && pickedReceipt == null) return;
                      setDialogState(() => sending = true);
                      try {
                        await state.submitVoucherExceptionReceipt(
                          hafithaId: hafithaId,
                          notes: _receiptNotesController.text.trim(),
                          filename: pickedReceipt?.name,
                          fileBase64: (pickedReceipt?.bytes != null) ? base64Encode(pickedReceipt!.bytes!) : null,
                        );
                        if (ctx.mounted) Navigator.pop(ctx);
                        if (context.mounted) {
                          HciFeedback.success(context, 'تم إرسال الإيصال ومرجع السداد لمسؤول المطابقة بنجاح.');
                        }
                      } catch (e) {
                        setDialogState(() => sending = false);
                        if (context.mounted) {
                          HciFeedback.error(context, e.toString().replaceFirst('Exception: ', ''));
                        }
                      }
                    },
              child: Text(sending ? 'جاري الإرسال...' : 'إرسال للمراجعة', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final hafitha = state.application.hafitha;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('الحافظة المالية والسداد (نظام سار)'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // تنبيه ملكية سار الحصرية للحافظة (FR-EXT-12..16)
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppTheme.gold.withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.gold.withValues(alpha: 0.4)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.account_balance, color: AppTheme.goldDark, size: 26),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'نظام سار المركزي هو المرجع المالي الحصري (FR-EXT-12)',
                          style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold, color: AppTheme.goldDark),
                        ),
                        Text(
                          'يتم إصدار الحافظة وتحديد الرسوم وصلاحيتها وتأكيد سدادها آلياً بواسطة سار، ونظام السكن يعرضها للقراءة والاستعلام فقط.',
                          style: GoogleFonts.cairo(fontSize: 11.5, color: isDark ? Colors.white70 : Colors.black87),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            if (hafitha == null)
              GlassCard(
                padding: const EdgeInsets.all(28),
                child: Column(
                  children: [
                    const Icon(Icons.hourglass_empty, size: 46, color: AppTheme.goldDark),
                    const SizedBox(height: 12),
                    Text(
                      'لم تصدر حافظة سار لطلبك بعد',
                      style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'تتم مزامنة وعرض حافظة الرسوم من نظام سار تلقائياً فور اجتياز الفحص الطبي واعتماد الموافقة الأمنية.',
                      textAlign: TextAlign.center,
                      style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary),
                    ),
                  ],
                ),
              )
            else ...[
              GlassCard(
                padding: const EdgeInsets.all(20),
                gradient: const LinearGradient(
                  colors: [Color(0xFF0F4C30), Color(0xFF082C1B)],
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'حافظة رسوم السكن السنوي',
                              style: GoogleFonts.cairo(fontSize: 14, color: AppTheme.goldLight, fontWeight: FontWeight.bold),
                            ),
                            Text(
                              'العام الجامعي: ${hafitha.academicYear}',
                              style: GoogleFonts.cairo(fontSize: 11, color: Colors.white70),
                            ),
                          ],
                        ),
                        AppBadge(
                          text: hafitha.status,
                          color: hafitha.isPaid ? AppTheme.success : AppTheme.goldDark,
                          isFilled: true,
                        ),
                      ],
                    ),
                    const Divider(color: Colors.white24, height: 28),
                    Center(
                      child: Column(
                        children: [
                          Text('المبلغ المحدد من نظام سار', style: GoogleFonts.cairo(fontSize: 12, color: Colors.white70)),
                          const SizedBox(height: 4),
                          Text(
                            Formatters.formatCurrency(hafitha.amount),
                            style: GoogleFonts.cairo(
                              fontSize: 32,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.gold,
                            ),
                          ),
                        ],
                      ),
                    ),
                    const Divider(color: Colors.white24, height: 28),
                    _buildHafithaRow('رقم الحافظة الإلكتروني (سار):', hafitha.hafithaNumber),
                    _buildHafithaRow('تاريخ الإصدار:', Formatters.formatDate(hafitha.issueDate)),
                    _buildHafithaRow('تاريخ نهاية الصلاحية:', Formatters.formatDate(hafitha.expiryDate)),
                    if (hafitha.isPaid) ...[
                      _buildHafithaRow('قناة السداد:', hafitha.paymentChannel),
                      _buildHafithaRow('مرجع عملية سار:', hafitha.saarTransactionRef),
                    ],
                    if (hafitha.hasExceptionReceipt)
                      _buildHafithaRow('إيصال استثنائي مرفق للمراجعة:', 'قيد مطابقة الإدارة المالية'),
                  ],
                ),
              ),
              const SizedBox(height: 24),

              Text('قنوات السداد المعتمدة لدى نظام سار', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
              const SizedBox(height: 12),
              _buildPaymentChannelTile('كريمي جوال / فروع الكريمي', 'سداد الرسوم الجامعية برقم حافظة سار الإلكتروني', Icons.phone_android),
              const SizedBox(height: 8),
              _buildPaymentChannelTile('محفظة OneCash / كاك بنك', 'عبر قائمة خدمات جامعة صنعاء برقم الحافظة', Icons.account_balance_wallet),
              const SizedBox(height: 24),

              if (!hafitha.isPaid && hafitha.id != null) ...[
                CustomButton(
                  text: 'الاستعلام الفوري عن حالة السداد من نظام سار',
                  icon: Icons.sync,
                  backgroundColor: AppTheme.primaryGreen,
                  isLoading: _isChecking,
                  onPressed: () => _handleSyncFromSaar(state, hafitha.id!),
                ),
                const SizedBox(height: 10),
                CustomButton(
                  text: 'تأخر انعكاس السداد؟ إرفاق مرجع الإيصال الورقي للمراجعة',
                  icon: Icons.upload_file,
                  isOutlined: true,
                  onPressed: () => _showExceptionReceiptDialog(context, state, hafitha.id!),
                ),
              ] else if (hafitha.isPaid)
                Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: AppTheme.success.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: AppTheme.success.withValues(alpha: 0.3)),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.check_circle, color: AppTheme.success, size: 28),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          'تم تأكيد سداد الحافظة رسمياً من نظام سار، والطلب جاهز لاعتماد القبول النهائي وتخصيص السرير.',
                          style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold, color: AppTheme.success),
                        ),
                      ),
                    ],
                  ),
                ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildHafithaRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: GoogleFonts.cairo(fontSize: 12, color: Colors.white70)),
          Flexible(
            child: Text(
              value,
              style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold, color: Colors.white),
              textAlign: TextAlign.end,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildPaymentChannelTile(String title, String desc, IconData icon) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    return GlassCard(
      padding: const EdgeInsets.all(12),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: AppTheme.primaryGreen.withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(icon, color: AppTheme.primaryGreen, size: 22),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold, color: isDark ? Colors.white : Colors.black87)),
                Text(desc, style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
