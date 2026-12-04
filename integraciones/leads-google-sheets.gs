// 21DAYS · Leads de la web → Google Sheets
// Va pegado en la hoja «21DAYS · Leads web» (Extensiones → Apps Script).
// Cada vez que alguien rellena el formulario de /encajamos/ se añade una fila
// y te llega un email de aviso.

const AVISAR_POR_EMAIL = true;
const COLUMNAS = ['Fecha', 'Estado', 'Encaja', 'Puntos', 'Nombre', 'Teléfono', 'Email', 'Instagram',
  'Negocio', 'Sector', 'Zona', 'Ciudad', 'Facturación', 'Presupuesto', 'Servicios', 'Ideas', 'Cuándo empezar'];
const ESTADOS = ['Nuevo', 'Contactado', 'Reunión', 'Cliente', 'Descartado'];

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const d = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    if (d.origen !== '21days' || (!d.email && !d.telefono)) return salida('ignorado');
    const t = v => { v = String(v == null ? '' : v).slice(0, 2000); return /^[=+\-@]/.test(v) ? "'" + v : v; };
    const fila = [new Date(), 'Nuevo', t(d.cualificado), Number(d.puntuacion) || 0, t(d.nombre), t(d.telefono),
      t(d.email), t(d.instagram), t(d.negocio), t(d.sector), t(d.zona), t(d.ciudad), t(d.facturacion),
      t(d.presupuesto), t(d.servicios), t(d.ideas), t(d.cuando)];
    hoja().appendRow(fila);
    if (AVISAR_POR_EMAIL) {
      const asunto = (d.cualificado === 'SÍ' ? '🟢 ' : '⚪ ') + 'Nuevo lead web: ' + (d.negocio || d.nombre || '');
      const cuerpo = COLUMNAS.slice(2).map((c, i) => c + ': ' + fila[i + 2]).join('\n') +
        '\n\nHoja: ' + SpreadsheetApp.getActiveSpreadsheet().getUrl();
      MailApp.sendEmail(Session.getEffectiveUser().getEmail(), asunto, cuerpo);
    }
    return salida('ok');
  } finally {
    lock.releaseLock();
  }
}

// Ejecútala una vez a mano (botón ▶) para dar permisos y dejar la hoja preparada.
function preparar() {
  hoja();
}

function hoja() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName('Leads');
  if (!sh) {
    sh = ss.getSheets()[0];
    if (sh.getLastRow() > 0) sh = ss.insertSheet('Leads', 0); else sh.setName('Leads');
  }
  if (sh.getLastRow() === 0) {
    sh.appendRow(COLUMNAS);
    sh.setFrozenRows(1);
    sh.getRange(1, 1, 1, COLUMNAS.length).setFontWeight('bold').setBackground('#CCFF00');
    sh.getRange('A:A').setNumberFormat('dd/mm/yyyy hh:mm');
    sh.getRange('B2:B').setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(ESTADOS, true).build());
    sh.setColumnWidths(1, COLUMNAS.length, 140);
    sh.setColumnWidth(16, 320);
  }
  return sh;
}

function salida(s) {
  return ContentService.createTextOutput(s);
}
