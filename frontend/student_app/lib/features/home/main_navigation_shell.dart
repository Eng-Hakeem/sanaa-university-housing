import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/hci_components.dart';
import '../../data/providers/app_state_provider.dart';
import 'home_screen.dart';
import '../housing_card/digital_housing_card_screen.dart';
import '../operations/leaves_screen.dart';
import '../operations/attendance_screen.dart';
import '../profile/student_profile_screen.dart';

class MainNavigationShell extends StatefulWidget {
  const MainNavigationShell({super.key});

  @override
  State<MainNavigationShell> createState() => _MainNavigationShellState();
}

class _MainNavigationShellState extends State<MainNavigationShell> {
  int _currentIndex = 0;

  final List<Widget> _screens = const [
    HomeScreen(),
    DigitalHousingCardScreen(),
    LeavesScreen(),
    AttendanceScreen(),
    StudentProfileScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final activeColor = isDark ? AppTheme.gold : AppTheme.primaryGreen;
    final surfaceColor = isDark ? AppTheme.darkSurface : Colors.white;
    final borderColor = isDark ? AppTheme.darkBorder : AppTheme.lightBorder;

    return CallbackShortcuts(
      bindings: {
        const SingleActivator(LogicalKeyboardKey.digit1, alt: true): () => setState(() => _currentIndex = 0),
        const SingleActivator(LogicalKeyboardKey.digit2, alt: true): () => setState(() => _currentIndex = 1),
        const SingleActivator(LogicalKeyboardKey.digit3, alt: true): () => setState(() => _currentIndex = 2),
        const SingleActivator(LogicalKeyboardKey.digit4, alt: true): () => setState(() => _currentIndex = 3),
        const SingleActivator(LogicalKeyboardKey.digit5, alt: true): () => setState(() => _currentIndex = 4),
      },
      child: Focus(
        autofocus: true,
        child: LayoutBuilder(
          builder: (context, constraints) {
            final isWide = constraints.maxWidth >= 768;
            final isExtended = constraints.maxWidth >= 1120;
            final state = context.read<AppStateProvider>();

            if (isWide) {
              return Scaffold(
                body: SafeArea(
                  child: Row(
                    children: [
                      NavigationRail(
                        selectedIndex: _currentIndex,
                        onDestinationSelected: (index) => setState(() => _currentIndex = index),
                        extended: isExtended,
                        backgroundColor: surfaceColor,
                        selectedIconTheme: IconThemeData(color: activeColor),
                        unselectedIconTheme: const IconThemeData(color: AppTheme.lightTextSecondary),
                        selectedLabelTextStyle: GoogleFonts.cairo(
                          fontSize: 12,
                          fontWeight: FontWeight.bold,
                          color: activeColor,
                        ),
                        unselectedLabelTextStyle: GoogleFonts.cairo(
                          fontSize: 11.5,
                          fontWeight: FontWeight.w600,
                          color: AppTheme.lightTextSecondary,
                        ),
                        labelType: isExtended
                            ? NavigationRailLabelType.none
                            : NavigationRailLabelType.all,
                        trailing: Expanded(
                          child: Align(
                            alignment: Alignment.bottomCenter,
                            child: Padding(
                              padding: const EdgeInsets.only(bottom: 16),
                              child: Column(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  IconButton(
                                    tooltip: 'تبديل المظهر الفاتح/الداكن',
                                    icon: Icon(isDark ? Icons.light_mode : Icons.dark_mode_outlined),
                                    onPressed: () => state.toggleTheme(),
                                  ),
                                  IconButton(
                                    tooltip: 'مزامنة فورية مع الخادم',
                                    icon: const Icon(Icons.sync),
                                    onPressed: () async {
                                      await state.syncFromServer();
                                      if (context.mounted) {
                                        HciFeedback.success(context, 'تم تحديث البيانات من الخادم ✓');
                                      }
                                    },
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                        destinations: const [
                          NavigationRailDestination(
                            icon: Icon(Icons.home_outlined),
                            selectedIcon: Icon(Icons.home),
                            label: Text('الرئيسية (Alt+1)'),
                          ),
                          NavigationRailDestination(
                            icon: Icon(Icons.badge_outlined),
                            selectedIcon: Icon(Icons.badge),
                            label: Text('بطاقة السكن'),
                          ),
                          NavigationRailDestination(
                            icon: Icon(Icons.grid_view_outlined),
                            selectedIcon: Icon(Icons.grid_view_rounded),
                            label: Text('الإجازات'),
                          ),
                          NavigationRailDestination(
                            icon: Icon(Icons.fact_check_outlined),
                            selectedIcon: Icon(Icons.fact_check),
                            label: Text('الحضور'),
                          ),
                          NavigationRailDestination(
                            icon: Icon(Icons.person_outline),
                            selectedIcon: Icon(Icons.person),
                            label: Text('الملف الشخصي'),
                          ),
                        ],
                      ),
                      VerticalDivider(width: 1, thickness: 1, color: borderColor),
                      Expanded(
                        child: IndexedStack(
                          index: _currentIndex,
                          children: _screens,
                        ),
                      ),
                    ],
                  ),
                ),
              );
            }

        return Scaffold(
          body: IndexedStack(
            index: _currentIndex,
            children: _screens,
          ),
          bottomNavigationBar: Container(
            decoration: BoxDecoration(
              color: surfaceColor,
              border: Border(
                top: BorderSide(color: borderColor, width: 1),
              ),
              boxShadow: [
                BoxShadow(
                  color: Colors.black.withValues(alpha: 0.05),
                  blurRadius: 10,
                  offset: const Offset(0, -2),
                ),
              ],
            ),
            child: BottomNavigationBar(
              currentIndex: _currentIndex,
              onTap: (index) => setState(() => _currentIndex = index),
              backgroundColor: Colors.transparent,
              elevation: 0,
              type: BottomNavigationBarType.fixed,
              selectedItemColor: activeColor,
              unselectedItemColor: AppTheme.lightTextSecondary,
              selectedLabelStyle: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.bold),
              unselectedLabelStyle: GoogleFonts.cairo(fontSize: 11, fontWeight: FontWeight.w600),
              items: const [
                BottomNavigationBarItem(
                  icon: Icon(Icons.home_outlined),
                  activeIcon: Icon(Icons.home),
                  label: 'الرئيسية',
                ),
                BottomNavigationBarItem(
                  icon: Icon(Icons.badge_outlined),
                  activeIcon: Icon(Icons.badge),
                  label: 'بطاقة السكن',
                ),
                BottomNavigationBarItem(
                  icon: Icon(Icons.grid_view_outlined),
                  activeIcon: Icon(Icons.grid_view_rounded),
                  label: 'الإجازات',
                ),
                BottomNavigationBarItem(
                  icon: Icon(Icons.fact_check_outlined),
                  activeIcon: Icon(Icons.fact_check),
                  label: 'الحضور',
                ),
                BottomNavigationBarItem(
                  icon: Icon(Icons.person_outline),
                  activeIcon: Icon(Icons.person),
                  label: 'الملف الشخصي',
                ),
              ],
            ),
          ),
        );
          },
        ),
      ),
    );
  }
}
