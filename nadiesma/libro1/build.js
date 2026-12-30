// Genera el PDF del libro a partir de capitulos.md. Uso: node build.js
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const K = '#111', P = '#fbf9f4';

// generador pseudoaleatorio fijo, para que el dibujo sea siempre igual
let s = 7; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
const line = (x1,y1,x2,y2,w=1,c=K) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${c}" stroke-width="${w}" stroke-linecap="round"/>`;
const rect = (x,y,w,h,f='none',sw=1.5,st=K) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${f}" stroke="${st}" stroke-width="${sw}"/>`;
const circ = (x,y,rad,f='none',sw=1.5,st=K) => `<circle cx="${x}" cy="${y}" r="${rad}" fill="${f}" stroke="${st}" stroke-width="${sw}"/>`;
const poly = (d,f='none',sw=1.5,st=K) => `<path d="${d}" fill="${f}" stroke="${st}" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round"/>`;
const rain = n => Array.from({length:n},()=>{const x=r()*400,y=r()*260;return line(x,y,x-5,y+14,.5)}).join('');
const hatch = (x,y,w,h,g=6) => { let o=''; for(let i=-h;i<w;i+=g){const a=Math.max(i,0),b=Math.min(i+h,w); if(b>a) o+=line(x+a,y+(a-i),x+b,y+(b-i),.6);} return o; };
const lantern = (x,y,k=1) => Array.from({length:18},(_,i)=>{const a=i*Math.PI/9;return line(x+Math.cos(a)*15*k,y+Math.sin(a)*15*k,x+Math.cos(a)*(24+(i%2)*9)*k,y+Math.sin(a)*(24+(i%2)*9)*k,.8)}).join('')
  + rect(x-7*k,y-9*k,14*k,18*k,P) + poly(`M${x-9*k} ${y-9*k} L${x} ${y-17*k} L${x+9*k} ${y-9*k} Z`,K) + circ(x,y+1,3*k,K);
const kid = (x,y,k=1,f=K) => `<g transform="translate(${x} ${y}) scale(${k})">${circ(0,-52,10,f)}${poly('M-9 -40 Q0 -45 9 -40 L13 -12 L-13 -12 Z',f)}${poly('M-6 -12 L-8 8 M6 -12 L8 8 M-9 -36 L-19 -18 M9 -36 L19 -18','none',4,f===K?K:'#777')}</g>`;
const tall = (x,y) => `<g transform="translate(${x} ${y})">${poly('M-9 0 L-4 -70 L-14 -72 L-8 -140 Q0 -150 8 -140 L14 -72 L4 -70 L9 0 L3 0 L0 -60 L-3 0 Z',K)}${circ(0,-156,10,K)}${rect(-17,-168,34,4,K)}${rect(-10,-184,20,17,K)}${line(16,-120,48,-12,3)}${Array.from({length:13},(_,i)=>line(48,-12,32+i*3.5,22-(i%3)*3,1.1)).join('')}</g>`;
const plate = (x,y,edge) => `<ellipse cx="${x}" cy="${y}" rx="52" ry="20" fill="${P}" stroke="${K}" stroke-width="2"/><ellipse cx="${x}" cy="${y}" rx="34" ry="12" fill="none" stroke="${K}" stroke-width="${edge}"/>`;
const city = (base, seedn) => { s = seedn; let o=''; for(let x=8;x<392;){ const w=22+r()*30,h=40+r()*120,t=(r()-.5)*7;
    let g=rect(x,base-h,w,h,P)+poly(`M${x-4} ${base-h} L${x+w/2} ${base-h-12-r()*28} L${x+w+4} ${base-h} Z`,K);
    for(let yy=base-h+9;yy<base-12;yy+=17) for(let xx=x+5;xx<x+w-8;xx+=11) g+=rect(xx,yy,5,8,r()>.6?K:'none',.8);
    if(r()>.5) g+=hatch(x,base-h,w*.35,h,5);
    o+=`<g transform="rotate(${t} ${x+w/2} ${base})">${g}</g>`; x+=w+3; } return o; };
const roots = () => Array.from({length:22},()=>{const x=r()*400,l=15+r()*55;return poly(`M${x} 0 q ${r()*20-10} ${l/2} ${r()*16-8} ${l}`,'none',.6+r()*1.6)}).join('');

