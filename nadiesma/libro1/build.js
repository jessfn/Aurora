// Arma el PDF a partir de cap*.md y img/. Uso: node build.js
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const D = __dirname;
const img = k => `data:image/jpeg;base64,${fs.readFileSync(path.join(D,'img',k+'.jpg')).toString('base64')}`;
const b64 = (f,t) => `data:${t};base64,${fs.readFileSync(path.join(D,f)).toString('base64')}`;
const logo = b64('img/logo.png','image/png');
const fuente = b64('fonts/almendra-latin-700-italic.woff2','font/woff2');
const firma = b64('fonts/great-vibes-latin-400-normal.woff2','font/woff2');
const inline = t => t.replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/\*(.+?)\*/g,'<i>$1</i>');

const chapters = fs.readdirSync(D).filter(f=>/^cap\d\.md$/.test(f))
  .flatMap(f=>fs.readFileSync(path.join(D,f),'utf8').split(/^# /m).slice(1))
  .map(c=>{ const [head,...body]=c.split('\n'); const [n,title,arts]=head.split('|');
    const html=body.join('\n').trim().split(/\n\n+/).map(b=>b.startsWith('> ')
      ? `<blockquote>${b.split('\n').map(l=>inline(l.slice(2))).join('<br>')}</blockquote>` : `<p>${inline(b)}</p>`);
    return {order:+n,title,art:arts.split(','),html}; })
  .sort((a,b)=>a.order-b.order);

// subtítulo "dibujado a tinta", a juego con el logo: contorno, vetas, sombreado a rayas y hojitas
const T = 'x="132" y="44" text-anchor="middle" font-family="Subtitulo" font-size="33"';
const hoja = (x,y,a,k=1) => `<g transform="translate(${x} ${y}) rotate(${a}) scale(${k})"><path d="M0 0C3-5 9-6 14-1C9 4 3 4 0 0Z" fill="#f4f3ef" stroke="#141414" stroke-width="1"/><path d="M1 0Q7-1 12-1" fill="none" stroke="#141414" stroke-width=".6"/></g>`;
const titulo = `<svg viewBox="0 0 264 66" xmlns="http://www.w3.org/2000/svg">
<defs><filter id="mano" x="-10%" y="-20%" width="120%" height="140%"><feTurbulence type="fractalNoise" baseFrequency=".09" numOctaves="2" seed="4"/><feDisplacementMap in="SourceGraphic" scale="2" xChannelSelector="R" yChannelSelector="G"/></filter>
<pattern id="veta" width="3.2" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(12)"><path d="M1 0Q2.2 2.2 1 4.5T1 9" fill="none" stroke="#2a2a2a" stroke-width=".45"/></pattern>
<pattern id="raya" width="1.7" height="1.7" patternUnits="userSpaceOnUse" patternTransform="rotate(48)"><path d="M0 0V1.7" stroke="#111" stroke-width="1"/></pattern>
<mask id="borde"><text ${T} fill="#fff">El Tercer Plato</text><text ${T} fill="#000" transform="translate(-1.9 -1.5)">El Tercer Plato</text></mask></defs>
<g filter="url(#mano)">
<text ${T} fill="#f4f3ef" stroke="#141414" stroke-width="3" stroke-linejoin="round" paint-order="stroke">El Tercer Plato</text>
<text ${T} fill="url(#veta)">El Tercer Plato</text>
<rect width="264" height="66" fill="url(#raya)" mask="url(#borde)"/>
<path d="M37 50C70 60 112 52 140 55S206 60 232 48C238 45 241 39 236 37C232 36 231 41 235 42" fill="none" stroke="#141414" stroke-width="3.4" stroke-linecap="round"/>
<path d="M37 50C70 60 112 52 140 55S206 60 232 48C238 45 241 39 236 37C232 36 231 41 235 42" fill="none" stroke="#f4f3ef" stroke-width="1.5" stroke-linecap="round"/>
${hoja(37,50,-160)}${hoja(37,50,130,.8)}${hoja(98,55,35,.7)}${hoja(188,56,-35,.8)}${hoja(232,48,15,.75)}
</g></svg>`;

const cubierta = `<div class="full cover"><img src="${img('portada')}"><div class="shade"></div><img class="logo" src="${logo}">
<div class="sub">${titulo}</div>
<div class="by"><div style="font-size:8.5pt;letter-spacing:5px">ESCRITO POR</div>
<div style="font-size:34pt;letter-spacing:8px;font-weight:bold;line-height:1.15">JESS</div>
<div class="firma" style="font-size:20pt">Jesus Rios Gomez</div></div></div>`;

const html = `<!DOCTYPE html><html lang="es"><meta charset="utf-8"><style>
@page{size:148mm 210mm;margin:16mm 15mm 17mm;@bottom-center{content:counter(page);font:8pt 'Bitstream Charter',serif}}
@page :left{@top-center{content:"JESS";font:7.5pt 'Bitstream Charter',serif;letter-spacing:3px;color:#444}}
@page :right{@top-center{content:"NADIESMA · EL TERCER PLATO";font:7.5pt 'Bitstream Charter',serif;letter-spacing:3px;color:#444}}
@page front{@top-center{content:none}@bottom-center{content:none}}
@page full{margin:0;@top-center{content:none}@bottom-center{content:none}}
*{box-sizing:border-box}
body{font-family:'Bitstream Charter',serif;font-size:11.6pt;line-height:1.6;color:#111;margin:0;hyphens:auto}
.full{page:full;position:relative;height:210mm;width:148mm;break-after:page;overflow:hidden}
.full img{width:100%;height:100%;object-fit:cover;display:block}
@font-face{font-family:'Subtitulo';src:url(${fuente})}
@font-face{font-family:'Firma';src:url(${firma})}
.firma{font-family:'Firma';text-align:center;text-indent:0;line-height:1.3}
.cover .shade{position:absolute;inset:0;background:linear-gradient(rgba(52,50,50,.92) 0%,rgba(70,68,66,.78) 27%,rgba(80,78,76,0) 48%,rgba(20,20,22,0) 70%,rgba(16,16,18,.93) 100%)}
.cover .logo{position:absolute;width:70%;height:auto;left:15%;top:10mm;object-fit:contain;filter:drop-shadow(0 0 5px rgba(255,255,255,.35)) drop-shadow(0 4px 7px rgba(0,0,0,.75))}
.cover .sub{position:absolute;right:9%;top:50mm;width:66mm}.cover .sub svg,.sub2 svg{display:block;width:100%}
.cover .by{position:absolute;left:0;right:0;bottom:9mm;text-align:center;color:#fff;text-shadow:0 2px 6px #000;line-height:1.1}
.sub2{width:78mm;margin:-1mm auto 0}
.title,.toc,.legal{page:front;break-after:page;text-align:center}
.author{font-size:17pt;letter-spacing:5px;margin-top:12mm}
.legal{padding-top:112mm;font-size:8.5pt;line-height:1.7}.legal p{text-align:center;text-indent:0;margin-bottom:3mm}
.back{page:full;break-before:page;height:210mm;width:148mm;padding:22mm 18mm;text-align:center;position:relative}
.back .frame{border:2px solid #111;outline:.6px solid #111;outline-offset:2.5px;height:100%;padding:14mm 9mm}
.back p{text-align:center;text-indent:0;margin-bottom:4mm}
.title{padding-top:30mm}
.toc h2{font-weight:normal;letter-spacing:4px;margin:0 0 7mm}
.toc div{border-bottom:1px dotted #888;margin:0 5mm 1.3mm;text-align:left;font-size:10.5pt;line-height:1.45}
section.ch{break-before:page}
header{text-align:center;margin-bottom:5mm}
.n{letter-spacing:5px;font-size:8.5pt;text-transform:uppercase;min-height:1em}
header h2{font-size:19pt;margin:1mm 0 4mm;font-style:italic;font-weight:normal;line-height:1.2}
header img{width:100%;border-radius:2mm;display:block}
header img.r{width:66%;margin:0 auto}
figure{margin:6mm 0;break-inside:avoid}figure img{width:100%;border-radius:2mm}
p{margin:0;text-align:justify;text-indent:5mm;orphans:2;widows:2}
.body>p:first-child{text-indent:0}.body>p:first-child::first-letter{font-size:28pt;line-height:0;color:#111}
blockquote{margin:4mm 6mm;text-align:center;font-style:italic;break-inside:avoid}
.cast{break-before:page;text-align:center}.cast img{width:88%;border-radius:2mm;margin:4mm 0}
.cast h3{margin:0 0 2mm;font-size:16pt}.cast p{text-align:center;text-indent:0;margin:0 6mm}
.end{text-align:center;margin-top:12mm;letter-spacing:3px;font-size:9pt}
</style><body>
<div class="full"><img src="%%CUBIERTA%%"></div>
<div class="title"><img src="${logo}" style="width:100%"><div class="sub2">${titulo}</div>
<div style="margin-top:13mm;font-size:8pt;letter-spacing:4px">ESCRITO POR</div><div class="author" style="margin-top:1mm">JESS</div><div class="firma" style="font-size:19pt">Jesus Rios Gomez</div>
<p style="text-align:center;text-indent:0;margin-top:16mm">Para quien todavía<br>se acuerda de alguien.</p></div>
<div class="legal"><p><b>Nadiesma · El Tercer Plato</b></p>
<p>© 2026 Jesus Rios Gomez (Jess)<br>Todos los derechos reservados.</p>
<p>Queda prohibida la reproducción total o parcial de esta obra sin la autorización escrita de su autor.</p>
<p>Esta es una obra de ficción. Los nombres, personajes, lugares y sucesos son producto de la imaginación.</p></div>
<div class="toc"><h2>ÍNDICE</h2>${chapters.map((c,i)=>`<div>${i+1}. ${c.title}</div>`).join('')}</div>
${chapters.map((c,i)=>{ const extra=c.art.slice(1).map(a=>`<figure><img src="${img(a)}"></figure>`).join('');
  return `<section class="ch"><header><div class="n">Capítulo ${i+1}</div><h2>${c.title}</h2><img src="${img(c.art[0])}"></header><div class="body">${c.html.join('\n')}</div>${i===chapters.length-1?'<div class="end">FIN</div>':''}</section>`; }).join('')}
<div class="back"><div class="frame"><p style="font-size:15pt;font-style:italic">«El día que cumplí trece años,<br>mi mamá puso tres platos en la mesa.»</p>
<p style="margin-top:9mm">Cuando Mateo sopla las velas, su hermana Lía desaparece. No se la llevan: la olvidan. Su madre no sabe quién es, las fotos tienen un hueco y a él mismo se le está borrando su cara.</p>
<p>Para traerla de vuelta deberá bajar a Nadiesma, la ciudad de todo lo que el mundo dejó de recordar, donde cada paso se paga con un recuerdo.</p>
<p><b>Tiene tres amaneceres. Y ya ha estado ahí antes.</b></p>
<p style="margin-top:8mm;font-size:17pt;letter-spacing:5px">JESS</p>
<img src="${logo}" style="width:62%;margin-top:6mm"></div></div>
</body></html>`;

(async()=>{ const b=await chromium.launch();
  const css = html.match(/<style>([\s\S]*?)<\/style>/)[1];
  const c = await b.newPage({viewport:{width:559,height:794},deviceScaleFactor:3.2});
  await c.setContent(`<!DOCTYPE html><meta charset="utf-8"><style>${css} body{width:559px;height:794px;overflow:hidden}</style><body>${cubierta}</body>`,{waitUntil:'load'});
  await c.evaluate(()=>document.fonts.ready);
  const jpg = await c.screenshot({type:'jpeg',quality:92});
  fs.writeFileSync(path.join(D,'Nadiesma-Portada.jpg'), jpg);
  const p = await b.newPage();
  await p.setContent(html.replace('%%CUBIERTA%%','data:image/jpeg;base64,'+jpg.toString('base64')),{waitUntil:'load'});
  await p.evaluate(()=>document.fonts.ready);
  await p.pdf({path:path.join(D,'Nadiesma-Libro1.pdf'),preferCSSPageSize:true,printBackground:true});
  await b.close(); })();
