// Check solve.py against Node's real AES-GCM, using random keys that we know.
// Usage: node selftest.js
const crypto = require('crypto');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');

const real = JSON.parse(fs.readFileSync(path.join(__dirname, 'transmissions (1).json')));
const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'gcm-')), 't.json');
let ok = 0;

for (let i = 0; i < 5; i++) {
  const key = crypto.randomBytes(16);
  const nonce = crypto.randomBytes(12);
  const seal = (aad, pt) => {
    const c = crypto.createCipheriv('aes-128-gcm', key, nonce);
    c.setAAD(aad);
    const ct = Buffer.concat([c.update(pt), c.final()]);
    return [ct, c.getAuthTag()];
  };
  const [ct1, tag1] = seal(Buffer.alloc(0), crypto.randomBytes(16));
  const [ct2, tag2] = seal(Buffer.alloc(0), crypto.randomBytes(16));
  const aad = Buffer.from(real.target_aad, 'hex');
  const [ct, tag] = seal(aad, crypto.randomBytes(real.target_ct.length / 2));
  fs.writeFileSync(tmp, JSON.stringify({
    aad1: '', ct1: ct1.toString('hex'), tag1: tag1.toString('hex'),
    aad2: '', ct2: ct2.toString('hex'), tag2: tag2.toString('hex'),
    target_aad: aad.toString('hex'), target_ct: ct.toString('hex'),
  }));
  const out = execFileSync('python', ['-I', path.join(__dirname, 'solve.py'), tmp]).toString();
  if (out.includes(`BYPASS_CTF{${tag.toString('hex')}}`)) ok++;
}
fs.rmSync(path.dirname(tmp), { recursive: true });
console.log(`${ok}/5 forged tags match Node's AES-GCM`);
