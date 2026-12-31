(() => {
  const config=document.currentScript.dataset;
  const live=config.environment==='production' && ['www.askhorary.app','askhorary.app'].includes(location.hostname);
  const languages=JSON.parse(config.languages||'["ru","en"]');
  const language=languages.includes(document.documentElement.lang)?document.documentElement.lang:'ru';
  const eventNames=new Set(['pinterest_landing','pinterest_save_click','sky_open','sky_calculated','sky_calculator','chart_built','chart_ai_opened','article_viewed','article_question_clicked','landing_view','question_started','city_selected','reading_submitted','reading_completed','reading_failed','demo_viewed','archive_opened','share_created','shared_reading_viewed','feedback_sent','chart_downloaded','voice_started','voice_completed','voice_failed','voice_submitted','voice_cancelled']);
  const cleanURL=value=>{try{const u=new URL(value,location.origin);return u.origin+u.pathname;}catch{return '';}};
  const referrer=(()=>{try{return new URL(document.referrer).origin+'/';}catch{return '';}})();
  let allowed=false,started=false;
  const key='askhorary.analytics';
  const testKey='askhorary.analytics.test';
  let testMode=false;try{testMode=localStorage.getItem(testKey)==='yes';}catch{}
  const tools=JSON.parse(config.tools||'[]');
  const articles=new Set(JSON.parse(config.articles||'[]'));
  const articlePath=value=>{try{const u=new URL(value,location.origin),parts=u.pathname.replace(/\/$/,'').split('/');return u.origin===location.origin&&languages.includes(parts[1])&&parts[2]==='articles'&&parts.length===4&&articles.has(parts[3])?u.pathname.replace(/\/$/,''):'';}catch{return '';}};
  const currentArticle=articlePath(location.href);
  const contextKey='askhorary.article-context';
  const timeout=30*60*1000;
  let context=null;
  function attribution(){
    const now=Date.now();
    if(!context){try{context=JSON.parse(sessionStorage.getItem(contextKey));}catch{}}
    if(!context||!articlePath(context.path)||!Number.isFinite(context.seen)||now-context.seen>=timeout||now<context.seen)context=null;
    if(currentArticle)context={path:currentArticle,seen:now};
    if(context){context={path:articlePath(context.path),seen:now};try{sessionStorage.setItem(contextKey,JSON.stringify(context));}catch{}}
    else{try{sessionStorage.removeItem(contextKey);}catch{}}
    return context?.path||'(none)';
  }
  // Only public, known routes. Never include question text, query strings or share tokens.
  const path=new URL(location.href).pathname.replace(/\/$/,'') || '/';
  const routeParts=path.split('/').filter(Boolean);
  const publicRoute=currentArticle||(languages.includes(routeParts[0])&&(routeParts.length===1||(routeParts.length===2&&['about','technical','articles',...tools].includes(routeParts[1])))?path:'/');
  const diagnostics=document.createElement('small');
  diagnostics.setAttribute('role','status');
  diagnostics.hidden=true;
  function showState(state){
    if(!testMode||!allowed)return;
    diagnostics.hidden=false;
    const labels=language==='ru'
      ? {loading:'Загрузка тега',loaded:'Тег загружен. Доставку событий проверяйте в DebugView.',error:'Ошибка загрузки тега. Проверьте сеть и блокировщики.'}
      : {loading:'Loading tag',loaded:'Tag loaded. Check event delivery in DebugView.',error:'Tag failed to load. Check network and blockers.'};
    diagnostics.textContent='GA4 · '+labels[state];
  }
  function load(src,route,google=false){
    const s=document.createElement('script');
    s.src=src;s.defer=true;
    if(route)s.dataset.route=route;
    if(google&&testMode){
      showState('loading');
      s.onload=()=>showState('loaded');
      s.onerror=()=>showState('error');
    }
    document.head.appendChild(s);
  }
  const timings={start:0,reading:null,first:true};
  function journey(step,duration=null,reason=''){
    if(!live||!allowed||typeof fetch!=='function'||publicRoute==='/'||location.hash.startsWith('#share='))return;
    const h=calculatorHeaders();
    if(!h['X-Calculator-Analytics'])return;
    const last=attribution();
    if(last==='(none)')delete h['X-Calculator-Article'];
    else h['X-Calculator-Article']=last;
    fetch('/api/journey',{method:'POST',keepalive:true,headers:{...h,'Content-Type':'application/json'},
      body:JSON.stringify({page:publicRoute,step,duration,reason})}).catch(()=>{});
  }
  function finishReading(resume=false){
    if(timings.reading===null)return;
    if(timings.reading>0)journey('read',Math.min(3600000,Math.max(0,Date.now()-timings.reading)));
    timings.reading=resume?0:null;
  }
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden)finishReading(true);
    else if(timings.reading===0)timings.reading=Date.now();
  });
  document.addEventListener('horaryview',()=>finishReading());
  window.addEventListener?.('pagehide',()=>finishReading());
  function track(name,details={}){
    if(!live||!allowed||!eventNames.has(name))return;
    if(name.startsWith('voice_'))journey(name);
    if(name==='question_started')journey('start');
    if(name==='reading_submitted'){
      journey('submit',timings.first?Math.min(3600000,Math.max(0,Date.now()-timings.start)):null);
      timings.first=false;
    }
    if(name==='reading_failed')journey('fail',null,details.reason||'other');
    if(name==='reading_completed'){journey('answer');timings.reading=document.hidden?0:Date.now();}
    const data={...entry?.campaign,language,site_language:language,app_version:config.version,environment:'production',page_location:cleanURL(location.href),page_referrer:referrer,page_title:document.title,article_path:attribution(),traffic_mode:testMode?'test':'live'};
    if(testMode)data.debug_mode=true;
    if(Number.isFinite(details.duration_ms))data.duration_ms=Math.max(0,Math.round(details.duration_ms));
    if(['network','validation','rate_limit','server','unknown'].includes(details.error_type))data.error_type=details.error_type;
    if(['yes','no'].includes(details.feedback))data.feedback=details.feedback;
    window.gtag('event',name,data);
  }
  const sourceKey='askhorary.calc-source';
  let entry=null;
  const monthPins=new Set('lilly keys calculator ex moon contact read job time houses questions birth'.split(' ').map(k=>k+'_en'));
  function pinCampaign(name,content){
    // Accept only known pin IDs or public article names, even from session storage.
    const savedArticle=name==='horary_save' && typeof content==='string' &&
      languages.some(code=>content.endsWith('_'+code)&&articles.has(content.slice(0,-code.length-1)));
    const valid=savedArticle||(name==='horary_month01'&&monthPins.has(content));
    return {campaign_source:'pinterest',campaign_medium:'social',
      campaign_name:valid?name:'pinterest_referral',...(valid?{campaign_content:content}:{})};
  }
  const aiHosts={
    chatgpt:['chatgpt.com','chat.openai.com'],perplexity:['perplexity.ai','pplx.ai'],
    claude:['claude.ai'],gemini:['gemini.google.com'],copilot:['copilot.microsoft.com','copilot.cloud.microsoft'],
    grok:['grok.com'],deepseek:['chat.deepseek.com']
  };
  function aiSource(name){
    return Object.keys(aiHosts).find(id=>name===id||aiHosts[id].some(h=>name===h||name.endsWith('.'+h)));
  }
  function rememberEntry(){
    const now=Date.now(),url=new URL(location.href);
    const host=referrer?new URL(referrer).hostname:'';
    const external=host&&!['www.askhorary.app','askhorary.app'].includes(host);
    const tag=(url.searchParams.get('utm_source')||'').toLowerCase();
    const paid=url.searchParams.has('gclid')||(tag==='google'&&/^(cpc|ppc|paid|paidsearch)$/i.test(url.searchParams.get('utm_medium')));
    let saved;
    try{saved=JSON.parse(sessionStorage.getItem(sourceKey));}catch{}
    const fresh=saved&&Number.isFinite(saved.seen)&&now>=saved.seen&&now-saved.seen<timeout;
    const channels=[...Object.keys(aiHosts),'google','google_ads','bing','yandex','duckduckgo','pinterest','social','ai','other','direct'];
    let source='direct';
    if(external||tag||paid){
      context=null;
      try{sessionStorage.removeItem(contextKey);}catch{}
      const name=tag||host;
      if(paid)source='google_ads';
      else if(name==='pinterest'||/(^|\.)(pin\.it|pinterest\.(com|[a-z]{2}|co\.uk|com\.[a-z]{2}))$/.test(name))source='pinterest';
      else if(name==='google'||/^(www\.|search\.)?google\.(com|[a-z]{2}|co\.[a-z]{2}|com\.[a-z]{2})$/.test(name))source='google';
      else if(/^(www\.)?(bing|duckduckgo)(\.com)?$/.test(name))source=name.includes('bing')?'bing':'duckduckgo';
      else if(/^(www\.)?yandex(\.(ru|com|by|kz))?$/.test(name))source='yandex';
      else if(aiSource(name))source=aiSource(name);
      else if(/(^|\.)(reddit|facebook|instagram|linkedin|twitter|x|youtube|telegram|t\.me|t\.co)(\.com)?$/.test(name))source='social';
      else source='other';
    }else if(fresh&&channels.includes(saved.source))source=saved.source;
    const landing=source==='pinterest'&&Boolean(external||tag);
    const campaign=Object.hasOwn(aiHosts,source)?
      {campaign_source:source,campaign_medium:'referral',campaign_name:'ai_referral',ai_service:source}:
      source!=='pinterest'?{}:landing?
      pinCampaign(url.searchParams.get('utm_campaign'),url.searchParams.get('utm_content')):
      pinCampaign(saved?.campaign?.campaign_name,saved?.campaign?.campaign_content);
    entry={source,article:attribution(),seen:now,campaign,landing};
    try{sessionStorage.setItem(sourceKey,JSON.stringify({source,seen:now,campaign}));}catch{}
    if(path==='/'+language+'/horary-calculator'&&!location.hash.startsWith('#share=')){
      const headers=calculatorHeaders();
      if(headers['X-Calculator-Source'])fetch('/api/chart/open/'+language,{method:'POST',headers,keepalive:true}).catch(()=>{});
    }
  }
  function calculatorHeaders(id){
    if(!live||!allowed)return {};
    try{if(localStorage.getItem(key)!=='yes')return {};}catch{return {};}
    return {'X-Calculator-Analytics':testMode?'test':'live',...(id?{'X-Calculator-Chart':id}:
      entry?{'X-Calculator-Source':entry.source,...(entry.article!=='(none)'?{'X-Calculator-Article':entry.article}:{})}:{})};
  }
  window.HoraryAnalytics={track,calculatorHeaders};
  if(!live)return;
  const english=language==='en';
  const consentSource=['Analytics preferences','Allow usage and speed analytics (Google Analytics and Vercel)? Your questions, answers and city are never sent. You can change this choice in the footer.','Allow','Decline','How Google uses data','Test analytics:','on','off'];
  const messages=window.HORARY_LOCALE?.messages||{};
  const local=!['ru','en'].includes(language)?consentSource.map(text=>messages[text]||text):null;
  if(local)local[5]+=' ';
  function start(){
    if(started)return;started=true;allowed=true;rememberEntry();timings.start=Date.now();journey('open');
    window.va=window.va||function(){(window.vaq=window.vaq||[]).push(arguments);};
    window.si=window.si||function(){(window.siq=window.siq||[]).push(arguments);};
    const before=e=>({...e,url:cleanURL(e.url)});
    window.va('beforeSend',before);window.si('beforeSend',before);
    if(!testMode){load('/_vercel/insights/script.js');load('/_vercel/speed-insights/script.js',publicRoute);}
    window.dataLayer=window.dataLayer||[];window.gtag=function(){window.dataLayer.push(arguments);};
    window.gtag('consent','default',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    window.gtag('js',new Date());
    window.gtag('config','G-ZH7Z2S8T3L',{...entry.campaign,send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,page_location:cleanURL(location.href),page_referrer:referrer,page_title:document.title,traffic_mode:testMode?'test':'live',...(testMode?{debug_mode:true}:{})});
    load('https://www.googletagmanager.com/gtag/js?id=G-ZH7Z2S8T3L',null,true);
    window.gtag('event','page_view',{...entry.campaign,page_location:cleanURL(location.href),page_referrer:referrer,page_title:document.title,language,site_language:language,app_version:config.version,environment:'production',article_path:attribution(),traffic_mode:testMode?'test':'live',...(testMode?{debug_mode:true}:{})});
    if(entry.landing)track('pinterest_landing');
    if(currentArticle)track('article_viewed');
    if(document.getElementById('questionForm')&&!location.hash.startsWith('#share='))track('landing_view');
  }
  document.addEventListener('click',e=>{
    const link=e.target.closest('a[href]');if(!currentArticle||!link)return;
    if(link.classList?.contains('pinterest-save')){track('pinterest_save_click');return;}
    try{const u=new URL(link.href,location.origin);if(u.origin===location.origin&&languages.some(code=>u.pathname==='/'+code||u.pathname==='/'+code+'/'||tools.some(slug=>u.pathname==='/'+code+'/'+slug)))track('article_question_clicked');}catch{}
  });
  const panel=document.createElement('section');panel.className='analytics-consent';panel.setAttribute('aria-label',local?local[0]:(english?'Analytics preferences':'Настройки аналитики'));
  const message=document.createElement('p');message.textContent=local?local[1]:english?'Allow usage and speed analytics (Google Analytics and Vercel)? Your questions, answers and city are never sent. You can change this choice in the footer.':'Разрешить аналитику посещений и скорости (Google Analytics и Vercel)? Вопросы, ответы и город не передаются. Выбор можно изменить внизу страницы.';
  function choose(value){try{localStorage.setItem(key,value);}catch{}panel.hidden=true;if(value==='yes'){start();document.dispatchEvent(new Event('skyConsent'));}else{if(allowed&&typeof fetch==='function')fetch('/api/journey',{method:'DELETE',keepalive:true}).catch(()=>{});
    allowed=false;context=null;entry=null;try{sessionStorage.removeItem(sourceKey);sessionStorage.removeItem(contextKey);}catch{}if(started)location.reload();}}
  const yes=document.createElement('button');yes.textContent=local?local[2]:english?'Allow':'Разрешить';yes.onclick=()=>choose('yes');
  const no=document.createElement('button');no.textContent=local?local[3]:english?'Decline':'Отказаться';no.onclick=()=>choose('no');
  const info=document.createElement('a');info.href='https://policies.google.com/technologies/partner-sites';info.target='_blank';info.rel='noopener noreferrer';info.textContent=local?local[4]:english?'How Google uses data':'Как Google использует данные';
  const testToggle=document.createElement('button');testToggle.type='button';
  function testLabel(){testToggle.textContent=local?local[5]+(testMode?local[6]:local[7]):english?'Test analytics: '+(testMode?'on':'off'):'Тестовая аналитика: '+(testMode?'вкл':'выкл');}
  testLabel();testToggle.onclick=()=>{testMode=!testMode;try{sessionStorage.removeItem(sourceKey);localStorage.setItem(testKey,testMode?'yes':'no');sessionStorage.removeItem(contextKey);}catch{}context=null;testLabel();if(started)location.reload();};
  panel.append(message,yes,no,info,testToggle,diagnostics);document.body.append(panel);
  const settings=document.createElement('button');settings.className='text-btn';settings.textContent=local?local[0]:english?'Analytics settings':'Настройки аналитики';settings.onclick=()=>{panel.hidden=false;yes.focus();};(document.querySelector('footer')||document.body).append(settings);
  let choice;try{choice=localStorage.getItem(key);}catch{}if(choice){panel.hidden=true;if(choice==='yes')start();}
})();
