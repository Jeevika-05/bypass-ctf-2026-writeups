// crosstalk: decrypt dump.bin with the key from the DNS low-ID bytes,
// trying decompression after each decryption (the piece earlier passes missed).
const fs = require('fs');
const crypto = require('crypto');
const zlib = require('zlib');

const blob = fs.readFileSync('dump.bin');
const keyHex = '3285e642a1affbbb46ffa9749cebe34a';
const K16 = Buffer.from(keyHex, 'hex');                 // raw low bytes (AES-128)
const K32hex = Buffer.from(keyHex, 'ascii');            // 32-char hex string (AES-256)
const K32dup = Buffer.concat([K16, K16]);               // low bytes x2 (AES-256)
// full 32 bytes of the 16 transaction IDs (big-endian), high+low interleaved
const idsFull = Buffer.from('5532538545e65f4254a148af45fb5fbb4c464fff57a95f74499c44eb53e3214a','hex');

function decompressTries(buf) {
  const outs = [['raw', buf]];
  const fns = {zlib: zlib.inflateSync, gzip: zlib.gunzipSync, raw: zlib.inflateRawSync,
               brotli: zlib.brotliDecompressSync};
  for (const [name, fn] of Object.entries(fns)) {
    try { outs.push(['+'+name, fn(buf)]); } catch(e){}
  }
  return outs;
}
function printableRatio(buf){let p=0;for(const c of buf)if(c>=32&&c<127||c===9||c===10||c===13)p++;return p/buf.length;}

function check(label, pt) {
  if (!pt || !pt.length) return;
  for (const [tag, out] of decompressTries(pt)) {
    const s = out.toString('latin1');
    const idx = s.indexOf('BYPASS');
    if (idx !== -1) { console.log('*** HIT', label, tag, '->', s.slice(idx, idx+80)); return true; }
    if (printableRatio(out) > 0.95 && out.length > 8 && tag !== 'raw')
      console.log('  printable', label, tag, JSON.stringify(s.slice(0,80)));
  }
  return false;
}

const keys = {K16, K32hex, K32dup, idsFull};
const ivZero = Buffer.alloc(16);

for (const [kn, key] of Object.entries(keys)) {
  const is16 = key.length === 16, is32 = key.length === 32;
  // layouts: whole blob, or blob[:16]=IV + blob[16:]=ct
  const layouts = [['whole', ivZero, blob], ['whole/ivKey', key.slice(0,16), blob],
                   ['split', blob.slice(0,16), blob.slice(16)]];
  for (const [ln, iv, ct] of layouts) {
    const modes = [];
    if (is16) modes.push('aes-128-cbc','aes-128-ctr','aes-128-cfb','aes-128-ofb','aes-128-ecb');
    if (is32) modes.push('aes-256-cbc','aes-256-ctr','aes-256-cfb','aes-256-ofb','aes-256-ecb');
    for (const m of modes) {
      try {
        const useIv = m.endsWith('ecb') ? null : iv;
        const d = crypto.createDecipheriv(m, key, useIv);
        d.setAutoPadding(false);
        let pt = Buffer.concat([d.update(ct), d.final()]);
        check(`${kn}/${ln}/${m}`, pt);
      } catch(e){}
    }
  }
  // chacha20 needs 32-byte key, 16-byte iv (4 counter + 12 nonce) in node
  if (is32) {
    for (const [ln, nonce, ct] of [['whole', Buffer.alloc(16), blob],
                                   ['split', Buffer.concat([Buffer.alloc(4), blob.slice(0,12)]), blob.slice(16)]]) {
      try {
        const d = crypto.createDecipheriv('chacha20', key, nonce);
        let pt = Buffer.concat([d.update(ct), d.final()]);
        check(`${kn}/${ln}/chacha20`, pt);
      } catch(e){}
    }
  }
  // rc4 (legacy)
  try {
    const d = crypto.createDecipheriv('rc4', key, '');
    check(`${kn}/rc4`, Buffer.concat([d.update(blob), d.final()]));
  } catch(e){}
}
console.log('done');
