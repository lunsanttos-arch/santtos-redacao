// Execute the actual Apps Script with a fake Sheet: verify writes, not Google auth/deployment.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
let written,range,held=false;
const sheet={getLastRow:()=>4,getMaxRows:()=>100,getRange:(...args)=>{range=args;return {setValues:rows=>written=rows}}};
const context=vm.createContext({JSON,ContentService:{MimeType:{JSON:'json'},createTextOutput:text=>({text,setMimeType(){return this}})},
 PropertiesService:{getScriptProperties:()=>({getProperty:key=>key==='SANTTOS_TOKEN'?'secret':'sheet-id'})},
 LockService:{getScriptLock:()=>({waitLock(){held=true},hasLock:()=>held,releaseLock(){held=false}})},
 SpreadsheetApp:{openById:()=>({getSheetByName:name=>name==='GCs'?sheet:null}),flush(){}}});
vm.runInContext(fs.readFileSync(path.join(__dirname,'../integracoes/SanttosSheets.gs'),'utf8'),context);
function send(data){context.event={postData:{contents:JSON.stringify(data)}};return JSON.parse(vm.runInContext('doPost(event).text',context))}
assert.equal(send({token:'wrong',tab:'GCs',rows:[['a','b','c']]}).ok,false);assert.equal(written,undefined);
assert.equal(send({token:'secret',tab:'GCs',rows:[['titulo','secundario','principal'],['=1+1','B','C']]}).ok,true);
assert.deepEqual(range,[1,1,4,3]);assert.equal(written[1][0],"'=1+1");assert.equal(JSON.stringify(written[2]),JSON.stringify(['','','']));assert.equal(held,false);
assert.equal(send({token:'secret',tab:'Missing',rows:[['a','b','c']]}).ok,false);assert.equal(held,false);
assert.equal(send({token:'secret',tab:'GCs',rows:[['a','b']]}).ok,false);
console.log('PASS: Apps Script authenticates, preserves A:C mapping, clears old rows, escapes formulas and releases lock');
