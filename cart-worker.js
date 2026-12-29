// The web launcher's cart worker: it runs the Go cart code (cart.wasm, built from
// cmd/cartwasm) off the page's thread, since opening or packing a large cart takes a while.
//
// The page posts { id, op, args } and gets back { id, result } or { id, error }.
// Byte arrays cross as Uint8Arrays and are transferred, not copied.
importScripts('wasm_exec.js');

const ready = (async () => {
  const go = new Go();
  const res = await fetch('cart.wasm');
  if (!res.ok) throw new Error(`can't load the cart code (${res.status})`);
  // Not instantiateStreaming: some static hosts don't serve .wasm as application/wasm.
  const { instance } = await WebAssembly.instantiate(await res.arrayBuffer(), go.importObject);
  go.run(instance); // returns once the program waits for calls
  if (!self.pngcartGo) throw new Error('the cart code did not start');
})();

// call runs one of the Go functions and throws its error.
function call(name, ...args) {
  const r = self.pngcartGo[name](...args);
  if (r.error) throw new Error(r.error);
  return r;
}

// A file's URL in the play cache. The service worker builds the same one from a request.
const fileURL = (prefix, name) => prefix + name.split('/').map(encodeURIComponent).join('/');

const ops = {
  // info describes a cart for the library.
  info({ cart }) {
    const r = call('info', cart);
    return { manifest: JSON.parse(r.manifest), locked: r.locked, files: r.files, unpacked: r.unpacked };
  },

  // play opens a cart and puts its files in the cache the service worker serves
  // prefix from. cache is deleted first, so a cart never plays an older version's files.
  // keys are the key carts that may open a cart locked to a key.
  // dlcs is an optional array of { cart, password, keys } to mount alongside the game.
  async play({ cart, password, prefix, cache, keys, dlcs }) {
    const r = call('play', cart, password, prefix, keys || null);
    const manifest = JSON.parse(r.manifest);
    await caches.delete(cache);
    const c = await caches.open(cache);
    const put = (name, body, type) => {
      const headers = { 'Cache-Control': 'no-cache', 'Content-Length': String(body.byteLength ?? body.length) };
      if (type) headers['Content-Type'] = type;
      if (r.csp) headers['Content-Security-Policy'] = r.csp;
      return c.put(fileURL(prefix, name), new Response(body, { headers }));
    };
    const jobs = [];
    for (let i = 0; i < r.names.length; i++) jobs.push(put(r.names[i], r.files[i], r.types[i]));
    const dlcList = [];
    for (const d of (dlcs || [])) {
      const dr = call('dlc', d.cart, d.password || '', prefix, d.keys || null);
      const info = JSON.parse(dr.info);
      dlcList.push(info);
      for (let i = 0; i < dr.names.length; i++) {
        jobs.push(put(`__dlc/${info.id}/${dr.names[i]}`, dr.files[i], dr.types[i]));
      }
    }
    // What the service worker needs besides the files: the start page, the shim, and the DLC list.
    jobs.push(c.put(prefix + '__cart/entry', new Response(manifest.entry)));
    jobs.push(c.put(prefix + '__cart/shim', new Response(r.shim)));
    jobs.push(c.put(prefix + '__cart/dlcs.json', new Response(JSON.stringify(dlcList), {
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
    })));
    await Promise.all(jobs);
    return { manifest, csp: r.csp, dlcs: dlcList };
  },

  // mountDLC hot-mounts a DLC cart into a running game's play cache.
  async mountDLC({ cart, password, keys, prefix, cache, csp }) {
    const dr = call('dlc', cart, password || '', prefix, keys || null);
    const info = JSON.parse(dr.info);
    const c = await caches.open(cache);
    const jobs = [];
    for (let i = 0; i < dr.names.length; i++) {
      const body = dr.files[i];
      const headers = { 'Cache-Control': 'no-cache', 'Content-Length': String(body.byteLength ?? body.length) };
      if (dr.types[i]) headers['Content-Type'] = dr.types[i];
      if (csp) headers['Content-Security-Policy'] = csp;
      jobs.push(c.put(fileURL(prefix, `__dlc/${info.id}/${dr.names[i]}`), new Response(body, { headers })));
    }
    let list = [];
    const cur = await c.match(prefix + '__cart/dlcs.json');
    if (cur) { try { list = await cur.json(); } catch {} }
    const idx = list.findIndex(x => x.id === info.id);
    if (idx >= 0) list[idx] = info; else list.push(info);
    jobs.push(c.put(prefix + '__cart/dlcs.json', new Response(JSON.stringify(list), {
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
    })));
    await Promise.all(jobs);
    return { dlc: info };
  },

  // unmountDLC hot-unmounts a DLC cart from a running game's play cache.
  async unmountDLC({ dlcId, prefix, cache }) {
    const c = await caches.open(cache);
    const dlcPrefix = new URL(fileURL(prefix, `__dlc/${dlcId}/`), self.location.href).href;
    const reqs = await c.keys();
    const jobs = reqs.filter(req => req.url.startsWith(dlcPrefix)).map(req => c.delete(req));
    let list = [];
    const cur = await c.match(prefix + '__cart/dlcs.json');
    if (cur) { try { list = await cur.json(); } catch {} }
    list = list.filter(x => x.id !== dlcId);
    jobs.push(c.put(prefix + '__cart/dlcs.json', new Response(JSON.stringify(list), {
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
    })));
    await Promise.all(jobs);
    return { id: dlcId };
  },

  inspect({ name, paths, datas, dlc }) {
    return JSON.parse(call('inspect', name, paths, datas, !!dlc).info);
  },

  // audio: the new audio files of a music cart, which the request's tracks name by index.
  // lock is the key cart to lock the cart to; keys, the key carts that may open old.
  pack({ request, cover, old, audio, lock, keys }) {
    const r = call('pack', JSON.stringify(request), cover || null, old || null, audio || [], lock || null, keys || null);
    return { cart: r.cart, files: r.files, manifest: JSON.parse(r.manifest) };
  },

  // tape opens a music cart for the deck: its tracks, each with its audio.
  tape({ cart, password, keys }) {
    const r = call('tape', cart, password, keys || null);
    return { tracks: JSON.parse(r.tracks).map((t, i) => ({ ...t, type: r.types[i], data: r.files[i] })) };
  },

  open({ cart, password, keys }) {
    return { manifest: JSON.parse(call('open', cart, password, keys || null).manifest) };
  },

  // lock: { pin, pairing, deviceName, rotate }, each optional (see launcher.KeyLock).
  keygen({ name, lock }) {
    const r = call('keygen', name, JSON.stringify(lock || {}));
    return { cart: r.cart, manifest: JSON.parse(r.manifest) };
  },

  // usekey checks token opens a key cart; a key that changes its lock after every use
  // comes back as cart, locked again, with the token that opens it.
  usekey({ cart, token }) {
    const r = call('usekey', cart, token || '');
    return { cart: r.cart || null, token: r.token };
  },

  relock({ cart, token, lock }) {
    const r = call('relock', cart, token || '', JSON.stringify(lock || {}));
    return { cart: r.cart, token: r.token };
  },

  challenge({ cart }) {
    return JSON.parse(call('challenge', cart).challenge);
  },

  // readsave: the save kept in the cart, { id, savedAt, data } (data is the store as
  // JSON), or null when it has none.
  readsave({ cart }) {
    const r = call('readsave', cart);
    return r.id ? { save: { id: r.id, savedAt: r.savedAt, data: r.data } } : { save: null };
  },

  // writesave keeps a save in the cart when it is newer and differs: the new cart, or
  // null when the cart is left as it was.
  writesave({ cart, id, savedAt, data }) {
    return { cart: call('writesave', cart, id, savedAt, data).cart || null };
  },

  preview({ manifest, key, image, isCart }) {
    return { png: call('preview', JSON.stringify(manifest), key, image || null, !!isCart).png };
  },
};

onmessage = async ({ data: { id, op, args } }) => {
  try {
    await ready;
    const result = await ops[op](args);
    const move = [result.cart, result.png, ...(result.tracks || []).map(t => t.data)].filter(Boolean).map(b => b.buffer);
    postMessage({ id, result }, move);
  } catch (e) {
    postMessage({ id, error: (e && e.message) || String(e) });
  }
};
