// Test-only stand-in for the artifact runtime (db / assets / downloads), injected by Playwright. NOT part of the published page.
(() => {
  const store = window.__store = {}; const subs = [];
  const notify = () => subs.forEach((s) => s());
  const snapDoc = (p) => ({ id: p.split("/").pop(), exists: p in store, data: () => store[p] && JSON.parse(JSON.stringify(store[p])), metadata: { fromCache: false } });
  const db = {
    doc(p) { return { path: p, get: async () => snapDoc(p), set: async (d) => { store[p] = JSON.parse(JSON.stringify(d)); notify(); }, update: async (d) => { if (!(p in store)) throw { code: "invalid_argument" }; Object.assign(store[p], JSON.parse(JSON.stringify(d))); notify(); },
      onSnapshot(cb) { const f = () => cb(snapDoc(p)); subs.push(f); setTimeout(f, 0); return () => subs.splice(subs.indexOf(f), 1); } }; },
    collection(c) { const docs = () => Object.keys(store).filter((k) => k.startsWith(c + "/") && k.split("/").length === 2).map(snapDoc); return { onSnapshot(cb) { const f = () => cb({ docs: docs() }); subs.push(f); setTimeout(f, 0); return () => subs.splice(subs.indexOf(f), 1); } }; } };
  window.__uploads = [];
  const assets = { async upload(b) { const id = "a" + window.__uploads.length; window.__uploads.push(b.size); return { id, url: "/_blob/" + id, sizeBytes: b.size, contentType: b.type }; } };
  window.__saved = [];
  const downloads = { async save(r) { window.__saved.push(r.filename); return { status: "saved" }; } };
  window.claude = { use: async (n) => ({ db, assets, downloads })[n] || null };
})();
