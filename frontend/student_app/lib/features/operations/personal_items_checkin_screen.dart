import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/utils/formatters.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/custom_button.dart';
import '../../core/widgets/custom_text_field.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/models/request_models.dart';
import '../../data/providers/app_state_provider.dart';

class PersonalItemsCheckinScreen extends StatefulWidget {
  const PersonalItemsCheckinScreen({super.key});

  @override
  State<PersonalItemsCheckinScreen> createState() => _PersonalItemsCheckinScreenState();
}

class _PersonalItemsCheckinScreenState extends State<PersonalItemsCheckinScreen> with SingleTickerProviderStateMixin {
  late TabController _tabController;

  final _itemNameController = TextEditingController();
  final _serialController = TextEditingController();
  final _notesController = TextEditingController();
  String _selectedCategory = 'أجهزة إلكترونية ودراسية';
  String _selectedCondition = 'ممتاز';

  final List<String> _categories = [
    'أجهزة إلكترونية ودراسية',
    'أجهزة شخصية مسموحة',
    'دراجة أو وسيلة تنقل',
    'متعلقات وأجهزة طبية شخصية',
    'أخرى',
  ];

  final List<String> _conditions = [
    'ممتاز',
    'جيد جداً',
    'جيد',
    'مستعمل بحالة مقبولة',
  ];

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _tabController.dispose();
    _itemNameController.dispose();
    _serialController.dispose();
    _notesController.dispose();
    super.dispose();
  }

  void _showAddItemDialog() {
    showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) {
          return AlertDialog(
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
            title: Text(
              'تسجيل غرض / جهاز شخصي في الغرفة',
              style: GoogleFonts.cairo(fontWeight: FontWeight.bold, fontSize: 16),
            ),
            content: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'تسجيل الأغراض الشخصية يحمي ممتلكاتك ويسهل مرورها من بوابات الحرس الجامعي.',
                    style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary),
                  ),
                  const SizedBox(height: 14),
                  CustomTextField(
                    label: 'اسم الجهاز أو الغرض *',
                    hint: 'مثال: لابتوب ديل / طابعة إبسون / دراجة هوائية',
                    controller: _itemNameController,
                    prefixIcon: Icons.devices,
                  ),
                  const SizedBox(height: 12),
                  Text('تصنيف الغرض *', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 4),
                  DropdownButtonFormField<String>(
                    value: _selectedCategory,
                    items: _categories
                        .map((c) => DropdownMenuItem(value: c, child: Text(c, style: GoogleFonts.cairo(fontSize: 12.5))))
                        .toList(),
                    onChanged: (val) => setDialogState(() => _selectedCategory = val!),
                    decoration: InputDecoration(
                      contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                      border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                    ),
                  ),
                  const SizedBox(height: 12),
                  CustomTextField(
                    label: 'الرقم التسلسلي (Serial No) أو العلامة المميزة',
                    hint: 'مثال: SN-998201-DL',
                    controller: _serialController,
                    prefixIcon: Icons.qr_code,
                  ),
                  const SizedBox(height: 12),
                  Text('الحالة الفنية *', style: GoogleFonts.cairo(fontSize: 12, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 4),
                  DropdownButtonFormField<String>(
                    value: _selectedCondition,
                    items: _conditions
                        .map((c) => DropdownMenuItem(value: c, child: Text(c, style: GoogleFonts.cairo(fontSize: 12.5))))
                        .toList(),
                    onChanged: (val) => setDialogState(() => _selectedCondition = val!),
                    decoration: InputDecoration(
                      contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                      border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                    ),
                  ),
                  const SizedBox(height: 12),
                  CustomTextField(
                    label: 'ملاحظات إضافية (اختياري)',
                    hint: 'لون الجهاز، مواصفات خاصة...',
                    controller: _notesController,
                    prefixIcon: Icons.edit_note,
                  ),
                ],
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(ctx),
                child: Text('إلغاء', style: GoogleFonts.cairo()),
              ),
              ElevatedButton(
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.primaryGreen,
                  foregroundColor: Colors.white,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                ),
                onPressed: () async {
                  if (_itemNameController.text.trim().isEmpty) {
                    ScaffoldMessenger.of(context).showSnackBar(
                      SnackBar(content: Text('يرجى إدخال اسم الغرض', style: GoogleFonts.cairo()), backgroundColor: AppTheme.crimson),
                    );
                    return;
                  }

                  final serialDesc = [
                    _selectedCategory,
                    if (_serialController.text.trim().isNotEmpty) _serialController.text.trim(),
                    if (_notesController.text.trim().isNotEmpty) _notesController.text.trim(),
                  ].join(' — ');

                  try {
                    await context.read<AppStateProvider>().addPersonalItemToServer(
                          itemName: _itemNameController.text.trim(),
                          serialOrDescription: serialDesc,
                        );
                    _itemNameController.clear();
                    _serialController.clear();
                    _notesController.clear();

                    if (ctx.mounted) Navigator.pop(ctx);
                    if (context.mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(
                          content: Text('تم تسجيل الغرض الشخصي بنجاح في قاعدة البيانات.', style: GoogleFonts.cairo()),
                          backgroundColor: AppTheme.success,
                        ),
                      );
                    }
                  } catch (e) {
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
                child: Text('حفظ وتسجيل', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
              ),
            ],
          );
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final items = state.personalItems;
    final checkin = state.checkinRecord;
    final card = state.housingCard;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      appBar: AppBar(
        title: const Text('الأغراض الشخصية واستلام الغرفة'),
        bottom: TabBar(
          controller: _tabController,
          labelColor: isDark ? AppTheme.gold : AppTheme.primaryGreen,
          unselectedLabelColor: AppTheme.lightTextSecondary,
          indicatorColor: isDark ? AppTheme.gold : AppTheme.primaryGreen,
          tabs: [
            Tab(
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.devices_other, size: 18),
                  const SizedBox(width: 6),
                  Text('أغراضي الشخصية (${items.length})', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
                ],
              ),
            ),
            Tab(
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.meeting_room, size: 18),
                  const SizedBox(width: 6),
                  Text('محضر الدخول والمفتاح', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
                ],
              ),
            ),
          ],
        ),
      ),
      floatingActionButton: _tabController.index == 0
          ? FloatingActionButton.extended(
              backgroundColor: AppTheme.primaryGreen,
              foregroundColor: Colors.white,
              icon: const Icon(Icons.add),
              label: Text('إضافة غرض شخصي', style: GoogleFonts.cairo(fontWeight: FontWeight.bold)),
              onPressed: _showAddItemDialog,
            )
          : null,
      body: TabBarView(
        controller: _tabController,
        children: [
          // 1. تبويب الأغراض الشخصية
          _buildPersonalItemsTab(items, isDark),

          // 2. تبويب محضر استلام الغرفة
          _buildCheckinTab(checkin, card, isDark),
        ],
      ),
    );
  }

  Widget _buildPersonalItemsTab(List<PersonalItemModel> items, bool isDark) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // لافتة توجيهية عن فصل عهد الجامعة عن الأغراض الشخصية
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: const Color(0xFF0284C7).withOpacity(0.1),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: const Color(0xFF0284C7).withOpacity(0.3)),
            ),
            child: Row(
              children: [
                const Icon(Icons.info_outline, color: Color(0xFF0284C7), size: 24),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'فصل الأغراض الشخصية عن عهد السكن (FR-HOU-15)',
                        style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold, color: const Color(0xFF0284C7)),
                      ),
                      Text(
                        'الأغراض المسجلة هنا هي ملكك الشخصي ولا تدخل ضمن مخزون الجامعة أو عهدها، وتُستخدم لإصدار تصاريح الدخول والخروج من البوابات وعند إخلاء الطرف.',
                        style: GoogleFonts.cairo(fontSize: 11.5, color: isDark ? Colors.white70 : Colors.black87),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),

          Text('قائمة الأجهزة والمتعلقات المصرح بها في غرفتك:', style: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold)),
          const SizedBox(height: 12),

          if (items.isEmpty)
            Center(
              child: Padding(
                padding: const EdgeInsets.all(40),
                child: Column(
                  children: [
                    Icon(Icons.devices_other_outlined, size: 50, color: Colors.grey.shade400),
                    const SizedBox(height: 12),
                    Text('لم تقم بتسجيل أي أغراض شخصية بعد', style: GoogleFonts.cairo(fontSize: 14, color: AppTheme.lightTextSecondary)),
                  ],
                ),
              ),
            )
          else
            ListView.separated(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              itemCount: items.length,
              separatorBuilder: (ctx, i) => const SizedBox(height: 12),
              itemBuilder: (ctx, i) {
                final item = items[i];

                IconData itemIcon = Icons.laptop;
                if (item.itemCategory.contains('شخصية')) itemIcon = Icons.coffee_maker;
                if (item.itemCategory.contains('دراجة')) itemIcon = Icons.pedal_bike;
                if (item.itemCategory.contains('طبية')) itemIcon = Icons.medication;

                return GlassCard(
                  padding: const EdgeInsets.all(14),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        padding: const EdgeInsets.all(10),
                        decoration: BoxDecoration(
                          color: AppTheme.primaryGreen.withOpacity(0.1),
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Icon(itemIcon, color: AppTheme.primaryGreen, size: 24),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Expanded(
                                  child: Text(
                                    item.itemName,
                                    style: GoogleFonts.cairo(fontSize: 13.5, fontWeight: FontWeight.bold),
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ),
                                AppBadge(text: item.condition, color: AppTheme.success),
                              ],
                            ),
                            const SizedBox(height: 4),
                            Text(
                              'التصنيف: ${item.itemCategory}',
                              style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.lightTextSecondary),
                            ),
                            Text(
                              'الرقم التسلسلي: ${item.serialNumber}',
                              style: GoogleFonts.cairo(fontSize: 11.5, color: AppTheme.primaryGreen, fontWeight: FontWeight.bold),
                            ),
                            if (item.notes.isNotEmpty)
                              Text(
                                'ملاحظات: ${item.notes}',
                                style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary),
                              ),
                            const SizedBox(height: 6),
                            Text(
                              'تاريخ التسجيل: ${Formatters.formatDate(item.registeredAt)}',
                              style: GoogleFonts.cairo(fontSize: 10.5, color: Colors.grey),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                );
              },
            ),
          const SizedBox(height: 80),
        ],
      ),
    );
  }

  Widget _buildCheckinTab(CheckinRecordModel checkin, dynamic card, bool isDark) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('محضر إجراء الدخول واستلام الغرفة (FR-HOU-13)', style: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.bold)),
          const SizedBox(height: 4),
          Text(
            'يوثق النظام استلام الطالب لمفتاح الغرفة ومطابقة العهد لتفعيل الإقامة السنوية رسمياً.',
            style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary),
          ),
          const SizedBox(height: 16),

          // بطاقة محضر الدخول المعتمد
          GlassCard(
            padding: const EdgeInsets.all(18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Row(
                      children: [
                        Container(
                          padding: const EdgeInsets.all(8),
                          decoration: BoxDecoration(
                            color: AppTheme.success.withOpacity(0.12),
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: const Icon(Icons.vpn_key, color: AppTheme.success, size: 22),
                        ),
                        const SizedBox(width: 10),
                         Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('حالة محضر الدخول:', style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.lightTextSecondary)),
                            Text(
                              context.watch<AppStateProvider>().hasCheckinRecord
                                  ? 'مكتمل ومفعل رسمياً من المشرف'
                                  : 'بانتظار اعتماد مشرف المبنى',
                              style: GoogleFonts.cairo(
                                fontSize: 14,
                                fontWeight: FontWeight.bold,
                                color: context.watch<AppStateProvider>().hasCheckinRecord ? AppTheme.success : AppTheme.warning,
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                    AppBadge(
                      text: context.watch<AppStateProvider>().hasCheckinRecord ? 'مفعل' : 'بانتظار الاستلام',
                      color: context.watch<AppStateProvider>().hasCheckinRecord ? AppTheme.success : AppTheme.warning,
                      isFilled: true,
                    ),
                  ],
                ),
                const Divider(height: 24),

                _buildCheckinRow(Icons.apartment, 'المبنى والموقع:', card.buildingName),
                _buildCheckinRow(Icons.door_front_door, 'رقم الغرفة:', 'غرفة (${card.roomNumber})'),
                _buildCheckinRow(Icons.bed, 'السرير المخصص:', 'السرير رقم (${card.bedNumber})'),
                _buildCheckinRow(Icons.calendar_today, 'تاريخ وتوقيت الدخول:', Formatters.formatDate(checkin.checkinDate)),
                _buildCheckinRow(Icons.badge, 'المشرف المستلم:', checkin.processedBy),

                const Divider(height: 24),
                Text('بنود محضر الاستلام الموقعة:', style: GoogleFonts.cairo(fontSize: 13, fontWeight: FontWeight.bold)),
                const SizedBox(height: 8),

                _buildProtocolItem('استلام مفتاح الغرفة الأصلي', checkin.keyReceived),
                _buildProtocolItem('معاينة الغرفة ونظافتها وسلامة النوافذ والكهرباء', checkin.roomInspected),
                _buildProtocolItem('مطابقة عهد الأثاث والسرير مع مشرف المبنى', checkin.custodyConfirmed),

                const SizedBox(height: 12),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: isDark ? Colors.black26 : const Color(0xFFF1F5F9),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.note_alt, size: 18, color: AppTheme.primaryGreen),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          checkin.notes,
                          style: GoogleFonts.cairo(fontSize: 12, fontStyle: FontStyle.italic),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 24),

          // زر إعادة تأكيد المحضر أو الملاحظات
          CustomButton(
            text: 'تحميل وطباعة محضر الاستلام الرسمي',
            icon: Icons.print,
            isOutlined: true,
            onPressed: () {
              ScaffoldMessenger.of(context).showSnackBar(
                SnackBar(
                  content: Text('تم توليد محضر استلام الغرفة المعتمد بصيغة PDF للطباعة.', style: GoogleFonts.cairo()),
                  backgroundColor: AppTheme.primaryGreen,
                ),
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _buildCheckinRow(IconData icon, String label, String val) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          Icon(icon, size: 17, color: AppTheme.primaryGreen),
          const SizedBox(width: 8),
          Text(label, style: GoogleFonts.cairo(fontSize: 12, color: AppTheme.lightTextSecondary)),
          const SizedBox(width: 8),
          Expanded(
            child: Text(val, style: GoogleFonts.cairo(fontSize: 12.5, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
    );
  }

  Widget _buildProtocolItem(String text, bool isChecked) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        children: [
          Icon(isChecked ? Icons.check_circle : Icons.cancel, color: isChecked ? AppTheme.success : Colors.grey, size: 18),
          const SizedBox(width: 8),
          Expanded(child: Text(text, style: GoogleFonts.cairo(fontSize: 12.5))),
        ],
      ),
    );
  }
}
