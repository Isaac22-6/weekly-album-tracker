// Remembers the light or dark choice from the header's toggle, so it survives a reload. On the web it's
// kept in localStorage; elsewhere it isn't kept yet, and the app follows the device setting at start.

export 'theme_choice_stub.dart' if (dart.library.js_interop) 'theme_choice_web.dart';
