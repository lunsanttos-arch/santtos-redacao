/** Cole este código no Apps Script vinculado à planilha de GCs. */
function configurarSanttos() {
  const ui = SpreadsheetApp.getUi();
  const result = ui.prompt('Santtos Redação', 'Cole a chave de integração criada nas configurações do programa (mínimo 24 caracteres):', ui.ButtonSet.OK_CANCEL);
  if (result.getSelectedButton() !== ui.Button.OK) return;
  const token = result.getResponseText().trim();
  if (token.length < 24) throw new Error('Chave muito curta.');
  PropertiesService.getScriptProperties().setProperties({SANTTOS_TOKEN:token,SANTTOS_SHEET:SpreadsheetApp.getActiveSpreadsheet().getId()});
  ui.alert('Configuração salva. Agora implante como aplicativo da Web.');
}
function doPost(e) {
  const answer = obj => ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
  const lock = LockService.getScriptLock();
  try {
    const data=JSON.parse(e.postData.contents);
    const props=PropertiesService.getScriptProperties();
    if (!props.getProperty('SANTTOS_TOKEN') || data.token !== props.getProperty('SANTTOS_TOKEN')) return answer({ok:false,error:'Chave inválida'});
    if (typeof data.tab !== 'string' || !data.tab.trim()) throw new Error('Aba inválida');
    if (!Array.isArray(data.rows) || !data.rows.length || data.rows.length>10000 || data.rows.some(row=>!Array.isArray(row)||row.length!==3||row.some(cell=>typeof cell!=='string'||cell.length>2000))) throw new Error('GCs inválidos');
    lock.waitLock(10000);
    const spreadsheet=SpreadsheetApp.openById(props.getProperty('SANTTOS_SHEET'));
    const sheet=spreadsheet.getSheetByName(data.tab);
    if (!sheet) throw new Error('Crie a aba indicada antes de publicar');
    const count=Math.max(sheet.getLastRow(),data.rows.length);
    if (count>10000) throw new Error('Use uma aba dedicada aos GCs com até 10000 linhas');
    if (sheet.getMaxRows()<count) sheet.insertRowsAfter(sheet.getMaxRows(),count-sheet.getMaxRows());
    const rows=data.rows.map(row=>row.map(text=>/^[\s]*[=+\-@]/.test(text)?"'"+text:text));
    while(rows.length<count) rows.push(['','','']);
    sheet.getRange(1,1,count,3).setValues(rows);
    SpreadsheetApp.flush();
    return answer({ok:true,rows:data.rows.length-1});
  } catch(error) {return answer({ok:false,error:String(error.message)});}
  finally {if(lock.hasLock())lock.releaseLock();}
}
