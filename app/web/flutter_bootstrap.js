{{flutter_js}}
{{flutter_build_config}}

// Start the app without Flutter's service worker. It caches the whole app in the browser, so a reload
// after a new build kept showing the old version until every tab was closed. Flutter has deprecated it.
// Browsers that already have it get it removed here, so the next reload comes from the server.
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.getRegistrations().then((registrations) => {
    for (const registration of registrations) registration.unregister();
  });
}

_flutter.loader.load();
