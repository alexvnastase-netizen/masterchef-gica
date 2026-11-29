
const APP_VERSION = "6.3.6";
const CACHE_NAME = "masterchef-gica-v6-3-6";

const APP_URL = new URL("./", self.registration.scope).href;

const STATIC_ASSETS = [
  "./manifest.json",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/apple-touch-icon.png"
];

const APP_FILES = [
  "./",
  "./index.html",
  "./notifications.js",
  "./push.js"
];

const ALLOWED_PAGES = [
  "home",
  "menu",
  "shopping",
  "profile",
  "inventory",
  "preferences"
];


// ==========================================
// INSTALARE SERVICE WORKER
// ==========================================

self.addEventListener("install", (event) => {

  event.waitUntil((async () => {

    const cache = await caches.open(CACHE_NAME);

    await cache.addAll(
      STATIC_ASSETS.map(
        asset => new Request(
          new URL(asset, self.registration.scope),
          { cache: "reload" }
        )
      )
    );

    await self.skipWaiting();

  })());

});


// ==========================================
// ACTIVARE SI CURATARE CACHE
// ==========================================

self.addEventListener("activate", (event) => {

  event.waitUntil((async () => {

    const keys = await caches.keys();

    await Promise.all(

      keys
        .filter(
          key =>
            key.startsWith("masterchef-gica-") &&
            key !== CACHE_NAME
        )
        .map(key => caches.delete(key))

    );

    await self.clients.claim();

    const clients = await self.clients.matchAll({
      type: "window",
      includeUncontrolled: true
    });

    for (const client of clients) {

      if (client.url.startsWith(APP_URL)) {

        client.postMessage({
          type: "MASTERCHEF_UPDATE",
          version: APP_VERSION
        });

      }

    }

  })());

});


// ==========================================
// GESTIONARE FISIERE SI CACHE
// ==========================================

self.addEventListener("fetch", (event) => {

  const request = event.request;
  const url = new URL(request.url);

  if (request.method !== "GET") return;

  if (url.origin !== self.location.origin) return;

  if (!url.href.startsWith(APP_URL)) return;


  // HTML si JavaScript:
  // Prioritate pentru versiunea de pe internet.

  const isAppFile = APP_FILES.some(asset => {

    const assetUrl = new URL(
      asset,
      self.registration.scope
    );

    return assetUrl.pathname === url.pathname;

  });

  if (isAppFile) {

    event.respondWith(

      fetch(request, {
        cache: "no-store"
      })

    );

    return;

  }


  // Cache doar pentru resurse statice publice.

  const isStaticAsset = STATIC_ASSETS.some(asset => {

    return new URL(
      asset,
      self.registration.scope
    ).href === url.href;

  });

  if (!isStaticAsset) return;

  event.respondWith((async () => {

    try {

      const response = await fetch(request, {
        cache: "no-cache"
      });

      if (response.ok) {

        const cache = await caches.open(CACHE_NAME);

        try {

          await cache.put(
            request,
            response.clone()
          );

        } catch (error) {

          // O eroare de cache nu blocheaza raspunsul.

        }

      }

      return response;

    } catch (error) {

      const cached = await caches.match(request);

      return cached || Response.error();

    }

  })());

});


// ==========================================
// VALIDARE PAGINA DESTINATIE
// ==========================================

function safePage(value) {

  if (value === "notifications") {
    return "notifications";
  }

  return ALLOWED_PAGES.includes(value)
    ? value
    : "home";

}


// ==========================================
// RECEPTIONARE NOTIFICARI PUSH
// ==========================================

self.addEventListener("push", (event) => {

  event.waitUntil((async () => {

    let payload = {};

    if (event.data) {

      try {

        const parsed = event.data.json();

        if (
          parsed &&
          typeof parsed === "object" &&
          !Array.isArray(parsed)
        ) {

          payload = parsed;

        }

      } catch (error) {

        payload = {};

      }

    }


    // Continut generic pentru protejarea
    // informatiilor familiei pe ecranul blocat.

    const title = "Masterchef Gică";

    const body =
      "Ai o notificare nouă. Deschide aplicația pentru detalii.";

    const page = safePage(payload.target_page);

    const target = new URL(
      "./",
      self.registration.scope
    );

    target.searchParams.set("page", page);


    await self.registration.showNotification(

      title,

      {

        body: body,

        icon: new URL(
          "./icons/icon-192.png",
          self.registration.scope
        ).href,

        badge: new URL(
          "./icons/icon-192.png",
          self.registration.scope
        ).href,

        lang: "ro",

        data: {
          url: target.href,
          page: page
        }

      }

    );

  })());

});


// ==========================================
// DESCHIDERE NOTIFICARE
// ==========================================

self.addEventListener("notificationclick", (event) => {

  event.notification.close();

  event.waitUntil((async () => {

    const page = safePage(
      event.notification.data?.page
    );

    const target = new URL(
      "./",
      self.registration.scope
    );

    target.searchParams.set("page", page);

    const clients = await self.clients.matchAll({

      type: "window",
      includeUncontrolled: true

    });

    for (const client of clients) {

      if (!client.url.startsWith(APP_URL)) {

        continue;

      }

      try {

        await client.focus();

        client.postMessage({

          type: "MASTERCHEF_OPEN_PAGE",
          page: page

        });

        return;

      } catch (error) {

        // Daca fereastra nu poate fi folosita,
        // incercam urmatoarea.

      }

    }

    await self.clients.openWindow(target.href);

  })());

});


// ==========================================
// COMUNICARE CU APLICATIA
// ==========================================

self.addEventListener("message", (event) => {

  const data = event.data;

  if (!data || typeof data !== "object") return;

  if (data.type === "GET_VERSION") {

    event.source?.postMessage({

      type: "MASTERCHEF_VERSION",
      version: APP_VERSION

    });

  }

  if (data.type === "SKIP_WAITING") {

    event.waitUntil(self.skipWaiting());

  }

});
