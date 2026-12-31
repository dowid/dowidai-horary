const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const code=fs.readFileSync('static/analytics.js','utf8');
function run(environment,choice,href='https://www.askhorary.app/en?question=PRIVATE#share=SECRET',store=new Map(),testMode=false,referrer='',requests=[]){
 const scripts=[],nodes=[],scriptNodes=[];
 const element=()=>({dataset:{},append(...children){this.children=children;},setAttribute(){},focus(){},hidden:false});
 const listeners={};
 const doc={currentScript:{dataset:{environment,version:'abc123',tools:JSON.stringify(['horary-calculator','does-he-love-me']),articles:JSON.stringify(['methods','how-to-read-horary-chart','horary-vs-natal']),languages:JSON.stringify(['ru','en','de','fr','es','pt','tr','it','pl','uk','nl','cs','ja','az','el','ro'])}},documentElement:{lang:new URL(href).pathname.split('/')[1]},title:'Ask Horary',referrer,head:{appendChild:s=>{scripts.push(s.src);scriptNodes.push(s);}},body:{append:n=>nodes.push(n)},createElement:element,querySelector:()=>({append(){}}),getElementById:()=>({}),addEventListener:(name,fn)=>listeners[name]=fn};
 const ctx={fetch:async(path,options)=>requests.push({path,...options}),document:doc,location:{hostname:'www.askhorary.app',origin:'https://www.askhorary.app',href,hash:'',reload(){}},localStorage:{getItem:key=>key.endsWith('.test')?(testMode?'yes':'no'):choice,setItem(){}},sessionStorage:{getItem:key=>store.get(key)||null,setItem:(k,v)=>store.set(k,v),removeItem:k=>store.delete(k)},URL,Set,Intl};ctx.window=ctx;vm.runInNewContext(code,ctx);return {ctx,scripts,scriptNodes,listeners,nodes};
}
test('preview and declined users send nothing',()=>{for(const [env,choice] of [['preview','yes'],['production','no'],['production',null]]){const {ctx,scripts}=run(env,choice);ctx.HoraryAnalytics.track('reading_completed');assert.equal(scripts.length,0);assert.equal(ctx.dataLayer,undefined);}});
test('consented events strip private fields and URL fragments',()=>{const {ctx,scripts}=run('production','yes');assert.equal(scripts.length,3);ctx.HoraryAnalytics.track('reading_completed',{question:'PRIVATE',city:'PRIVATE',duration_ms:25});ctx.HoraryAnalytics.track('secret_unknown',{question:'PRIVATE'});const data=JSON.stringify(ctx.dataLayer);assert(!data.includes('PRIVATE'));assert(!data.includes('SECRET'));assert(!data.includes('secret_unknown'));assert(!data.includes('/private'));assert(data.includes('reading_completed'));assert(data.includes('abc123'));});

test('speed reports use public routes without private URL values',()=>{
 for(const [path,expected] of [['/ru','/ru'],['/en/about/','/en/about'],['/ru/articles/methods','/ru/articles/methods'],['/en/articles/PRIVATE','/']]){
  const {scriptNodes}=run('production','yes','https://www.askhorary.app'+path+'?question=PRIVATE#share=SECRET');
  const speed=scriptNodes.find(s=>s.src.includes('speed-insights'));
  assert.equal(speed.dataset.route,expected);
 }
});

