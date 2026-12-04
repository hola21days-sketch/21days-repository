// Uso: node agente-ig/render.js <carpeta-salida>
// Lee agente-ig/post.js (window.POSTS) y guarda cada diapositiva en JPG 1080x1350.
const {chromium} = require('playwright');
const path = require('path'), fs = require('fs');
(async () => {
  const out = path.resolve(process.argv[2] || path.join(__dirname, 'salida'));
  fs.mkdirSync(out, {recursive: true});
  const b = await chromium.launch();
  const pg = await b.newPage({viewport: {width: 1200, height: 2000}});
  const errs = [];
  pg.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  pg.on('requestfailed', r => errs.push('FALLA ' + r.url()));
  await pg.goto('file://' + path.join(__dirname, 'plantilla.html'));
  await pg.waitForSelector('body[data-ready]', {timeout: 60000});
  const ids = await pg.$$eval('.f', els => els.map(e => e.id));
  for (const id of ids) {
    await (await pg.$('#' + id)).screenshot({path: path.join(out, id + '.jpg'), type: 'jpeg', quality: 92});
  }
  console.log(ids.length, 'diapositivas en', out);
  if (errs.length) { console.log(errs.join('\n')); process.exitCode = 1; }
  await b.close();
})();
