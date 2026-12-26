import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class AppTheme {
  // الألوان الأساسية المستوحاة من شعار جامعة صنعاء
  static const Color primaryGreen = Color(0xFF0D5C3A); // الأخضر الجامعي الملكي
  static const Color primaryGreenDark = Color(0xFF063822);
  static const Color primaryGreenLight = Color(0xFF1E8252);
  
  static const Color gold = Color(0xFFE5A910); // الذهبي الأكاديمي
  static const Color goldDark = Color(0xFFB88200);
  static const Color goldLight = Color(0xFFFDE68A);

  static const Color crimson = Color(0xFFC62828); // الأحمر الياقوتي للتنبيهات والمخالفات
  static const Color crimsonLight = Color(0xFFFFCDD2);

  static const Color infoBlue = Color(0xFF0284C7);
  static const Color success = Color(0xFF16A34A);
  static const Color warning = Color(0xFFD97706);

  // خلفيات الوضع الفاتح
  static const Color lightBg = Color(0xFFF8FAFC);
  static const Color lightSurface = Color(0xFFFFFFFF);
  static const Color lightBorder = Color(0xFFE2E8F0);
  static const Color lightTextPrimary = Color(0xFF0F172A);
  static const Color lightTextSecondary = Color(0xFF64748B);

  // خلفيات الوضع الليلي (Dark Mode)
  static const Color darkBg = Color(0xFF0B1320);
  static const Color darkSurface = Color(0xFF132032);
  static const Color darkSurfaceElevated = Color(0xFF1E2D42);
  static const Color darkBorder = Color(0xFF23354E);
  static const Color darkTextPrimary = Color(0xFFF8FAFC);
  static const Color darkTextSecondary = Color(0xFF94A3B8);

  // التدرجات اللونية الفاخرة
  static const LinearGradient primaryGradient = LinearGradient(
    colors: [primaryGreen, Color(0xFF09442A)],
    begin: Alignment.topRight,
    end: Alignment.bottomLeft,
  );

  static const LinearGradient goldGradient = LinearGradient(
    colors: [Color(0xFFF59E0B), Color(0xFFD97706)],
    begin: Alignment.topRight,
    end: Alignment.bottomLeft,
  );

  static const LinearGradient luxuryCardGradient = LinearGradient(
    colors: [Color(0xFF0D5C3A), Color(0xFF113F2B), Color(0xFF062316)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const LinearGradient darkCardGradient = LinearGradient(
    colors: [Color(0xFF16253B), Color(0xFF101B2B)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  // الثيم الفاتح
  static ThemeData lightTheme = ThemeData(
    useMaterial3: true,
    brightness: Brightness.light,
    primaryColor: primaryGreen,
    scaffoldBackgroundColor: lightBg,
    colorScheme: const ColorScheme.light(
      primary: primaryGreen,
      secondary: gold,
      surface: lightSurface,
      error: crimson,
      onPrimary: Colors.white,
      onSecondary: Colors.black,
      onSurface: lightTextPrimary,
    ),
    textTheme: GoogleFonts.cairoTextTheme().copyWith(
      displayLarge: GoogleFonts.cairo(fontSize: 28, fontWeight: FontWeight.bold, color: lightTextPrimary),
      displayMedium: GoogleFonts.cairo(fontSize: 24, fontWeight: FontWeight.bold, color: lightTextPrimary),
      headlineMedium: GoogleFonts.cairo(fontSize: 20, fontWeight: FontWeight.w700, color: lightTextPrimary),
      titleLarge: GoogleFonts.cairo(fontSize: 18, fontWeight: FontWeight.w600, color: lightTextPrimary),
      titleMedium: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.w600, color: lightTextPrimary),
      bodyLarge: GoogleFonts.cairo(fontSize: 15, color: lightTextPrimary),
      bodyMedium: GoogleFonts.cairo(fontSize: 13, color: lightTextSecondary),
      labelLarge: GoogleFonts.cairo(fontSize: 14, fontWeight: FontWeight.w600),
    ),
    appBarTheme: AppBarTheme(
      backgroundColor: Colors.transparent,
      elevation: 0,
      centerTitle: true,
      iconTheme: const IconThemeData(color: primaryGreen),
      titleTextStyle: GoogleFonts.cairo(
        color: lightTextPrimary,
        fontSize: 18,
        fontWeight: FontWeight.bold,
      ),
    ),
    cardTheme: CardThemeData(
      color: lightSurface,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: const BorderSide(color: lightBorder, width: 1),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: lightBorder),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: lightBorder),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: primaryGreen, width: 1.8),
      ),
      errorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: crimson, width: 1.2),
      ),
      hintStyle: GoogleFonts.cairo(color: lightTextSecondary, fontSize: 13),
      labelStyle: GoogleFonts.cairo(color: lightTextSecondary, fontSize: 14),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: primaryGreen,
        foregroundColor: Colors.white,
        elevation: 0,
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        textStyle: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold),
      ),
    ),
  );

  // الثيم الداكن
  static ThemeData darkTheme = ThemeData(
    useMaterial3: true,
    brightness: Brightness.dark,
    primaryColor: primaryGreenLight,
    scaffoldBackgroundColor: darkBg,
    colorScheme: const ColorScheme.dark(
      primary: primaryGreenLight,
      secondary: gold,
      surface: darkSurface,
      error: crimson,
      onPrimary: Colors.white,
      onSecondary: Colors.black,
      onSurface: darkTextPrimary,
    ),
    textTheme: GoogleFonts.cairoTextTheme(ThemeData.dark().textTheme).copyWith(
      displayLarge: GoogleFonts.cairo(fontSize: 28, fontWeight: FontWeight.bold, color: darkTextPrimary),
      displayMedium: GoogleFonts.cairo(fontSize: 24, fontWeight: FontWeight.bold, color: darkTextPrimary),
      headlineMedium: GoogleFonts.cairo(fontSize: 20, fontWeight: FontWeight.w700, color: darkTextPrimary),
      titleLarge: GoogleFonts.cairo(fontSize: 18, fontWeight: FontWeight.w600, color: darkTextPrimary),
      titleMedium: GoogleFonts.cairo(fontSize: 16, fontWeight: FontWeight.w600, color: darkTextPrimary),
      bodyLarge: GoogleFonts.cairo(fontSize: 15, color: darkTextPrimary),
      bodyMedium: GoogleFonts.cairo(fontSize: 13, color: darkTextSecondary),
      labelLarge: GoogleFonts.cairo(fontSize: 14, fontWeight: FontWeight.w600),
    ),
    appBarTheme: AppBarTheme(
      backgroundColor: Colors.transparent,
      elevation: 0,
      centerTitle: true,
      iconTheme: const IconThemeData(color: primaryGreenLight),
      titleTextStyle: GoogleFonts.cairo(
        color: darkTextPrimary,
        fontSize: 18,
        fontWeight: FontWeight.bold,
      ),
    ),
    cardTheme: CardThemeData(
      color: darkSurface,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: const BorderSide(color: darkBorder, width: 1),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: darkSurfaceElevated,
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: darkBorder),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: darkBorder),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: primaryGreenLight, width: 1.8),
      ),
      hintStyle: GoogleFonts.cairo(color: darkTextSecondary, fontSize: 13),
      labelStyle: GoogleFonts.cairo(color: darkTextSecondary, fontSize: 14),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: primaryGreenLight,
        foregroundColor: Colors.white,
        elevation: 0,
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        textStyle: GoogleFonts.cairo(fontSize: 15, fontWeight: FontWeight.bold),
      ),
    ),
  );
}