const events=ctx=>ctx.dataLayer.filter(x=>x[0]==='event').map(x=>({name:x[1],...x[2]}));
test('article attribution survives navigation and accompanies submitted and completed',()=>{
 const store=new Map(),base='https://www.askhorary.app';
 const article=run('production','yes',base+'/en/articles/how-to-read-horary-chart?secret=PRIVATE',store);
 assert.equal(events(article.ctx).filter(x=>x.name==='article_viewed').length,1);
 article.listeners.click({target:{closest:()=>({href:base+'/en'})}});
 assert.equal(events(article.ctx).at(-1).name,'article_question_clicked');
 const home=run('production','yes',base+'/en',store);
 for(const name of ['reading_submitted','reading_completed'])home.ctx.HoraryAnalytics.track(name,{question:'PRIVATE',city:'PRIVATE'});
 for(const e of events(home.ctx))assert.equal(e.article_path,'/en/articles/how-to-read-horary-chart');
 assert(!JSON.stringify(home.ctx.dataLayer).includes('PRIVATE'));
 assert.equal(home.scriptNodes.find(s=>s.src.includes('speed-insights')).dataset.route,'/en');
});
test('old context expires, other tabs do not inherit it, and another article replaces it',()=>{
 const key='askhorary.article-context',base='https://www.askhorary.app';
 const store=new Map([[key,JSON.stringify({path:'/en/articles/methods',seen:Date.now()-31*60*1000})]]);
 assert.equal(events(run('production','yes',base+'/en',store).ctx)[0].article_path,'(none)');
 run('production','yes',base+'/en/articles/methods',store);
 run('production','yes',base+'/ru/articles/horary-vs-natal',store);
 assert.equal(events(run('production','yes',base+'/en',store).ctx)[0].article_path,'/ru/articles/horary-vs-natal');
 assert.equal(events(run('production','yes',base+'/en').ctx)[0].article_path,'(none)');
});
test('untrusted context cannot leak URLs and declined visitors create no attribution',()=>{
 const key='askhorary.article-context',base='https://www.askhorary.app';
 for(const path of ['https://evil.example/en/articles/methods?PRIVATE','/en/articles/PRIVATE','/en/articles/methods?PRIVATE#SECRET']){
  const store=new Map([[key,JSON.stringify({path,seen:Date.now()})]]);
  const result=run('production','yes',base+'/en',store);
  assert(!JSON.stringify(result.ctx.dataLayer).match(/PRIVATE|SECRET|evil/));
 }
 const store=new Map();run('production','no',base+'/en/articles/methods',store);assert.equal(store.size,0);
});
test('test mode labels GA events and avoids Vercel analytics pollution',()=>{
 const result=run('production','yes','https://www.askhorary.app/en/articles/horary-vs-natal',new Map(),true);
 result.ctx.HoraryAnalytics.track('reading_completed');
 assert.equal(result.scripts.length,1);
 for(const e of events(result.ctx)){assert.equal(e.traffic_mode,'test');assert.equal(e.debug_mode,true);}
 const live=run('production','yes');for(const e of events(live.ctx)){assert.equal(e.traffic_mode,'live');assert(!('debug_mode' in e));}
});

 test('new locales retain attribution and language without personal data',()=>{
 for(const lang of ['de','fr','es','pt','tr','it','pl','uk','nl','cs','ja']){
  const store=new Map(),base='https://www.askhorary.app';
  const article=run('production','yes',base+'/'+lang+'/articles/how-to-read-horary-chart?secret=PRIVATE',store);
  article.listeners.click({target:{closest:()=>({href:base+'/'+lang})}});
  assert.equal(events(article.ctx).at(-1).name,'article_question_clicked');
  const home=run('production','yes',base+'/'+lang,store);
  home.ctx.HoraryAnalytics.track('reading_completed');
  for(const e of events(home.ctx)){assert.equal(e.language,lang);assert.equal(e.site_language,lang);assert.equal(e.article_path,'/'+lang+'/articles/how-to-read-horary-chart');}
  assert.equal(home.scriptNodes.find(s=>s.src.includes('speed-insights')).dataset.route,'/'+lang);
  assert(!JSON.stringify(home.ctx.dataLayer).includes('PRIVATE'));
 }
});

