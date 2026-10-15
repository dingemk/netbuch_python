import { serviceWorkerFetchListener } from "./vendor/sync-message/index.js";

self.addEventListener("install", event => event.waitUntil(self.skipWaiting()));
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));
self.addEventListener("fetch", serviceWorkerFetchListener());
