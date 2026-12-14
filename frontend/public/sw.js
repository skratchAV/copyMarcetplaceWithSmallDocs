// Минимальный service worker. Кэширование/offline добавим позже (например, через Serwist).
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));
self.addEventListener("fetch", () => {});