test('test mode distinguishes tag loading from delivery without sending diagnostics',()=>{
 const {ctx,nodes,scriptNodes}=run('production','yes','https://www.askhorary.app/en',new Map(),true);
 const status=nodes[0].children.at(-1),tag=scriptNodes.find(s=>s.src.includes('googletagmanager'));
 const before=ctx.dataLayer.length;
 assert.match(status.textContent,/Loading tag/);
 tag.onerror();assert.match(status.textContent,/failed/);
 tag.onload();assert.match(status.textContent,/DebugView/);
 assert.equal(ctx.dataLayer.length,before);
 assert.equal(run('production','no').nodes[0].children.at(-1).hidden,true);
 assert.equal(run('production','yes').nodes[0].children.at(-1).hidden,true);
});

test('consent uses an explicit refusal, distinct from astronomical declination',()=>{
 const refusal={de:'Ablehnen',fr:'Refuser',es:'Rechazar',pt:'Recusar',tr:'Reddet',it:'Rifiuta',pl:'Odrzuć',uk:'Відхилити',nl:'Afwijzen',cs:'Odmítnout',ja:'許可しない'};
 for(const [code,label] of Object.entries(refusal)){
  const catalog=JSON.parse(fs.readFileSync('static/locales/'+code+'.json','utf8'));
  assert.equal(catalog.Decline,label);
 }
});

test('calculator uses consented first-party headers only',()=>{
 for(const [env,choice] of [['preview','yes'],['production','no'],['production',null]]){
   assert.equal(Object.keys(run(env,choice).ctx.HoraryAnalytics.calculatorHeaders('abc')).length,0);
 }
 for(const mode of [true,false]){
   const {ctx}=run('production','yes',undefined,new Map(),mode);
   const h=ctx.HoraryAnalytics.calculatorHeaders('abc');
   assert.equal(h['X-Calculator-Analytics'],mode?'test':'live');
   assert.equal(h['X-Calculator-Chart'],'abc');
   assert(!JSON.stringify(ctx.dataLayer).includes('Calculator-Chart'));
 }
});

test('Google to article to calculator preserves language and drops private data',()=>{
 const base='https://www.askhorary.app',store=new Map(),calls=[];
 run('production','yes',base+'/en/articles/methods?secret=PRIVATE',store,false,'https://www.google.co.uk/search?q=SECRET');
 run('production','yes',base+'/ru',store);
 const page=run('production','yes',base+'/ru/horary-calculator',store,false,'',calls);
 assert.equal(calls.length,2);
 assert.equal(calls[1].path,'/api/journey');
 assert.equal(calls[0].path,'/api/chart/open/ru');
 const headers=page.ctx.HoraryAnalytics.calculatorHeaders();
 assert.equal(headers['X-Calculator-Source'],'google');
 assert.equal(headers['X-Calculator-Article'],'/en/articles/methods');
 assert.deepEqual(calls[0].headers,headers);
 assert(!/PRIVATE|SECRET/.test(JSON.stringify([calls,...store])));
 run('production','yes',base+'/ru/horary-calculator',store,false,'https://www.bing.com/',calls);
 assert.equal(calls[2].headers['X-Calculator-Source'],'bing');
 assert(!calls[2].headers['X-Calculator-Article']);
 run('production','no',base+'/ru/horary-calculator',store,false,'',calls);
 assert.equal(calls.length,4);
});
test('calculator distinguishes paid, hidden and expired sources',()=>{
 const url='https://www.askhorary.app/en/horary-calculator';
 const store=new Map([['askhorary.calc-source',JSON.stringify({source:'google',seen:Date.now()-1900000})]]);
 const source=(query,ref='')=>run('production','yes',url+query,store,false,ref).ctx.HoraryAnalytics.calculatorHeaders()['X-Calculator-Source'];
 assert.equal(source(''),'direct');
 assert.equal(source('?gclid=PRIVATE'),'google_ads');
 assert.equal(source('','https://google.com.fake.test/'),'other');
});

