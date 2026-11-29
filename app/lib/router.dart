// Every screen needs a signed-in listener (PRD §5); the sign-in pages send signed-in listeners on.

import 'dart:async';

import 'package:flutter/widgets.dart';
import 'package:go_router/go_router.dart';

import 'screens/artist_screen.dart';
import 'screens/auth_screens.dart';
import 'screens/lists_screen.dart';
import 'screens/project_screen.dart';
import 'screens/releases_screen.dart';
import 'services.dart';

const _signedOutPaths = {'/signin', '/signup', '/forgot', '/forgot/sent'};

/// Rebuilds the routes when someone signs in or out.
class _AuthChanges extends ChangeNotifier {
  _AuthChanges(Stream<Object?> changes) {
    _sub = changes.listen((_) => notifyListeners());
  }

  late final StreamSubscription<Object?> _sub;

  @override
  void dispose() {
    _sub.cancel();
    super.dispose();
  }
}

GoRouter buildRouter(Services services, {String initialLocation = '/releases'}) {
  return GoRouter(
    initialLocation: initialLocation,
    refreshListenable: _AuthChanges(services.auth.authStateChanges()),
    redirect: (context, state) {
      final signedIn = services.user != null;
      final path = state.uri.path;
      final signedOutPage = _signedOutPaths.contains(path);
      if (!signedIn && !signedOutPage) return '/signin';
      if (signedIn && signedOutPage) return '/releases';
      if (path == '/') return '/releases';
      return null;
    },
    errorBuilder: (context, state) => const NotFound(),
    routes: [
      GoRoute(path: '/', redirect: (_, _) => '/releases'),
      GoRoute(path: '/signin', builder: (context, state) => const SignInScreen()),
      GoRoute(path: '/signup', builder: (context, state) => const SignUpScreen()),
      GoRoute(
        path: '/forgot',
        builder: (context, state) => ForgotScreen(email: state.uri.queryParameters['email']),
      ),
      GoRoute(
        path: '/forgot/sent',
        builder: (context, state) => ForgotSentScreen(email: state.uri.queryParameters['email'] ?? 'that email'),
      ),
      GoRoute(
        path: '/releases',
        pageBuilder: (context, state) => NoTransitionPage(
          key: const ValueKey('releases'), // one page for every genre, so the week isn't loaded again
          child: ReleasesScreen(genres: state.uri.queryParametersAll['genre'] ?? const []),
        ),
      ),
      GoRoute(
        path: '/projects/:id',
        builder: (context, state) => ProjectScreen(releaseId: state.pathParameters['id']!),
      ),
      GoRoute(
        path: '/artists/:id',
        builder: (context, state) => ArtistScreen(artistId: state.pathParameters['id']!),
      ),
      GoRoute(path: '/lists', builder: (context, state) => const ListsScreen()),
    ],
  );
}
