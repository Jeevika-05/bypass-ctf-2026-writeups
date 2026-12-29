// Cross Talk: unauthenticated modes for every derived key, plus Salsa20/XSalsa20 (NaCl) and EVP_BytesToKey
const fs = require('fs'), path = require('path'), c = require('crypto');
// reuse the key set built by crack.js (everything above its first search pass)
const src = fs.readFileSync(path.join(__dirname, 'crack.js'), 'utf8').split('function aead(')[0];
eval(src + `
const flagish = o => { const s = o.toString('latin1'); if (s.includes('BYPASS')) return 'flag';
  const p = [...o].filter(v => v >= 32 && v < 127).length / o.length; return p > 0.75 ? 'printable' : null; };
const report = (l, o) => { const w = o && flagish(o); if (w) console.log('HIT', w, l, JSON.stringify(o.toString('latin1').slice(0, 300))); };
const dec = (alg, k, iv, d) => { const x = c.createDecipheriv(alg, k, iv); x.setAutoPadding(false); return Buffer.concat([x.update(d), x.final()]); };

// EVP_BytesToKey (openssl enc / CryptoJS) with and without a salt taken from the blob
for (const n of ['low', 'high', 'lowhex', 'LOWHEX']) for (const md of ['md5', 'sha1', 'sha256'])
  for (const [sn, salt, body] of [['none', Buffer.alloc(0), blob], ['b8', blob.subarray(0, 8), blob.subarray(8)],
       ['b8skip16', blob.subarray(8, 16), blob.subarray(16)]]) {
    let m = Buffer.alloc(0), d = Buffer.alloc(0);
    while (m.length < 48) { d = H(md, Buffer.concat([d, seeds[n], salt])); m = Buffer.concat([m, d]); }
    for (const kl of [16, 32]) {
      const k = m.subarray(0, kl), iv = m.subarray(kl, kl + 16), b = body.subarray(0, body.length >> 4 << 4);
      for (const mode of ['cbc', 'ctr', 'cfb', 'ofb']) report(\`evp \${n} \${md} \${sn} \${kl} \${mode}\`, dec(\`aes-\${kl * 8}-\${mode}\`, k, iv, b));
    }
  }
console.log('evp done');

const zero = Buffer.alloc(16);
for (const [name, key] of keys.values()) {
  const bits = key.length * 8, ecb = dec('aes-' + bits + '-ecb', key, null, blob);
  report('ecb ' + name, ecb);
  report('cbc prev-block ' + name, Buffer.from(ecb.subarray(16).map((v, i) => v ^ blob[i])));
  for (const off of [8, 16]) { // header of 8 or 16 bytes before the IV
    const b = blob.subarray(off + 16, off + 16 + ((512 - off - 16) >> 4 << 4));
    report('cbc h' + off + ' ' + name, dec('aes-' + bits + '-cbc', key, blob.subarray(off, off + 16), b));
  }
  for (const m of ['ctr', 'cfb', 'ofb']) {
    report(m + ' first16 ' + name, dec('aes-' + bits + '-' + m, key, blob.subarray(0, 16), blob.subarray(16)));
    report(m + ' zero ' + name, dec('aes-' + bits + '-' + m, key, zero, blob));
  }
  report('rc4-like xor sha ' + name, Buffer.from(blob.map((v, i) => v ^ H('sha256', key)[i % 32])));
}
console.log('block modes done');
`);

// Salsa20 family
const rot = (v, n) => ((v << n) | (v >>> (32 - n))) >>> 0;
function rounds(x) {
  const q = (a, b, cc, d) => { x[b] ^= rot((x[a] + x[d]) >>> 0, 7); x[cc] ^= rot((x[b] + x[a]) >>> 0, 9);
    x[d] ^= rot((x[cc] + x[b]) >>> 0, 13); x[a] ^= rot((x[d] + x[cc]) >>> 0, 18); };
  for (let i = 0; i < 10; i++) { q(0,4,8,12); q(5,9,13,1); q(10,14,2,6); q(15,3,7,11); q(0,1,2,3); q(5,6,7,4); q(10,11,8,9); q(15,12,13,14); }
  return x;
}
const sigma = Buffer.from('expand 32-byte k'), tau = Buffer.from('expand 16-byte k');
function state(key, n16) {
  const k = key.length === 32 ? key : Buffer.concat([key, key]), s = key.length === 32 ? sigma : tau;
  const w = (b, i) => b.readUInt32LE(4 * i);
  return Uint32Array.from([w(s,0), w(k,0), w(k,1), w(k,2), w(k,3), w(s,1), w(n16,0), w(n16,1), w(n16,2), w(n16,3), w(s,2), w(k,4), w(k,5), w(k,6), w(k,7), w(s,3)]);
}
function salsa(key, n8, len) {
  const out = Buffer.alloc(Math.ceil(len / 64) * 64);
  for (let b = 0; b * 64 < len; b++) {
    const n = Buffer.alloc(16); n8.copy(n, 0, 0, 8); n.writeUInt32LE(b, 8);
    const s = state(key, n), x = rounds(s.slice());
    for (let i = 0; i < 16; i++) out.writeUInt32LE((x[i] + s[i]) >>> 0, 64 * b + 4 * i);
  }
  return out;
}
function hsalsa(key, n16) { const x = rounds(state(key, n16)), o = Buffer.alloc(32);
  [0,5,10,15,6,7,8,9].forEach((j, i) => o.writeUInt32LE(x[j] >>> 0, 4 * i)); return o; }
const blob = fs.readFileSync(path.join(__dirname, 'dump.bin'));
const pcap = fs.readFileSync(path.join(__dirname, 'capture.pcap'));
const ids = [...Array(16)].map((_, i) => pcap.readUInt16BE(24 + 128 * i + 58));
const low = Buffer.from(ids.map(i => i & 255)), high = Buffer.from(ids.map(i => i >> 8));
const x = (a, ks) => Buffer.from(a.map((v, i) => v ^ ks[i]));
const show = (l, o) => { const s = o.toString('latin1'); if (/BYPASS|^[ -~]{16}/.test(s)) console.log('HIT', l, JSON.stringify(s.slice(0, 300))); };
const ks = [low, high, c.createHash('sha256').update(low).digest(), c.createHash('sha256').update(high).digest(),
  Buffer.concat([low, low]), Buffer.concat([high, low]), Buffer.concat([low, high])];
for (const [j, key] of ks.entries()) {
  if (key.length === 32) {
    // SecretBox: nonce24 | mac16 | ct  (keystream starts 32 bytes into the XSalsa20 stream)
    const nonce = blob.subarray(0, 24), sub = hsalsa(key, nonce.subarray(0, 16));
    const s = salsa(sub, nonce.subarray(16), 600);
    show('secretbox key' + j, x(blob.subarray(40), s.subarray(32)));
    show('xsalsa20 key' + j, x(blob.subarray(24), s));
  }
  show('salsa20 n=first8 key' + j, x(blob.subarray(8), salsa(key, blob.subarray(0, 8), 600)));
  show('salsa20 n=zero key' + j, x(blob, salsa(key, Buffer.alloc(8), 600)));
}
console.log('salsa done');
