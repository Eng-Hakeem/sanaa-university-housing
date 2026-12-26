import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/app_badge.dart';
import '../../core/widgets/glass_card.dart';
import '../../data/providers/app_state_provider.dart';
import '../clearance/hafitha_payment_screen.dart';
import '../clearance/medical_security_screen.dart';
import '../clearance/appeals_screen.dart';
import '../housing_card/digital_housing_card_screen.dart';
import '../operations/leaves_screen.dart';

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  String _selectedCategory = 'الكل';

  final List<String> _categories = [
    'الكل',
    'مالي',
    'أمني',
    'إداري',
    'صحي',
  ];

  void _navigateToTarget(BuildContext context, String? target) {
    if (target == null) return;
    Widget? screen;
    switch (target) {
      case 'hafitha':
        screen = const HafithaPaymentScreen();
        break;
      case 'medical_security':
        screen = const MedicalSecurityScreen();
        break;
      case 'leaves':
        screen = const LeavesScreen();
        break;
      case 'card':
        screen = const DigitalHousingCardScreen();
        break;
      case 'appeals':
        screen = const AppealsScreen();
        break;
    }

    if (screen != null) {
      Navigator.push(context, MaterialPageRoute(builder: (_) => screen!));
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppStateProvider>();
    final allNotifs = state.notifications;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final filteredNotifs = _selectedCategory == 'الكل'
        ? allNotifs
        : allNotifs.where((n) => n.category == _selectedCategory).toList();

    final unreadCount = state.unreadNotificationsCount;

    return Scaffold(
      appBar: AppBar(
        title: const Text('مركز الإشعارات والتنبيهات'),
        actions: [
          if (unreadCount > 0)
            TextButton.icon(
              onPressed: () => state.markAllNotificationsAsRead(),
              icon: const Icon(Icons.done_all, size: 16, color: AppTheme.gold),
              label: Text(
                'تحديد الكل كمقروء',
                style: GoogleFonts.cairo(fontSize: 11, color: AppTheme.gold, fontWeight: FontWeight.bold),
              ),
            ),
        ],
      ),
      body: Column(
        children: [
          // شريط التصنيفات والفلترة
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
            decoration: BoxDecoration(
              color: isDark ? AppTheme.darkSurface : Colors.white,
              border: Border(bottom: BorderSide(color: isDark ? AppTheme.darkBorder : AppTheme.lightBorder)),
            ),
            child: SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(
                children: _categories.map((cat) {
                  final isSelected = _selectedCategory == cat;
                  return Padding(
                    padding: const EdgeInsets.only(left: 8),
                    child: FilterChip(
                      selected: isSelected,
                      label: Text(cat, style: GoogleFonts.cairo(fontSize: 12, fontWeight: isSelected ? FontWeight.bold : FontWeight.w500)),
                      selectedColor: isDark ? AppTheme.primaryGreen : AppTheme.primaryGreen.withOpacity(0.15),
                      checkmarkColor: isDark ? Colors.white : AppTheme.primaryGreen,
                      onSelected: (val) => setState(() => _selectedCategory = cat),
                    ),
                  );
                }).toList(),
              ),
            ),
          ),

          // قائمة الإشعارات
          Expanded(
            child: filteredNotifs.isEmpty
                ? Center(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Icon(Icons.notifications_off_outlined, size: 55, color: Colors.grey.shade400),
                        const SizedBox(height: 12),
                        Text(
                          'لا توجد إشعارات في هذا التصنيف',
                          style: GoogleFonts.cairo(fontSize: 14, color: AppTheme.lightTextSecondary),
                        ),
                      ],
                    ),
                  )
                : ListView.separated(
                    padding: const EdgeInsets.all(16),
                    itemCount: filteredNotifs.length,
                    separatorBuilder: (ctx, i) => const SizedBox(height: 10),
                    itemBuilder: (ctx, i) {
                      final n = filteredNotifs[i];

                      IconData iconData = Icons.notifications;
                      Color catColor = AppTheme.primaryGreen;
                      if (n.category == 'مالي') {
                        iconData = Icons.receipt_long;
                        catColor = const Color(0xFF059669);
                      } else if (n.category == 'أمني') {
                        iconData = Icons.shield;
                        catColor = AppTheme.goldDark;
                      } else if (n.category == 'صحي') {
                        iconData = Icons.medical_services;
                        catColor = const Color(0xFF0284C7);
                      }

                      return GlassCard(
                        padding: const EdgeInsets.all(14),
                        onTap: () {
                          state.markNotificationAsRead(n.id);
                          if (n.targetScreen != null) {
                            _navigateToTarget(context, n.targetScreen);
                          }
                        },
                        border: !n.isRead
                            ? Border.all(color: catColor.withOpacity(0.6), width: 1.5)
                            : null,
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Container(
                              padding: const EdgeInsets.all(10),
                              decoration: BoxDecoration(
                                color: catColor.withOpacity(0.12),
                                shape: BoxShape.circle,
                              ),
                              child: Icon(iconData, color: catColor, size: 22),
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
                                          n.title,
                                          style: GoogleFonts.cairo(
                                            fontSize: 13,
                                            fontWeight: FontWeight.bold,
                                            color: isDark ? AppTheme.darkTextPrimary : AppTheme.lightTextPrimary,
                                          ),
                                          maxLines: 1,
                                          overflow: TextOverflow.ellipsis,
                                        ),
                                      ),
                                      if (!n.isRead)
                                        Container(
                                          width: 8,
                                          height: 8,
                                          margin: const EdgeInsets.only(right: 6),
                                          decoration: const BoxDecoration(
                                            shape: BoxShape.circle,
                                            color: AppTheme.crimson,
                                          ),
                                        ),
                                    ],
                                  ),
                                  const SizedBox(height: 4),
                                  Text(
                                    n.content,
                                    style: GoogleFonts.cairo(
                                      fontSize: 11.5,
                                      color: AppTheme.lightTextSecondary,
                                      height: 1.35,
                                    ),
                                  ),
                                  const SizedBox(height: 8),
                                  Row(
                                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                    children: [
                                      AppBadge(text: n.category, color: catColor),
                                      if (n.actionLabel != null)
                                        TextButton.icon(
                                          style: TextButton.styleFrom(
                                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                            minimumSize: Size.zero,
                                            tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                                          ),
                                          onPressed: () {
                                            state.markNotificationAsRead(n.id);
                                            _navigateToTarget(context, n.targetScreen);
                                          },
                                          icon: Icon(Icons.arrow_back, size: 14, color: catColor),
                                          label: Text(
                                            n.actionLabel!,
                                            style: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold, color: catColor),
                                          ),
                                        ),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }
}
