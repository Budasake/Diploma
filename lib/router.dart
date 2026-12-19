import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';

import 'screens/course_screen.dart';
import 'screens/courses_screen.dart';
import 'screens/deadlines_screen.dart';
import 'screens/home_shell.dart';
import 'screens/lab_detail_screen.dart';
import 'screens/login_screen.dart';
import 'screens/pdf_screen.dart';
import 'screens/profile_screen.dart';
import 'screens/register_screen.dart';
import 'state/session.dart';

/// All screens and their addresses. Logged-out users always land on /login.
GoRouter buildRouter(Session session) => GoRouter(
      initialLocation: '/courses',
      refreshListenable: session,
      redirect: (context, state) {
        if (!session.ready) return '/splash';
        final authPage = state.matchedLocation == '/login' || state.matchedLocation == '/register';
        if (!session.loggedIn) return authPage ? null : '/login';
        if (authPage || state.matchedLocation == '/splash') return '/courses';
        return null;
      },
      routes: [
        GoRoute(path: '/splash', builder: (_, _) => const Scaffold(body: Center(child: CircularProgressIndicator()))),
        GoRoute(path: '/login', builder: (_, _) => const LoginScreen()),
        GoRoute(path: '/register', builder: (_, _) => const RegisterScreen()),
        // The three bottom-menu tabs keep their state while switching.
        StatefulShellRoute.indexedStack(
          builder: (context, state, shell) => HomeShell(shell: shell),
          branches: [
            StatefulShellBranch(routes: [GoRoute(path: '/courses', builder: (_, _) => const CoursesScreen())]),
            StatefulShellBranch(routes: [GoRoute(path: '/deadlines', builder: (_, _) => const DeadlinesScreen())]),
            StatefulShellBranch(routes: [GoRoute(path: '/profile', builder: (_, _) => const ProfileScreen())]),
          ],
        ),
        GoRoute(
          path: '/course/:id',
          builder: (_, state) => CourseScreen(
            courseId: int.parse(state.pathParameters['id']!),
            initialTab: int.tryParse(state.uri.queryParameters['tab'] ?? '') ?? 0,
          ),
          routes: [
            GoRoute(
              path: 'lab/:labId',
              builder: (_, state) => LabDetailScreen(
                courseId: int.parse(state.pathParameters['id']!),
                labId: int.parse(state.pathParameters['labId']!),
              ),
            ),
            GoRoute(
              path: 'material/:mid',
              builder: (_, state) => PdfScreen(
                courseId: int.parse(state.pathParameters['id']!),
                materialId: int.parse(state.pathParameters['mid']!),
                title: state.uri.queryParameters['title'] ?? 'Материал',
                page: int.tryParse(state.uri.queryParameters['page'] ?? ''),
              ),
            ),
          ],
        ),
      ],
    );
