const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch();const pg=await b.newPage({viewport:{width:794,height:1123},deviceScaleFactor:1});
await pg.goto('file://'+path.resolve(__dirname,'posters.html'));await pg.evaluate(()=>document.fonts.ready);
await pg.pdf({path:path.resolve(__dirname,'posters-nba-a4.pdf'),format:'A4',printBackground:true});
for(const id of ['jordan','kobe','lebron','curry','jokic','manu']){await (await pg.$('#'+id)).screenshot({path:path.resolve(__dirname,'preview',id+'.png')});}
await b.close();})();