const ART = {
  platos: () => rect(150,18,100,88,P,2)+rain(0)+Array.from({length:40},()=>{const x=153+r()*94,y=20+r()*72;return line(x,y,x-4,y+11,.6)}).join('')+line(200,18,200,106,2)+line(150,62,250,62,2)
    + poly('M20 150 L380 150 L400 235 L0 235 Z',P,2)+plate(80,186,1.5)+plate(320,186,6)+plate(200,205,1.5)+poly('M188 190 l14 12 l-6 3 l13 15','none',1.8)
    + rect(182,132,36,26,P)+[190,200,210].map(x=>line(x,132,x+2,116,2)+circ(x+2,111,3,K)).join('')+hatch(0,236,400,22),
  foto: () => rect(60,20,280,220,P,3)+rect(74,34,252,170,'none',1)+line(74,150,326,150)+circ(284,66,17)+Array.from({length:8},(_,i)=>poly(`M${80+i*31} ${165+(i%3)*11} q 9 -7 18 0`,'none',.8)).join('')
    + kid(120,168,1.45)+kid(265,168,1.75)+`<g transform="translate(193 168)" stroke-dasharray="4 4">${circ(0,-52,10)}${poly('M-9 -40 Q0 -45 9 -40 L13 -12 L-13 -12 Z')}${poly('M-6 -12 L-8 8 M6 -12 L8 8')}</g>`+`<ellipse cx="193" cy="185" rx="26" ry="7" fill="${K}"/>`,
  puerta: () => [20,70,120].map(y=>[0,285].map(x=>line(x,y+38,x+115,y+38,2)+Array.from({length:4},(_,i)=>rect(x+6+i*27,y+14+(i%2)*8,20,24-(i%2)*8,i%3?P:K)+rect(x+12+i*27,y+38,9,6,P,.8)).join('')).join('')).join('')
    + poly('M145 245 L145 90 Q200 30 255 90 L255 245 Z',K,3)+poly('M155 245 L155 95 Q200 48 245 95 L245 245','none',1,P)+rect(183,150,34,5,P,0)+rect(166,104,68,22,P)+`<text x="200" y="119" font-size="11" text-anchor="middle" font-family="serif" fill="${K}">NADIESMA</text>`+line(0,246,400,246,2)+kid(82,236,1.2),
  ciudad: () => roots()+city(232,41)+line(0,232,400,232,2)+hatch(0,234,400,24),
  frascos: () => [70,140,210].map((y,j)=>line(20,y,380,y,3)+Array.from({length:7},(_,i)=>{const x=34+i*50,h=36+((i+j)%3)*9;return rect(x,y-h,30,h,'none',1.4)+rect(x+4,y-h-7,22,7,K)+circ(x+15,y-h/2-2,3.5,K)+Array.from({length:8},(_,q)=>{const a=q*Math.PI/4;return line(x+15+Math.cos(a)*6,y-h/2-2+Math.sin(a)*6,x+15+Math.cos(a)*11,y-h/2-2+Math.sin(a)*11,.6)}).join('')}).join('')).join('')+hatch(20,214,360,32),
  puente: () => { let o=city(150,93).replace(/stroke-width="[\d.]+"/g,'stroke-width=".5"'); o=`<g opacity=".28">${o}</g>`+poly('M0 215 Q200 150 400 215','none',2.5);
    s=5; for(let i=0;i<34;i++){const x=i*12-4,t=x/400,y=215-4*t*(1-t)*33; o+=`<g transform="translate(${x} ${y}) rotate(${r()*40-20})">${rect(0,0,22,14,P,1)}${poly('M0 0 L11 8 L22 0','none',.8)}</g>`;}
    return o+kid(175,183,1)+kid(216,183,.92)+lantern(147,150)+Array.from({length:14},(_,i)=>poly(`M${r()*340} ${225+r()*30} q 25 -9 50 0`,'none',.8)).join(''); },
  torre: () => { let o=''; for(let i=0;i<9;i++){const w=230-i*17,y=232-i*22,n=6-Math.floor(i/2); for(let j=0;j<n;j++){const x=200-w/2+j*w/n; o+=rect(x,y,w/n,22,P,1.2)+circ(x+w/n/2,y+13,2,K)+rect(x+w/n/2-6,y+4,12,4,'none',.6);}}
    return o+line(0,255,400,255,2)+kid(185,52,.55)+`<g transform="translate(222 54) scale(.28)">${tall(0,0)}</g>`+roots(); },
  farolero: () => city(245,12).replace(/^/,'<g opacity=".22">')+'</g>'+line(0,245,400,245,2)+tall(95,232)+`<g transform="translate(285 232) scale(1.9)">${poly('M-11 -44 Q0 -52 11 -44 L14 -14 L7 -12 L9 12 L2 12 L0 -8 L-2 12 L-9 12 L-7 -12 L-14 -14 Z',P,1)}${circ(0,-58,9,P,1)}${line(10,-36,27,-72,1.5)}</g>`+lantern(336,90,1.5)+kid(215,235,1),
  cuatro: () => poly('M20 70 L380 70 L400 250 L0 250 Z',P,2)+plate(200,100,4)+plate(90,165,1.5)+plate(310,165,6)+plate(200,218,1.5)+poly('M188 203 l14 12 l-6 3 l13 13','none',1.8)+hatch(166,92,68,16,4)+lantern(200,36,.9),
};
const svg = (k,h=260) => { s=101; return `<svg viewBox="0 0 400 ${h}" xmlns="http://www.w3.org/2000/svg">${ART[k]()}</svg>`; };

