// Arma el PDF a partir de cap*.md y img/. Uso: node build.js
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const D = __dirname;
const img = k => `data:image/jpeg;base64,${fs.readFileSync(path.join(D,'img',k+'.jpg')).toString('base64')}`;
const inline = t => t.replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/\*(.+?)\*/g,'<i>$1</i>');

const chapters = fs.readdirSync(D).filter(f=>/^cap\d\.md$/.test(f))
  .flatMap(f=>fs.readFileSync(path.join(D,f),'utf8').split(/^# /m).slice(1))
  .map(c=>{ const [head,...body]=c.split('\n'); const [n,title,arts]=head.split('|');
    const html=body.join('\n').trim().split(/\n\n+/).map(b=>b.startsWith('> ')
      ? `<blockquote>${b.split('\n').map(l=>inline(l.slice(2))).join('<br>')}</blockquote>` : `<p>${inline(b)}</p>`);
    return {order:+n,title,art:arts.split(','),html}; })
  .sort((a,b)=>a.order-b.order);

const cast = [
 ['ret_mateo','Mateo Torres','13 años. Pelo negro y lacio que le cae sobre las orejas, ojos cafés, suéter azul y una cicatriz de media luna en la rodilla. Desobedece a la primera y voltea cuando le dicen que no voltee.'],
 ['ret_lia','Lía Torres','8 años. Dos coletas con listones rojos, ojos cafés, vestido amarillo que no se quita ni en enero. Clasifica tapas y muerde.'],
 ['ret_jacinta','Jacinta','13 años desde hace ochenta. Trenza rojiza, ojos verdes, pecas, vestido verde remendado y botas de hombre rellenas de periódico. Mastica canela.'],
 ['ret_chema','Chema (José María Ortiz)','13 años. Redondo, lentes de armazón grueso, ojos azules y suéter rojo tejido por su abuela. Asmático. Treinta y ocho libretas y ninguna mentira.'],
 ['ret_remedios','Doña Remedios','Edad desconocida. Chongo blanco, lentes redondos, chal morado. Compra, vende, guarda y no fía.'],
 ['ret_papa','El farolero','Altísimo, barba oscura, camisa color ocre arremangada, manos de carpintero y una uña morada.'],
];
const castHtml = cast.map(([k,n,d],i)=>`<section class="cast"><div class="n">${i?'':'Quién es quién'}</div><img src="${img(k)}"><h3>${n}</h3><p>${d}</p></section>`);
// el retrato del farolero revela el secreto: va al final del libro
const early = castHtml.slice(0,5).join(''), late = castHtml[5];

const html = `<!DOCTYPE html><html lang="es"><meta charset="utf-8"><style>
@page{size:148mm 210mm;margin:16mm 15mm 17mm;@bottom-center{content:counter(page);font:8pt 'Bitstream Charter',serif}}
@page full{margin:0;@bottom-center{content:none}}
*{box-sizing:border-box}
body{font-family:'Bitstream Charter',serif;font-size:11.6pt;line-height:1.6;color:#1a1418;margin:0;hyphens:auto}
.full{page:full;position:relative;height:210mm;width:148mm;break-after:page;overflow:hidden}
.full img{width:100%;height:100%;object-fit:cover;display:block}
.cover div{position:absolute;left:0;right:0;text-align:center;color:#fff3d6;text-shadow:0 0 14px rgba(255,170,60,.85),0 2px 6px #000}
.cover h1{font-size:46pt;letter-spacing:5px;margin:0;line-height:1;
  background:linear-gradient(#fffbe8 20%,#f2c05c 52%,#8d5a16 62%,#ffe9a8 92%);-webkit-background-clip:text;color:transparent;text-shadow:none;filter:drop-shadow(0 0 7px rgba(255,170,50,.7)) drop-shadow(0 2px 3px #000)}
.title,.toc{break-after:page;text-align:center}
.title{padding-top:45mm}.title h1{font-size:30pt;letter-spacing:6px;margin:0}
.toc h2{font-weight:normal;letter-spacing:4px;margin:0 0 7mm}
.toc div{border-bottom:1px dotted #888;margin:0 5mm 2.2mm;text-align:left;font-size:11pt}
section.ch{break-before:page}
header{text-align:center;margin-bottom:5mm}
.n{letter-spacing:5px;font-size:8.5pt;text-transform:uppercase;min-height:1em}
header h2{font-size:19pt;margin:1mm 0 4mm;font-style:italic;font-weight:normal;line-height:1.2}
header img{width:100%;border-radius:2mm;display:block}
header img.r{width:66%;margin:0 auto}
figure{margin:6mm 0;break-inside:avoid}figure img{width:100%;border-radius:2mm}
p{margin:0;text-align:justify;text-indent:5mm;orphans:2;widows:2}
.body>p:first-child{text-indent:0}.body>p:first-child::first-letter{font-size:28pt;line-height:0;color:#7a1f1f}
blockquote{margin:4mm 6mm;text-align:center;font-style:italic;break-inside:avoid}
.cast{break-before:page;text-align:center}.cast img{width:88%;border-radius:2mm;margin:4mm 0}
.cast h3{margin:0 0 2mm;font-size:16pt}.cast p{text-align:center;text-indent:0;margin:0 6mm}
.end{text-align:center;margin-top:12mm;letter-spacing:3px;font-size:9pt}
</style><body>
<div class="full cover"><img src="${img('portada')}"><div style="top:13mm"><h1>NADIESMA</h1><i style="font-size:17pt">El tercer plato</i></div><div style="bottom:9mm;letter-spacing:5px;font-size:10pt">LIBRO UNO</div></div>
<div class="title"><h1>NADIESMA</h1><p style="text-align:center;text-indent:0"><i>Libro uno: El tercer plato</i></p>
<p style="text-align:center;text-indent:0;margin-top:30mm">Para quien todavía<br>se acuerda de alguien.</p></div>
<div class="toc"><h2>ÍNDICE</h2>${chapters.map((c,i)=>`<div>${i+1}. ${c.title}</div>`).join('')}</div>
${early}
${chapters.map((c,i)=>{ const extra=c.art.slice(1).map(a=>`<figure><img src="${img(a)}"></figure>`).join('');
  return `<section class="ch"><header><div class="n">Capítulo ${i+1}</div><h2>${c.title}</h2><img ${c.art[0].startsWith('ret_')?'class="r"':''} src="${img(c.art[0])}"></header><div class="body">${c.html.join('\n')}</div>${i===chapters.length-1?'<div class="end">FIN DEL LIBRO UNO<br><br>Continúa en <i>Los que recuerdan</i></div>':''}</section>`; }).join('')}
${late}
</body></html>`;

(async()=>{ const b=await chromium.launch(), p=await b.newPage();
  await p.setContent(html,{waitUntil:'load'});
  await p.pdf({path:path.join(D,'Nadiesma-Libro1.pdf'),preferCSSPageSize:true,printBackground:true});
  await b.close(); })();
