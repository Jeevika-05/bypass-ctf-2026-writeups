// Cross Talk: authenticated-mode, salted-KDF and embedded-offset search over dump.bin
const fs = require('fs'), path = require('path'), c = require('crypto');
const pcap = fs.readFileSync(path.join(__dirname, 'capture.pcap'));
const blob = fs.readFileSync(path.join(__dirname, 'dump.bin'));
const ids = [...Array(16)].map((_, i) => pcap.readUInt16BE(24 + 128 * i + 16 + 42));
const low = Buffer.from(ids.map(i => i & 255)), high = Buffer.from(ids.map(i => i >> 8));
const decoy = Buffer.from('not_the_real_channel');
const H = (a, d) => c.createHash(a).update(d).digest();
const xor = (a, b) => Buffer.from(a.map((v, i) => v ^ b[i % b.length]));

const seeds = { low, high, lowhex: Buffer.from(low.toString('hex')), LOWHEX: Buffer.from(low.toString('hex').toUpperCase()),
  lowb64: Buffer.from(low.toString('base64')), lowrev: Buffer.from(low).reverse(), decoy,
  'low^high': xor(low, high), 'low^decoy': xor(low, decoy), 'high+low': Buffer.concat([high, low]),
  'low+high': Buffer.concat([low, high]), ids: Buffer.concat(ids.map(i => Buffer.from([i >> 8, i & 255]))) };

const keys = new Map();
const add = (n, k) => { for (const l of [16, 24, 32]) if (k.length >= l) keys.set(k.subarray(0, l).toString('hex'), [`${n}/${l}`, k.subarray(0, l)]); };
for (const [n, s] of Object.entries(seeds)) {
  add(n, s);
  for (const h of ['md5', 'sha1', 'sha256', 'sha512']) add(`${h}(${n})`, H(h, s));
}
const fast = keys.size;
// salted derivations: salt taken from the blob or from text seen in the capture
const salts = { none: Buffer.alloc(0), b8: blob.subarray(0, 8), b16: blob.subarray(0, 16), b32: blob.subarray(0, 32),
  decoy, domain: Buffer.from('example.com'), crosstalk: Buffer.from('crosstalk'), high, low };
for (const n of ['low', 'high', 'lowhex']) for (const [sn, salt] of Object.entries(salts)) {
  const p = seeds[n];
  for (const it of [1, 1000, 4096, 10000, 65536, 100000]) for (const h of ['sha1', 'sha256'])
    add(`pbkdf2-${h}-${it}(${n},${sn})`, c.pbkdf2Sync(p, salt, it, 32, h));
  add(`scrypt(${n},${sn})`, c.scryptSync(p, salt, 32));
  add(`hkdf(${n},${sn})`, Buffer.from(c.hkdfSync('sha256', p, salt, Buffer.alloc(0), 32)));
  add(`sha256(salt+${n},${sn})`, H('sha256', Buffer.concat([salt, p])));
  add(`sha256(${n}+salt,${sn})`, H('sha256', Buffer.concat([p, salt])));
}
console.log('keys:', keys.size, '(unsalted', fast + ')');

function aead(alg, key, iv, ct, tag, aad) {
  try {
    const d = c.createDecipheriv(alg, key, iv, { authTagLength: 16 });
    d.setAuthTag(tag);
    if (aad) d.setAAD(aad, alg.includes('ccm') ? { plaintextLength: ct.length } : undefined);
    const out = d.update(ct); d.final(); return out;
  } catch (e) { return null; }
}
const found = (label, out) => console.log('HIT', label, JSON.stringify(out.toString('latin1').slice(0, 300)));

// 1. AEAD layouts, every key
const layouts = [];
for (const head of [0, 8, 16, 32]) for (const n of [8, 12, 16]) {
  const b = blob.subarray(head), N = b.length;
  layouts.push([`h${head} n|ct|tag ${n}`, b.subarray(0, n), b.subarray(n, N - 16), b.subarray(N - 16)],
    [`h${head} n|tag|ct ${n}`, b.subarray(0, n), b.subarray(n + 16), b.subarray(n, n + 16)],
    [`h${head} tag|n|ct ${n}`, b.subarray(16, 16 + n), b.subarray(16 + n), b.subarray(0, 16)],
    [`h${head} ct|tag|n ${n}`, b.subarray(N - n), b.subarray(0, N - n - 16), b.subarray(N - n - 16, N - n)],
    [`h${head} ct|n|tag ${n}`, b.subarray(N - 16 - n, N - 16), b.subarray(0, N - 16 - n), b.subarray(N - 16)]);
}
layouts.push(['zero-nonce ct|tag', Buffer.alloc(12), blob.subarray(0, -16), blob.subarray(-16)],
  ['zero-nonce tag|ct', Buffer.alloc(12), blob.subarray(16), blob.subarray(0, 16)]);
