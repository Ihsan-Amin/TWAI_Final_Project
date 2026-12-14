const {chromium} = require('playwright')
const fs = require('fs')
;(async()=>{
 const browser=await chromium.launch({headless:true,args:['--single-process','--disable-gpu','--no-zygote']})
 const page=await browser.newPage({viewport:{width:1200,height:900},deviceScaleFactor:3})
 await page.route('**/*',r=>r.abort())
 await page.setContent(fs.readFileSync('Whose_Views.html','utf-8'),{waitUntil:'load'})
 const shots=page.locator('.jp-OutputArea-output table.dataframe, .jp-OutputArea-output img')
 const names=['counts','national','distances','brazil','gaps','intervals','mae','simulations','common','scoring','examples']
 fs.mkdirSync('outputs',{recursive:true})
 if(await shots.count()!=names.length) throw new Error('Check the notebook output count')
 console.log('outputs:',await shots.count())
 for(let i=0;i<names.length;i++){
   let elt=shots.nth(i)
   console.log(names[i],(await elt.innerText()).slice(0,72),await elt.boundingBox())
   await elt.screenshot({path:'outputs/'+names[i]+'.png'})
 }
 await browser.close()
})().catch(e=>{console.log(String(e).slice(-1500));process.exit(1)})
