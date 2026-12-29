const fs=require('fs'),crypto=require('crypto'),zlib=require('zlib');
const blob=fs.readFileSync('dump.bin');
const low=Buffer.from('3285e642a1affbbb46ffa9749cebe34a','hex');
const hi=Buffer.from('USE_THE_LOW_IDS!','ascii');
const hexstr=Buffer.from('3285e642a1affbbb46ffa9749cebe34a','ascii'); //32
const idsFull=Buffer.from('5532538545e65f4254a148af45fb5fbb4c464fff57a95f74499c44eb53e3214a','hex');//32
const Z16=Buffer.alloc(16);

const magics={'504b0304':'zip','89504e47':'png','1f8b':'gzip','425a68':'bz2','fd377a585a00':'xz','25504446':'pdf','474946':'gif'};
function decomp(b){const r=[['raw',b]];for(const[n,f]of[['zlib',zlib.inflateSync],['gz',zlib.gunzipSync],['rawinf',zlib.inflateRawSync],['br',zlib.brotliDecompressSync]]){try{r.push([n,f(b)])}catch(e){}}return r;}
function scan(label,pt){if(!pt||!pt.length)return;for(const[tag,o]of decomp(pt)){const s=o.toString('latin1');const sl=s.toLowerCase();
  if(sl.includes('bypass')||sl.includes('flag{')){const i=sl.includes('bypass')?sl.indexOf('bypass'):sl.indexOf('flag{');console.log('*** HIT',label,tag,JSON.stringify(s.slice(i,i+90)));return true;}
  for(const m in magics)if(o.slice(0,m.length/2).toString('hex')===m)console.log('  MAGIC',magics[m],label,tag);
  let p=0;for(const c of o)if(c>=32&&c<127)p++;if(tag!=='raw'&&p/o.length>0.9&&o.length>8)console.log('  printable',label,tag,JSON.stringify(s.slice(0,80)));}}

function aes(bits,key,mode,ivs){
  for(const [ivn,iv] of ivs){
    for(const dir of ['dec','enc']){
      if((mode==='ctr'||mode==='cfb'||mode==='ofb')&&dir==='enc')continue; //same as dec for keystream
      const name=`aes-${bits}-${mode}`;
      for(const [ln,ct] of [['whole',blob],['split',blob.slice(16)]]){
        if(mode==='ecb'&&ln==='split')continue;
        try{const f=dir==='dec'?crypto.createDecipheriv:crypto.createCipheriv;
          const c=f(name,key,mode==='ecb'?null:iv);c.setAutoPadding(false);
          scan(`${bits}/${mode}/${dir}/iv=${ivn}/${ln}`,Buffer.concat([c.update(ct),c.final()]));}catch(e){}
      }
    }
  }
}
const ivs=[['zero',Z16],['hi',hi],['low',low],['blob',blob.slice(0,16)]];
aes(128,low,'cbc',ivs);aes(128,low,'ctr',ivs);aes(128,low,'cfb',ivs);aes(128,low,'ofb',ivs);aes(128,low,'ecb',[['-',Z16]]);
for(const [kn,k] of [['lowdup',Buffer.concat([low,low])],['hexstr',hexstr],['idsFull',idsFull],['low+hi',Buffer.concat([low,hi])],['hi+low',Buffer.concat([hi,low])]]){
  for(const m of ['cbc','ctr','cfb','ofb']) aes(256,k,m,ivs);
  aes(256,k,'ecb',[['-',Z16]]);
  // chacha20: 32-byte key, 16-byte iv
  for(const [nn,nonce] of [['zero',Z16],['hi',hi],['blob',blob.slice(0,16)],['blob4+12',Buffer.concat([Buffer.alloc(4),blob.slice(0,12)])]]){
    for(const [ln,ct] of [['whole',blob],['split',blob.slice(16)]]){
      try{const d=crypto.createDecipheriv('chacha20',k,nonce);scan(`cc20/${kn}/iv=${nn}/${ln}`,Buffer.concat([d.update(ct),d.final()]));}catch(e){}
    }
  }
}
console.log('done');
