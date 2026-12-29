
"use strict";
const D=JSON.parse(document.getElementById('puzzle-data').textContent), $=id=>document.getElementById(id);
const dirs=[[-1,0],[0,1],[1,0],[0,-1]], sides=['n','e','s','w'], SIZE=20;
const initial=()=>({pieces:D.pieces.map(p=>JSON.parse(JSON.stringify(p))),positions:{},repairs:{},notebook:''});
let state=initial(),selected=state.pieces[0].id,mode='place',overlay=true;
try{const v=localStorage.getItem('broken-compass-v1');if(v){const saved=JSON.parse(v);if(saved.pieces.length===7)state=saved}}catch(e){}
const save=()=>{try{localStorage.setItem('broken-compass-v1',JSON.stringify(state))}catch(e){}};
function rotatePiece(p){return {id:p.id,h:p.w,w:p.h,cells:p.cells.map(a=>({...a,r:a.c,c:p.h-1-a.r,e:[a.e[3],a.e[0],a.e[1],a.e[2]]}))}}
function rot(r,c,k){for(let i=0;i<k;i++){const a=r;r=c;c=19-a}return [r,c]}
function rotateSelected(k){if(state.positions[selected]){message('Lift the selected piece before rotating.');return}const i=state.pieces.findIndex(p=>p.id===selected);for(let j=0;j<k;j++)state.pieces[i]=rotatePiece(state.pieces[i]);save();renderAssembly()}
function boardMap(){let b=Array(400).fill(null);for(const p of state.pieces){const pos=state.positions[p.id];if(!pos)continue;for(const a of p.cells){const r=pos.r+a.r,c=pos.c+a.c,key=r+','+c; b[r*20+c]={...a,id:p.id,r,c,s:a.s==='?'?(state.repairs[key]||'?'):a.s,scar:a.s==='?'}}}return b}
function selectedPiece(){return state.pieces.find(p=>p.id===selected)}
function message(s){$('status').textContent=s}
function cell(a,board,idx){const el=document.createElement('div');el.className='cell '+(!a?'empty':a.s==='O'?'hole':a.s==='X'?'solid':'unknown');if(a&&board&&a.id===selected)el.classList.add('selected');if(!a){el.textContent='·';return el}
const mark=document.createElement('span');mark.className='state';mark.textContent=a.s==='O'?'○':a.s==='X'?'■':'?';el.append(mark);
if(a.mark){const m=document.createElement('span');m.className='stamp';m.textContent='◆';el.append(m)}
a.e.forEach((edge,d)=>{if(!edge)return;const s=document.createElement('span');s.className='edge '+sides[d]+(edge==='F'?' frame':'');s.textContent=edge;if(board){let nr=a.r+dirs[d][0],nc=a.c+dirs[d][1];if(nr<0||nc<0||nr>=20||nc>=20)s.classList.add(edge==='F'?'good':'bad');else{let other=board[nr*20+nc];if(other)s.classList.add(edge!=='F'&&other.e[(d+2)%4]===edge?'good':'bad')}}el.append(s)});
el.title=(board?'R'+(a.r+1)+' C'+(a.c+1)+' · ':'')+(a.s==='O'?'Aperture':a.s==='X'?'Metal':'Scar')+(a.scar?' (repairable)':'');return el}
function renderAssembly(){const b=boardMap(),p=selectedPiece();$('pieces').replaceChildren();for(const q of state.pieces){let btn=document.createElement('button');btn.className='piece'+(q.id===selected?' active':'');btn.textContent=q.id;let sm=document.createElement('small');sm.textContent=q.h+' × '+q.w+(state.positions[q.id]?' · placed':' · loose');btn.append(sm);btn.onclick=()=>{selected=q.id;renderAssembly()};$('pieces').append(btn)}
$('preview').style.gridTemplateColumns='repeat('+p.w+',var(--cell))';let pc=p.cells.slice().sort((a,b)=>a.r-b.r||a.c-b.c);$('preview').replaceChildren(...pc.map(a=>cell(a,null)));
$('board').style.gridTemplateColumns='repeat(20,var(--cell))';$('board').replaceChildren(...b.map((a,i)=>{let el=cell(a,b,i);el.onclick=()=>boardClick(i);return el}));
$('placedCount').textContent=Object.keys(state.positions).length+'/7';$('repairCount').textContent=b.filter(a=>a&&a.scar&&a.s!=='?').length+'/25';$('holeCount').textContent=b.filter(a=>a&&a.s==='O').length;
$('lift').disabled=!state.positions[selected];$('left').disabled=$('right').disabled=!!state.positions[selected];$('placeMode').classList.toggle('active',mode==='place');$('repairMode').classList.toggle('active',mode==='repair');renderRadio()}
function boardClick(i){let b=boardMap(),a=b[i],r=Math.floor(i/20),c=i%20;if(mode==='repair'){if(!a||!a.scar){message('Only damaged squares can be repaired.');return}let key=r+','+c;state.repairs[key]=a.s==='?'?'O':a.s==='O'?'X':'?';message('Scar R'+(r+1)+' C'+(c+1)+' changed.');save();renderAssembly();return}
if(a){selected=a.id;message('Selected '+a.id+'. Lift it to move or rotate it.');renderAssembly();return}
if(state.positions[selected]){message('Lift the selected piece before moving it.');return}
let p=selectedPiece();if(r+p.h>20||c+p.w>20||p.cells.some(x=>b[(r+x.r)*20+c+x.c])){message('Piece would overlap the frame or another fragment.');return}
state.positions[p.id]={r,c};save();message('Placed '+p.id+' at R'+(r+1)+' C'+(c+1)+'.');renderAssembly()}
$('left').onclick=()=>rotateSelected(3);$('right').onclick=()=>rotateSelected(1);
$('lift').onclick=()=>{let p=selectedPiece(),pos=state.positions[selected];if(!pos)return;for(const a of p.cells)if(a.s==='?')delete state.repairs[(pos.r+a.r)+','+(pos.c+a.c)];delete state.positions[selected];save();message('Lifted '+selected+'. Repairs on this fragment were cleared.');renderAssembly()};
$('placeMode').onclick=()=>{mode='place';renderAssembly()};$('repairMode').onclick=()=>{mode='repair';renderAssembly()};
$('reset').onclick=()=>{if(confirm('Reset all fragment placements and repairs? The notebook will be retained.')){let notes=state.notebook;state=initial();state.notebook=notes;selected=state.pieces[0].id;mode='place';save();message('Workbench reset.');renderAssembly()}};
function scanPath(m){let a=[];if(m.startsWith('spiral')){for(let q=0;q<10;q++){let b=19-q;for(let c=q;c<=b;c++)a.push([q,c]);for(let r=q+1;r<=b;r++)a.push([r,b]);for(let c=b-1;c>=q;c--)a.push([b,c]);for(let r=b-1;r>q;r--)a.push([r,q])}if(m.endsWith('se'))a=a.map(([r,c])=>[19-r,19-c]);return a}
let col=m.startsWith('col'),snake=m.includes('snake'),se=m.endsWith('se');for(let i=0;i<20;i++)for(let j=0;j<20;j++){let k=snake&&i%2?19-j:j;let r=col?k:i,c=col?i:k;if(se){r=19-r;c=19-c}a.push([r,c])}return a}
let currentRead='';
function renderRadio(){const b=boardMap(),k=Number($('orientation').value),leaf=Number($('leaf').value),grid=D.grids[leaf],m=$('scan').value,visible=Array(400).fill(null);
b.forEach((a,i)=>{if(a){let [r,c]=rot(Math.floor(i/20),i%20,k);visible[r*20+c]=a.s}});
$('transgrid').style.gridTemplateColumns='repeat(20,var(--cell))';const nodes=[];for(let r=0;r<20;r++)for(let c=0;c<20;c++){let el=document.createElement('div'),a=visible[r*20+c];el.className='cell '+(!overlay?'plain':a==='O'?'open':a==='?'?'unresolved':'masked');el.textContent=grid[r][c];el.title='R'+(r+1)+' C'+(c+1);nodes.push(el)}$('transgrid').replaceChildren(...nodes);
currentRead=scanPath(m).filter(([r,c])=>visible[r*20+c]==='O').map(([r,c])=>grid[r][c]).join('').replaceAll('·',' ');$('readout').textContent=currentRead||'No apertures currently visible.';$('liftCount').textContent=currentRead.length+' apertures';$('overlay').textContent=overlay?'Hide overlay':'Show overlay'}
['leaf','orientation','scan'].forEach(id=>$(id).onchange=renderRadio);
$('turnCW').onclick=()=>{$('orientation').value=(Number($('orientation').value)+1)%4;renderRadio()};$('turnCCW').onclick=()=>{$('orientation').value=(Number($('orientation').value)+3)%4;renderRadio()};$('overlay').onclick=()=>{overlay=!overlay;renderRadio()};
$('notebook').value=state.notebook;$('notebook').oninput=()=>{state.notebook=$('notebook').value;save()};
$('append').onclick=()=>{if(!currentRead)return;let t=$('notebook');t.value+=(t.value?'\n':'')+currentRead;state.notebook=t.value;save();t.scrollTop=t.scrollHeight};
$('clear').onclick=()=>{if(confirm('Clear the notebook?')){$('notebook').value='';state.notebook='';save()}};
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText($('notebook').value);$('copy').textContent='Copied';setTimeout(()=>$('copy').textContent='Copy notebook',1200)}catch(e){$('notebook').select();document.execCommand('copy')}};
$('export').onclick=()=>{let url=URL.createObjectURL(new Blob([$('notebook').value],{type:'text/plain'})),a=document.createElement('a');a.href=url;a.download='field-notebook.txt';a.click();URL.revokeObjectURL(url)};
function tab(t){document.querySelectorAll('.view').forEach(v=>v.hidden=v.id!==t);document.querySelectorAll('[data-tab]').forEach(b=>b.classList.toggle('active',b.dataset.tab===t));if(t==='radio')renderRadio();if(t==='assembly')renderAssembly();window.scrollTo(0,0)}
document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>tab(b.dataset.tab));document.querySelectorAll('[data-go]').forEach(b=>b.onclick=()=>tab(b.dataset.go));
renderAssembly();
