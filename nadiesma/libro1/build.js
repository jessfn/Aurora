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
@page :left{@top-center{content:"JESS R.G.";font:7.5pt 'Bitstream Charter',serif;letter-spacing:3px;color:#444}}
@page :right{@top-center{content:"NADIESMA · EL TERCER PLATO";font:7.5pt 'Bitstream Charter',serif;letter-spacing:3px;color:#444}}
@page front{@top-center{content:none}@bottom-center{content:none}}
@page full{margin:0;@top-center{content:none}@bottom-center{content:none}}
*{box-sizing:border-box}
body{font-family:'Bitstream Charter',serif;font-size:11.6pt;line-height:1.6;color:#111;margin:0;hyphens:auto}
.full{page:full;position:relative;height:210mm;width:148mm;break-after:page;overflow:hidden}
.full img{width:100%;height:100%;object-fit:cover;display:block}
.cover div{position:absolute;left:12mm;right:12mm;text-align:center;color:#111;background:rgba(255,255,255,.93);border:2px solid #111;outline:.6px solid #111;outline-offset:2px;padding:3mm 0}
.cover h1{font-size:38pt;letter-spacing:5px;margin:0;line-height:1.1}
.title,.toc,.legal{page:front;break-after:page;text-align:center}
.author{font-size:17pt;letter-spacing:5px;margin-top:12mm}
.legal{padding-top:112mm;font-size:8.5pt;line-height:1.7}.legal p{text-align:center;text-indent:0;margin-bottom:3mm}
.back{page:full;break-before:page;height:210mm;width:148mm;padding:22mm 18mm;text-align:center;position:relative}
.back .frame{border:2px solid #111;outline:.6px solid #111;outline-offset:2.5px;height:100%;padding:14mm 9mm}
.back p{text-align:center;text-indent:0;margin-bottom:4mm}
.title{padding-top:45mm}.title h1{font-size:30pt;letter-spacing:6px;margin:0}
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
<div class="full cover"><img src="${img('portada')}"><div style="top:13mm"><h1>NADIESMA</h1><i style="font-size:17pt">El tercer plato</i></div><div style="bottom:9mm"><div style="position:static;border:0;outline:0;padding:0;background:none;font-size:30pt;letter-spacing:9px;font-weight:bold;line-height:1.05">JESS</div><div style="position:static;border:0;outline:0;padding:0;background:none;font-size:17pt;letter-spacing:8px;line-height:1.3;margin-bottom:1.5mm">R.G.</div><span style="letter-spacing:5px;font-size:8.5pt">LIBRO UNO</span></div></div>
<div class="title"><h1>NADIESMA</h1><p style="text-align:center;text-indent:0"><i>Libro uno: El tercer plato</i></p>
<div class="author">JESS R.G.</div>
<p style="text-align:center;text-indent:0;margin-top:28mm">Para quien todavía<br>se acuerda de alguien.</p></div>
<div class="legal"><p><b>Nadiesma · Libro uno: El tercer plato</b></p>
<p>© 2026 Jess R.G.<br>Todos los derechos reservados.</p>
<p>Queda prohibida la reproducción total o parcial de esta obra sin la autorización escrita de su autor.</p>
<p>Esta es una obra de ficción. Los nombres, personajes, lugares y sucesos son producto de la imaginación.</p></div>
<div class="toc"><h2>ÍNDICE</h2>${chapters.map((c,i)=>`<div>${i+1}. ${c.title}</div>`).join('')}</div>
${early}
${chapters.map((c,i)=>{ const extra=c.art.slice(1).map(a=>`<figure><img src="${img(a)}"></figure>`).join('');
  return `<section class="ch"><header><div class="n">Capítulo ${i+1}</div><h2>${c.title}</h2><img ${c.art[0].startsWith('ret_')?'class="r"':''} src="${img(c.art[0])}"></header><div class="body">${c.html.join('\n')}</div>${i===chapters.length-1?'<div class="end">FIN DEL LIBRO UNO<br><br>Continúa en <i>Los que recuerdan</i></div>':''}</section>`; }).join('')}
${late}
<div class="back"><div class="frame"><p style="font-size:15pt;font-style:italic">«El día que cumplí trece años,<br>mi mamá puso tres platos en la mesa.»</p>
<p style="margin-top:9mm">Cuando Mateo sopla las velas, su hermana Lía desaparece. No se la llevan: la olvidan. Su madre no sabe quién es, las fotos tienen un hueco y a él mismo se le está borrando su cara.</p>
<p>Para traerla de vuelta deberá bajar a Nadiesma, la ciudad de todo lo que el mundo dejó de recordar, donde cada paso se paga con un recuerdo.</p>
<p><b>Tiene tres amaneceres. Y ya ha estado ahí antes.</b></p>
<p style="margin-top:16mm;font-size:17pt;letter-spacing:5px">JESS R.G.</p>
<p style="letter-spacing:4px;font-size:8.5pt">NADIESMA · LIBRO UNO</p></div></div>
</body></html>`;

(async()=>{ const b=await chromium.launch(), p=await b.newPage();
  await p.setContent(html,{waitUntil:'load'});
  await p.pdf({path:path.join(D,'Nadiesma-Libro1.pdf'),preferCSSPageSize:true,printBackground:true});
  await b.close(); })();