for (const [name, key] of keys.values()) {
  const bits = key.length * 8;
  for (const [ln, iv, ct, tag] of layouts) {
    for (const alg of [`aes-${bits}-gcm`, `aes-${bits}-ocb`, `aes-${bits}-ccm`, 'chacha20-poly1305']) {
      if (alg === 'chacha20-poly1305' && (bits !== 256 || iv.length !== 12)) continue;
      if (alg.endsWith('ccm') && iv.length > 13) continue;
      if (alg.endsWith('ocb') && iv.length > 15) continue;
      const out = aead(alg, key, iv, ct, tag);
      if (out) found(`${alg} ${name} ${ln}`, out);
    }
  }
  // 2. encrypt-then-MAC trailer
  for (const [h, l] of [['sha256', 32], ['sha1', 20], ['sha256', 16], ['md5', 16]])
    for (const start of [0, 16]) {
      const m = c.createHmac(h, key).update(blob.subarray(start, -l)).digest().subarray(0, l);
      if (m.equals(blob.subarray(-l))) console.log('HIT hmac', h, l, start, name);
    }
}
console.log('aead/hmac pass done');

// 3. GCM record embedded anywhere (nonce|ct|tag), unsalted keys only
const basic = [...keys.values()].slice(0, fast);
for (const [name, key] of basic.filter(([n]) => /^(low|high)\/|^(md5|sha256)\((low|high|lowhex)\)\//.test(n))) {
  for (let s = 0; s < 512 - 40; s++) for (let e = s + 29; e <= 512; e++) {
    const out = aead(`aes-${key.length * 8}-gcm`, key, blob.subarray(s, s + 12), blob.subarray(s + 12, e - 16), blob.subarray(e - 16, e));
    if (out) found(`embedded gcm ${name} ${s}-${e}`, out);
  }
}
console.log('embedded pass done');

// 4. stream keystreams starting at any offset: flag prefix or a printable run
function at(label, ks) {
  for (let p = 0; p < 512 - 16; p++) {
    let i = 0;
    while (p + i < 512 && i < ks.length) { const v = blob[p + i] ^ ks[i]; if (v < 32 || v > 126) break; i++; }
    if (i >= 16) found(`${label} off=${p} run=${i}`, xor(blob.subarray(p, p + i), ks));
  }
}
for (const [name, key] of basic) {
  const bits = key.length * 8, z = Buffer.alloc(512);
  at(`xor-repeat ${name}`, Buffer.from(z.map((_, i) => key[i % key.length])));
  for (const [ivn, iv] of Object.entries({ zero: Buffer.alloc(16), low, high }))
    for (const m of ['ctr', 'ofb']) at(`${m} ${ivn} ${name}`, c.createCipheriv(`aes-${bits}-${m}`, key, iv).update(z));
}
console.log('offset pass done');

// 5. TEA / XTEA / XXTEA
const words = (b, le) => [...Array(b.length >> 2)].map((_, i) => le ? b.readUInt32LE(4 * i) : b.readUInt32BE(4 * i));
const bytes = (w, le) => { const b = Buffer.alloc(w.length * 4); w.forEach((v, i) => le ? b.writeUInt32LE(v >>> 0, 4 * i) : b.writeUInt32BE(v >>> 0, 4 * i)); return b; };
const D = 0x9e3779b9;
function tea(v0, v1, k) { let s = Math.imul(D, 32) >>> 0; for (let i = 0; i < 32; i++) {
  v1 = (v1 - ((((v0 << 4) + k[2]) ^ (v0 + s) ^ ((v0 >>> 5) + k[3])))) >>> 0;
  v0 = (v0 - ((((v1 << 4) + k[0]) ^ (v1 + s) ^ ((v1 >>> 5) + k[1])))) >>> 0; s = (s - D) >>> 0; } return [v0, v1]; }
function xtea(v0, v1, k) { let s = Math.imul(D, 32) >>> 0; for (let i = 0; i < 32; i++) {
  v1 = (v1 - ((((v0 << 4) ^ (v0 >>> 5)) + v0) ^ (s + k[(s >>> 11) & 3]))) >>> 0; s = (s - D) >>> 0;
  v0 = (v0 - ((((v1 << 4) ^ (v1 >>> 5)) + v1) ^ (s + k[s & 3]))) >>> 0; } return [v0, v1]; }
function xxtea(v, k) { const n = v.length; let s = Math.imul(6 + Math.floor(52 / n), D) >>> 0, y = v[0], z;
  while (s) { const e = (s >>> 2) & 3; for (let p = n - 1; p >= 0; p--) { z = v[p > 0 ? p - 1 : n - 1];
    const mx = ((((z >>> 5) ^ (y << 2)) + ((y >>> 3) ^ (z << 4))) ^ ((s ^ y) + (k[(p & 3) ^ e] ^ z))) >>> 0;
    y = v[p] = (v[p] - mx) >>> 0; } s = (s - D) >>> 0; } return v; }
const look = (label, out) => { const s = out.toString('latin1'); if (/BYPASS|^[ -~]{16}/.test(s)) found(label, out); };
for (const [name, key] of basic.filter(([, k]) => k.length === 16)) for (const le of [true, false]) {
  const k = words(key, le), v = words(blob, le);
  for (const [fn, f] of [['tea', tea], ['xtea', xtea]]) {
    const ecb = [], cbc = [];
    for (let i = 0; i < v.length; i += 2) { const d = f(v[i], v[i + 1], k); ecb.push(...d);
      if (i) cbc.push(d[0] ^ v[i - 2], d[1] ^ v[i - 1]); }
    look(`${fn} ecb ${le} ${name}`, bytes(ecb, le)); look(`${fn} cbc ${le} ${name}`, bytes(cbc, le));
  }
  look(`xxtea ${le} ${name}`, bytes(xxtea(v.slice(), k), le));
}
console.log('tea pass done');