const cover = () => { s=3; const stars=Array.from({length:70},()=>circ(r()*400,r()*330,r()*1.4,K,0)).join('');
  return `<svg viewBox="0 0 400 560">${rect(0,0,400,560,P,0)}${stars}${rect(12,12,376,536,'none',2.5)}${rect(19,19,362,522,'none',.8)}
  <text x="200" y="78" text-anchor="middle" font-size="54" letter-spacing="5" font-weight="bold" font-family="Bitstream Charter">NADIESMA</text>
  ${line(90,96,310,96)}<text x="200" y="122" text-anchor="middle" font-size="19" font-style="italic" font-family="Bitstream Charter">El tercer plato</text>
  <g transform="translate(0 215)">${city(232,41)}</g>${line(19,447,381,447,2)}
  <g transform="translate(0 20)">${poly('M175 427 L175 372 Q200 344 225 372 L225 427 Z',K)}${kid(200,420,.8,P)}</g>${lantern(232,398,.8)}
  ${plate(200,490,5)}<text x="200" y="532" text-anchor="middle" font-size="12" letter-spacing="4" font-family="Bitstream Charter">LIBRO UNO</text></svg>`; };

const chapters = fs.readFileSync(path.join(__dirname,'capitulos.md'),'utf8').split(/^# /m).slice(1).map(c=>{
  const [head,...body]=c.split('\n'); const [n,title,art]=head.split('|');
  const html=body.join('\n').trim().split(/\n\n+/).map(b=>b.startsWith('> ')
    ? `<blockquote>${b.split('\n').map(l=>l.slice(2)).join('<br>')}</blockquote>` : `<p>${b}</p>`).join('\n');
  return {n,title,art,html}; });

const html = `<!DOCTYPE html><html lang="es"><meta charset="utf-8"><style>
@page{size:148mm 210mm;margin:17mm 16mm 18mm;@bottom-center{content:counter(page);font:8pt 'Bitstream Charter',serif}}
@page cover{margin:0;@bottom-center{content:none}}
*{box-sizing:border-box}
body{font-family:'Bitstream Charter',serif;font-size:11.2pt;line-height:1.55;color:${K};margin:0;hyphens:auto}
.cover{page:cover;height:210mm;width:148mm;break-after:page}.cover svg{width:100%;height:100%}
.title,.toc{break-after:page;text-align:center}
.title{padding-top:45mm}.title h1{font-size:30pt;letter-spacing:6px;margin:0}
.toc h2{font-weight:normal;letter-spacing:4px;margin:8mm 0 10mm}
.toc div{display:flex;justify-content:space-between;border-bottom:1px dotted #888;margin:0 6mm 4mm;text-align:left}
section{break-before:page}
header{text-align:center;margin-bottom:6mm}
header .n{letter-spacing:5px;font-size:8.5pt;text-transform:uppercase}
header h2{font-size:19pt;margin:1mm 0 3mm;font-style:italic;font-weight:normal}
header svg{width:100%;max-height:76mm}
p{margin:0;text-align:justify;text-indent:5mm;orphans:2;widows:2}
header+div p:first-child{text-indent:0}
header+div p:first-child::first-letter{font-size:28pt;line-height:0}
blockquote{margin:4mm 6mm;text-align:center;font-style:italic;break-inside:avoid}
.end{text-align:center;margin-top:12mm;letter-spacing:3px;font-size:9pt}
</style><body>
<div class="cover">${cover()}</div>
<div class="title"><h1>NADIESMA</h1><p style="text-align:center;text-indent:0"><i>Libro uno: El tercer plato</i></p>
<p style="text-align:center;text-indent:0;margin-top:30mm">Para quien todavía<br>se acuerda de alguien.</p></div>
<div class="toc"><h2>ÍNDICE</h2>${chapters.map(c=>`<div><span>${c.n}. ${c.title}</span></div>`).join('')}</div>
${chapters.map(c=>`<section><header><div class="n">Capítulo ${c.n}</div><h2>${c.title}</h2>${svg(c.art)}</header><div>${c.html}</div>${c.n==='9'?'<div class="end">FIN DEL LIBRO UNO<br><br>Continúa en <i>Los que recuerdan</i></div>':''}</section>`).join('')}
</body></html>`;

(async()=>{ const b=await chromium.launch(), p=await b.newPage();
  await p.setContent(html,{waitUntil:'load'});
  await p.pdf({path:path.join(__dirname,'Nadiesma-Libro1.pdf'),preferCSSPageSize:true,printBackground:true,displayHeaderFooter:false});
  await b.close(); })();
