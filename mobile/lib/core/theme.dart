import 'package:material_ui/material_ui.dart';
import 'package:google_fonts/google_fonts.dart';

/// Colours = the Figma «Theme» variables (color/*).
class AppColors {
  static const background = Color(0xFFEEF5FF);
  static const foreground = Color(0xFF14161B);
  static const muted = Color(0xFF545C69);
  static const surface = Color(0xFFFFFFFF);
  static const surface2 = Color(0xFFE8F1FD);
  static const border = Color(0xFFD3E3F8);
  static const primary = Color(0xFF1F6FE5);
  static const primarySoft = Color(0xFFDCEBFF);
  static const primarySoftFg = Color(0xFF155BC4);
  static const tealSoft = Color(0xFFD7F0EC);
  static const teal = Color(0xFF0F766E);
  static const orangeSoft = Color(0xFFFDE8D7);
  static const orange = Color(0xFFC2410C);
  static const violetSoft = Color(0xFFEDE7FB);
  static const violet = Color(0xFF6D28D9);
  static const amberSoft = Color(0xFFFEF3C7);
  static const amber = Color(0xFF92400E);
  static const red = Color(0xFFB91C1C);
  static const greenSoft = Color(0xFFDCFCE7);
  static const green = Color(0xFF15803D);
}

/// Manrope for big titles (display), Inter for everything else — as in Figma.
TextStyle display(double size, {Color color = AppColors.foreground, FontWeight weight = FontWeight.w800}) =>
    GoogleFonts.manrope(fontSize: size, fontWeight: weight, color: color, height: 1.2);

ThemeData buildTheme() {
  final base = ThemeData(
    useMaterial3: true,
    colorScheme: ColorScheme.fromSeed(
      seedColor: AppColors.primary,
      primary: AppColors.primary,
      surface: AppColors.surface,
    ),
    scaffoldBackgroundColor: AppColors.background,
  );
  return base.copyWith(
    textTheme: GoogleFonts.interTextTheme(base.textTheme).apply(
      bodyColor: AppColors.foreground,
      displayColor: AppColors.foreground,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: AppColors.surface,
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      hintStyle: const TextStyle(color: AppColors.muted),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: AppColors.border),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: AppColors.border),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: AppColors.primary, width: 1.5),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: AppColors.primary,
        foregroundColor: Colors.white,
        minimumSize: const Size(48, 50),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        textStyle: GoogleFonts.inter(fontSize: 15, fontWeight: FontWeight.w600),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: AppColors.foreground,
        backgroundColor: AppColors.surface,
        minimumSize: const Size(48, 50),
        side: const BorderSide(color: AppColors.border),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        textStyle: GoogleFonts.inter(fontSize: 15, fontWeight: FontWeight.w600),
      ),
    ),
    snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating),
  );
}
