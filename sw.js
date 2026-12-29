// The web launcher's service worker. It does what the game window's host does on
// desktop (internal/host): it serves a playing cart's files, and keeps the game's saves.
//
// A cart plays in a frame at <scope>play/<id>/. Its files are in the cache
// "pngcart-play:<id>", put there by cart-worker.js when the cart is opened, with their
// headers (Content-Type and the cart's Content-Security-Policy). Under __cart/ are:
//
//   __cart/shim.js   the script every page loads first: the game's saves, then the
//                    code that replaces localStorage with them (see host.Shim)
//   __cart/storage   the shim PUTs the saves here after every change
//
// Saves are kept per game ID in the cache "pngcart-saves", so they outlive the cart.
// Each carries the time it was written, in Unix milliseconds, in its X-Saved-At header:
// the launcher compares it with the save kept inside the cart file (see web.js).
//
// It also keeps a copy of the launcher's own files, so the launcher opens offline.

const ns = new URL(self.location.href).searchParams.get('ns') || '';
const suffix = ns ? `-${ns}` : '';
const SHELL = `pngcart-shell${suffix}`;
const SAVES = `pngcart-saves${suffix}`;
const playCache = id => `pngcart-play${suffix}:${id}`;
const MAX_SAVE = 10 << 20;

const scope = new URL(self.registration.scope);
const playRoot = scope.pathname + 'play/';
const saveURL = id => `${scope.href}__saves/${id}`;

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (url.origin !== location.origin) return;
  if (url.pathname.startsWith(playRoot)) e.respondWith(servePlay(e, url));
  else e.respondWith(route(e, url));
});

// gameOf returns the ID of the game a URL belongs to, or ''.
function gameOf(href) {
  let u;
  try { u = new URL(href); } catch (err) { return ''; }
  if (u.origin !== location.origin || !u.pathname.startsWith(playRoot)) return '';
  return u.pathname.slice(playRoot.length).split('/')[0];
}

// asker returns the ID of the game whose page (or worker) made a request, or ''.
async function asker(e) {
  const id = gameOf(e.request.referrer);
  if (id || !e.clientId) return id;
  const client = await self.clients.get(e.clientId); // a page can ask not to send its referrer
  return client ? gameOf(client.url) : '';
}

// route answers a request outside play/. One made by a game is for a file of its cart
// named from the site's root ("/assets/app.js", as many builds write it), so it is sent
// to that file's place under play/<id>/. Anything else is the launcher's own.
async function route(e, url) {
  const id = await asker(e);
  if (id) return Response.redirect(playRoot + id + url.pathname + url.search, 307);
  return shell(e.request);
}

// shell serves the launcher from the network, keeping a copy for when there is none.
//
// It asks the server every time (no-cache), which answers "not modified" when the file
// is the same. Hosts like GitHub Pages let a browser keep a file for minutes without
// asking: after an update, a page would then run with the cart worker and cart code of
// the build before, whose names don't change, and fail on what they don't have yet.
// Pages are asked again too: a kept index.html names the hashed assets of the build
// before, which the new deploy no longer has, and the launcher opens without its styles.
// (A navigation request can't be copied with a new cache mode, so it is asked by URL.)
async function shell(request) {
  if (request.method !== 'GET') return fetch(request);
  const cache = await caches.open(SHELL);
  try {
    const res = await fetch(request.mode === 'navigate'
      ? new Request(request.url, { cache: 'no-cache', credentials: 'same-origin', redirect: 'manual' })
      : new Request(request, { cache: 'no-cache' }));
    if (res.ok && res.type === 'basic') cache.put(request, res.clone()).catch(() => { });
    return res;
  } catch (err) {
    const hit = await cache.match(request, { ignoreSearch: request.mode === 'navigate' })
      || (request.mode === 'navigate' && await cache.match(scope.href));
    if (hit) return hit;
    throw err;
  }
}

const text = (status, msg) => new Response(msg, { status, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });

