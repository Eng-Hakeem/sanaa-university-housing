import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/providers/app_state_provider.dart';

class TransferEvictionScreen extends StatefulWidget {
  const TransferEvictionScreen({super.key});

  @override
  State<TransferEvictionScreen> createState() => _TransferEvictionScreenState();
}

class _TransferEvictionScreenState extends State<TransferEvictionScreen> with SingleTickerProviderStateMixin {
  late TabController _tabController;
  final _transferReasonController = TextEditingController();
  int? _selectedTargetBedId;
  bool _isSubmitting = false;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _tabController.dispose();
    _transferReasonController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final card = state.housingCard;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('طلبات المناقلة وجاهزية إخلاء الطرف'),
        bottom: TabBar(
          controller: _tabController,
          labelColor: isDark ? AppTheme.gold : AppTheme.primaryGreen,
          unselectedLabelColor: AppTheme.lightTextSecondary,
          indicatorColor: isDark ? AppTheme.gold : AppTheme.primaryGreen,
          tabs: const [
            Tab(text: 'طلب نقل غرفة / سرير'),
            Tab(text: 'جاهزية إخلاء الطرف'),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tabController,
        children: [
          _buildTransferTab(context, state, card, isDark),
          _buildEvictionReadinessTab(context, state, card, isDark),
        ],
      ),
    );
  }

  Widget _buildTransferTab(BuildContext context, AppStateProvider state, dynamic card, bool isDark) {
    final beds = state.availableTransferBeds;
    final requests = state.transferRequests;
    if (_selectedTargetBedId == null && beds.isNotEmpty) {
      _selectedTargetBedId = (beds.first['id'] as num?)?.toInt();
    }

    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: AppTheme.infoBlue.withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppTheme.infoBlue.withValues(alpha: 0.3)),
            ),
            child: Row(
              children: [
                const Icon(Icons.swap_horiz, color: AppTheme.infoBlue, size: 24),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'قاعدة النقل الذري (FR-RTE-07): عند اعتماد وحدة نظم المعلومات لطلبك، يحجز النظام السرير الجديد أولاً ويتحقق من شغوره قبل تحرير سريرك الحالي.',
                    style: GoogleFonts.cairo(fontSize: 12, color: isDark ? Colors.white70 : Colors.black87),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),
          Text('موقعك الحالي في السكن:', style: GoogleFonts.cairo(fontSize: 14, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          GlassCard(
            padding: const EdgeInsets.all(14),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Expanded(
                  child: Text('${card.buildingName} — الغرفة (${card.roomNumber})', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
                ),
                AppBadge(text: 'السرير: ${card.bedNumber}', color: AppTheme.primaryGreen),
              ],
            ),
          ),
          const SizedBox(height: 18),
          Text('اختر السرير الشاغر المطلوب ضمن فرعك:', style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold)),
          const SizedBox(height: 6),
          if (beds.isEmpty)
            GlassCard(
              padding: const EdgeInsets.all(14),
              child: Text(
                'لا توجد أسرة شاغرة متاحة للمناقلة في فرعك حالياً.',
                style: GoogleFonts.cairo(fontSize: 12.5, color: AppTheme.lightTextSecondary),
              ),
            )
          else
            DropdownButtonFormField<int>(
              initialValue: _selectedTargetBedId,
              isExpanded: true,
              items: beds.map((b) {
                final id = (b['id'] as num).toInt();
                return DropdownMenuItem<int>(
                  value: id,
                  child: Text((b['label'] ?? '').toString(), style: GoogleFonts.cairo(fontSize: 12.5)),
                );
              }).toList(),
              onChanged: (val) => setState(() => _selectedTargetBedId = val),
              decoration: InputDecoration(
                contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
              ),
            ),
          const SizedBox(height: 14),
          CustomTextField(
            label: 'سبب طلب النقل السكني *',
            hint: 'اكتب مبررات النقل بوضوح...',
            controller: _transferReasonController,
            maxLines: 3,
            prefixIcon: Icons.edit_note,
          ),
          const SizedBox(height: 18),
          CustomButton(
            text: 'إرسال طلب النقل إلى وحدة نظم المعلومات',
            icon: Icons.send,
            isLoading: _isSubmitting,
            onPressed: beds.isEmpty
                ? () {}
                : () async {
                    if (_selectedTargetBedId == null || _transferReasonController.text.trim().isEmpty) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(content: Text('يرجى اختيار السرير وكتابة سبب النقل.', style: GoogleFonts.cairo()), backgroundColor: AppTheme.crimson),
                      );
                      return;
                    }
                    setState(() => _isSubmitting = true);
                    try {
                      await state.submitRoomTransferToServer(
                        targetBedId: _selectedTargetBedId!,
                        reason: _transferReasonController.text.trim(),
                      );
                      _transferReasonController.clear();
                      if (context.mounted) {
                        setState(() => _isSubmitting = false);
                        ScaffoldMessenger.of(context).showSnackBar(
                          SnackBar(
                            content: Text('تم تسجيل طلب المناقلة بنجاح وبانتظار اعتماد وحدة نظم المعلومات.', style: GoogleFonts.cairo()),
                            backgroundColor: AppTheme.success,
                          ),
                        );
                      }
                    } catch (e) {
                      if (context.mounted) {
                        setState(() => _isSubmitting = false);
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
          if (requests.isNotEmpty) ...[
            const SizedBox(height: 24),
            Text('طلبات النقل المسجلة:', style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            ...requests.map((tr) => Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: GlassCard(
                    padding: const EdgeInsets.all(14),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'إلى: ${tr['target_building']} — غرفة (${tr['target_room']}) سرير (${tr['target_bed']})',
                                style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold),
                              ),
                              Text('السبب: ${tr['reason']}', style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary)),
                            ],
                          ),
                        ),
                        AppBadge(text: (tr['status_display'] ?? '').toString()),
                      ],
                    ),
                  ),
                )),
          ],
        ],
      ),
    );
  }

  Widget _buildEvictionReadinessTab(BuildContext context, AppStateProvider state, dynamic card, bool isDark) {
    final ev = state.evictionReadiness;
    final finesClear = ev?['fines_clear'] != false;
    final custodyClear = ev?['custody_clear'] != false;
    final isEvicted = ev?['is_evicted'] == true;
    final certNum = (ev?['certificate_number'] ?? '').toString();

    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: AppTheme.crimson.withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppTheme.crimson.withValues(alpha: 0.3)),
            ),
            child: Row(
              children: [
                const Icon(Icons.verified_user_outlined, color: AppTheme.crimson, size: 24),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'ضابط حوكمة (FR-RTE-09..10): يُعتمد فحص الغرفة واستلام المفاتيح وإصدار سند إخلاء الطرف حصراً من قِبل مشرف المبنى وإدارة السكن بعد التحقق الفعلي من العهد والغرامات.',
                    style: GoogleFonts.cairo(fontSize: 12, color: isDark ? Colors.white70 : Colors.black87),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),
          Text('حالة براءة الذمة وجاهزية إخلاء الطرف (من قاعدة البيانات):', style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold)),
          const SizedBox(height: 10),
          GlassCard(
            padding: const EdgeInsets.all(16),
            child: Column(
              children: [
                _buildReadinessTile(
                  'براءة الذمة من الغرامات والمخالفات السكنية',
                  finesClear,
                  finesClear
                      ? 'لا توجد غرامات غير مسواة على سجلك'
                      : 'يوجد (${ev?['unsettled_fines_count'] ?? 1}) غرامة غير مسواة تمنع إخلاء الطرف',
                ),
                const Divider(height: 18),
                _buildReadinessTile(
                  'العهد والأثاث السكني المسلم للطالب',
                  custodyClear,
                  custodyClear
                      ? 'لا توجد عهد شخصية معلقة غير مستردة'
                      : 'بعهدتك (${ev?['unreturned_custody_count'] ?? 1}) عهدة واجبة التسليم لمشرف المبنى',
                ),
                const Divider(height: 18),
                _buildReadinessTile(
                  'تسليم مفتاح الغرفة وفحص مشرف المبنى',
                  isEvicted,
                  isEvicted
                      ? 'تم استلام المفتاح واعتماد سند الإخلاء ($certNum)'
                      : 'يُستكمل حضورياً لدى مشرف المبنى (${card.buildingName}) عند إخلاء الغرفة',
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildReadinessTile(String title, bool ok, String subtitle) {
    return Row(
      children: [
        Icon(ok ? Icons.check_circle : Icons.info_outline, color: ok ? AppTheme.success : AppTheme.warning, size: 24),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold)),
              Text(subtitle, style: GoogleFonts.cairo(fontSize: 11.5, color: ok ? AppTheme.success : AppTheme.warning)),
            ],
          ),
        ),
      ],
    );
  }
}