test('journey sends only allowed fields and no preview, private or declined activity',()=>{
 for(const [env,choice] of [['production','yes'],['production','no'],['preview','yes']]){
   const calls=[], {ctx,listeners}=run(env,choice,'https://www.askhorary.app/tr/does-he-love-me?PRIVATE',new Map(),false,'',calls);
   for(const name of ['question_started','reading_submitted','reading_completed'])ctx.HoraryAnalytics.track(name,{question:'PRIVATE'});
   listeners.horaryview();
   assert(!JSON.stringify(calls).includes('PRIVATE'));
   assert.deepEqual(calls.map(x=>JSON.parse(x.body).step),env==='production'&&choice==='yes'?['open','start','submit','answer','read']:[]);
 }
});

test('Pinterest pin to calculator and answer, separate save click, no private parameters',()=>{
 const store=new Map(),base='https://www.askhorary.app/en';
 const a=run('production','yes',base+'/articles/how-to-read-horary-chart?utm_source=pinterest&utm_campaign=horary_month01&utm_content=read_en&question=PRIVATE',store);
 assert.equal(events(a.ctx).filter(e=>e.name==='pinterest_landing').length,1);
 a.listeners.click({target:{closest:()=>({classList:{contains:c=>c==='pinterest-save'}})}});
 assert.equal(events(a.ctx).at(-1).name,'pinterest_save_click');
 const b=run('production','yes',base+'/horary-calculator',store);
 assert.equal(b.ctx.HoraryAnalytics.calculatorHeaders()['X-Calculator-Source'],'pinterest');
 b.ctx.HoraryAnalytics.track('reading_completed');
 assert.equal(events(b.ctx).at(-1).campaign_content,'read_en');
 assert(!events(b.ctx).some(e=>e.name==='pinterest_landing'));
 assert(!JSON.stringify(a.ctx.dataLayer).includes('PRIVATE'));
 assert(!events(run('production','yes',base+'?utm_source=google',store).ctx)[0].campaign_source);
});
test('Pinterest referrals, saved article and untrusted tags',()=>{
 for(const [content,expected] of [['methods_en','methods_en'],['PRIVATE_en',undefined]]){
  const a=run('production','yes','https://www.askhorary.app/en/articles/methods?utm_campaign=horary_save&utm_content='+content,new Map(),false,'https://pin.it/abc');
  assert.equal(events(a.ctx)[0].campaign_source,'pinterest');
  assert.equal(events(a.ctx)[0].campaign_content,expected);
  assert(!JSON.stringify(a.ctx.dataLayer).includes('PRIVATE'));
 }
});

test('AI referrals survive internal navigation and stay separate from conventional search',()=>{
 const base='https://www.askhorary.app/en';
 for(const [host,expected] of Object.entries({'chatgpt.com':'chatgpt','chat.openai.com':'chatgpt','www.perplexity.ai':'perplexity','gemini.google.com':'gemini','claude.ai':'claude','copilot.microsoft.com':'copilot','grok.com':'grok','chat.deepseek.com':'deepseek'})){
  const store=new Map();
  const a=run('production','yes',base+'/articles/methods',store,false,'https://'+host+'/PRIVATE');
  assert.equal(a.ctx.HoraryAnalytics.calculatorHeaders()['X-Calculator-Source'],expected);
  const b=run('production','yes',base+'/horary-calculator',store);
  b.ctx.HoraryAnalytics.track('reading_completed');
  assert.equal(events(b.ctx).at(-1).ai_service,expected);
  assert(!JSON.stringify(a.ctx.dataLayer).includes('PRIVATE'));
  assert.equal(events(run('production','yes',base,store,false,'https://www.bing.com/').ctx)[0].ai_service,undefined);
 }
 for(const source of ['chatgpt.com.evil.test','fakeclaude.ai','PRIVATE']){
  const a=run('production','yes',base+'?utm_source='+source);
  assert.equal(events(a.ctx)[0].ai_service,undefined);
 }
 assert.equal(events(run('production','yes',base+'?utm_source=chatgpt.com').ctx)[0].ai_service,'chatgpt');
});