async function servePlay(e, url) {
  const request = e.request;
  const rest = url.pathname.slice(playRoot.length);
  const cut = rest.indexOf('/');
  if (cut < 0) return Response.redirect(url.pathname + '/' + url.search, 307); // play/<id>
  const id = rest.slice(0, cut);
  let name;
  try { name = rest.slice(cut + 1).split('/').map(decodeURIComponent).join('/'); }
  catch (err) { return text(400, 'bad path'); }
  const prefix = playRoot + id + '/';

  if (name === '__cart/storage') return saveStore(e, id);
  if (request.method !== 'GET' && request.method !== 'HEAD') return text(405, 'method not allowed');
  if (!await caches.has(playCache(id))) return text(404, 'This cart is not playing. Start it from the launcher.');
  const cache = await caches.open(playCache(id));
  if (name === '__cart/shim.js') return shim(cache, prefix, id);
  if (name === '__cart/dlcs.json') {
    const res = await cache.match(prefix + '__cart/dlcs.json');
    return res || new Response('[]', { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
  }
  if (name.startsWith('__cart/')) return text(404, 'not found');

  const at = n => cache.match(prefix + n.split('/').map(encodeURIComponent).join('/'));
  name = name.replace(/\/+$/, '');
  let res;
  if (name === '') {
    const entry = await cache.match(prefix + '__cart/entry');
    res = entry && await at(await entry.text());
  } else {
    res = await at(name) || await at(name + '/index.html');
  }
  if (!res) return text(404, 'not found');
  const range = request.headers.get('Range');
  return range ? slice(res, range) : res;
}

// slice answers a Range request (audio and video ask for these) from a whole response.
async function slice(res, range) {
  const m = /^bytes=(\d*)-(\d*)$/.exec(range.trim());
  if (!m || (!m[1] && !m[2])) return res;
  const blob = await res.blob(), size = blob.size;
  let start, end;
  if (m[1] === '') { start = Math.max(0, size - Number(m[2])); end = size - 1; }
  else { start = Number(m[1]); end = m[2] === '' ? size - 1 : Math.min(Number(m[2]), size - 1); }
  const headers = new Headers(res.headers);
  if (start >= size || start > end) {
    headers.set('Content-Range', `bytes */${size}`);
    return new Response(null, { status: 416, headers });
  }
  headers.set('Content-Range', `bytes ${start}-${end}/${size}`);
  headers.set('Content-Length', String(end - start + 1));
  return new Response(blob.slice(start, end + 1), { status: 206, headers });
}

async function loadStore(id) {
  const res = await (await caches.open(SAVES)).match(saveURL(id));
  try { return res ? await res.json() : {}; } catch (err) { return {}; }
}

// shim is the saved data and mounted DLCs followed by the script that turns them into localStorage and window.pngcart.
async function shim(cache, prefix, id) {
  const body = await cache.match(prefix + '__cart/shim');
  if (!body) return text(404, 'not found');
  let dlcsJSON = '[]';
  const dlcsRes = await cache.match(prefix + '__cart/dlcs.json');
  if (dlcsRes) { try { dlcsJSON = await dlcsRes.text(); } catch {} }
  const js = `self.__cartSave = ${JSON.stringify(await loadStore(id))};\nself.__cartDLCs = ${dlcsJSON};\n${await body.text()}`;
  return new Response(js, { headers: { 'Content-Type': 'text/javascript; charset=utf-8', 'Cache-Control': 'no-store' } });
}

async function saveStore(e, id) {
  const request = e.request;
  if (request.method !== 'PUT') return text(405, 'method not allowed');
  // Only a page of this game may write its saves.
  if (await asker(e) !== id) return text(403, 'forbidden');
  const body = await request.text();
  if (body.length > MAX_SAVE) return text(413, 'save data too large');
  let store;
  try { store = JSON.parse(body); } catch (err) { store = null; }
  if (!store || typeof store !== 'object' || Array.isArray(store)) return text(400, 'bad save data');
  await (await caches.open(SAVES)).put(saveURL(id), new Response(body, {
    headers: { 'Content-Type': 'application/json', 'X-Saved-At': String(Date.now()) },
  }));
  return new Response(null, { status: 204 });
}
