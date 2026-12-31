(() => {
  const aiNames={chatgpt:'ChatGPT',perplexity:'Perplexity',claude:'Claude',gemini:'Gemini',copilot:'Microsoft Copilot',grok:'Grok',deepseek:'DeepSeek'};
  const $ = id => document.getElementById(id);
  const scope = () => $('reportScope').value;
  const count = n => Number(n).toLocaleString('ru-RU');
  const node = (tag, text) => {const el=document.createElement(tag);el.textContent=text;return el;};
  const messages = {'Report not found.':'Разбор удалён или не найден.','Incorrect password.':'Неверный пароль.','Too many sign-in attempts. Wait 15 minutes.':'Слишком много попыток. Подождите 15 минут.','Admin access is not configured.':'Доступ администратора ещё не настроен.','Sign in to view statistics.':'Войдите, чтобы посмотреть статистику.'};
  async function api(path, body) {
    const r=await fetch('/api/admin/'+path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
    const data=await r.json();
    if(!r.ok){const err=Error(messages[data.detail]||'Не удалось загрузить данные. Попробуйте ещё раз.');err.status=r.status;throw err;}
    return data;
  }
  function authenticated(value){$('adminLogin').hidden=value;$('dashboard').hidden=!value;$('logout').hidden=!value;if(!value)$('questionsList').replaceChildren();}
  function fail(e){$('adminError').textContent=e.message;$('adminError').hidden=false;}
  function breakdown(id, rows, labels={}){
    const target=$(id);target.replaceChildren();
    if(!rows.length){target.append(node('p','Пока нет данных'));return;}
    for(const row of rows){const line=node('p','');line.className='admin-breakdown';line.append(node('span',labels[row.label]||row.label),node('strong',count(row.count)));target.append(line);}
  }
  function renderCalculator(calc){
    const select=$('calcPeriod'), metrics=$('calcMetrics'), dates=$('calcDates'), rates=$('calcRates');
    const date=s=>s.split('-').reverse().join('.');
    const percent=(n,total)=>total?(100*n/total).toLocaleString('ru-RU',{maximumFractionDigits:1})+'%':'нет данных';
    const dim=$('calcDim'), rows=$('calcRows');
    const names={...aiNames,google:'Google',google_ads:'Google Ads',pinterest:'Pinterest',bing:'Bing',yandex:'Яндекс',duckduckgo:'DuckDuckGo',ai:'ИИ без детализации',social:'Соцсети',other:'Другие сайты',direct:'Прямой или неизвестный'};
    const display=Intl.DisplayNames?new Intl.DisplayNames(['ru'],{type:'language'}):null;
    function breakdown(p){
      const key=dim.value;
      $('calcGroup').textContent={sources:'Источник',articles:'Последняя статья',languages:'Язык',paths:'Google → статья → язык'}[key];
      for(const r of p[key]||[]){
        if(key==='paths'&&r.source!=='google')continue;
        const tr=node('tr',''), td=node('td','');
        const lang=r.language?(display?.of(r.language)||r.language.toUpperCase()):'';
        if(key==='sources')td.textContent=names[r.source]||'Нет данных';
        else if(key==='languages')td.textContent=lang;
        else{
          if(r.article){
            const link=node('a',r.article);link.href=r.article;link.target='_blank';link.rel='noopener noreferrer';td.append(link);
          }else td.textContent=r.article===null?'Нет данных':'Без статьи';
          if(key==='paths')td.append(node('span',' → '+lang));
        }
        tr.append(td,...[r.arrivals,r.google,r.visitors,r.downloads,r.requests,r.answers].map(v=>node('td',count(v))),
          node('td',percent(r.visitors,r.arrivals)),node('td',percent(r.requests,r.visitors)));
        rows.append(tr);
      }
      if(!rows.children.length){
        const tr=node('tr',''),td=node('td','За выбранный период переходов пока нет');td.colSpan=9;tr.append(td);rows.append(tr);
      }
    }
    dim.onchange=select.onchange=()=>{
      rows.replaceChildren();
      $('skyRows').replaceChildren();
      metrics.replaceChildren();
      rates.textContent='';
      const p=calc?.periods[select.value];
      if(!p){dates.textContent='Статистика временно недоступна';return;}
      if(p.last_day<calc.started){dates.textContent='Сбор начался '+date(calc.started)+'. За этот период данных нет.';return;}
      const partial=p.first_day && p.first_day<=calc.started;
      dates.textContent=date(!p.first_day||partial?calc.started:p.first_day)+' – '+date(p.last_day)+(partial?' · неполный период':'')+' · '+count(p.charts)+' карт';
      breakdown(p);
      const labels={'moon-phase-today':'Фаза Луны сегодня','retrograde-planets-today':'Ретроградные планеты сегодня','planetary-hours':'Планетарные часы','rising-sign-calculator':'Асцендент','moon-sign-calculator':'Знак Луны','sky-today':'Небо дня','birth-chart':'Натальная карта','synastry':'Синастрия','planetary-positions':'Положение планет','void-of-course-moon':'Луна без курса','retrograde-planets-2027':'Ретроградность 2027','moon-calendar-2027':'Лунный календарь','mercury-retrograde-today':'Меркурий сегодня'};
      'sun moon mercury venus mars jupiter saturn uranus neptune pluto'.split(' ').forEach((name,i)=>{
        labels[name+'-sign-today']='Солнце Луна Меркурий Венера Марс Юпитер Сатурн Уран Нептун Плутон'.split(' ')[i]+' · знак сегодня';
      });
      for(const item of p.sky||[]){
        const tr=node('tr','');
        tr.append(...[labels[item.tool],item.language.toUpperCase(),item.opens,item.google,item.calculated??0,item.clicks].map(v=>node('td',v)));
        $('skyRows').append(tr);
      }
      if(!p.sky?.length){const tr=node('tr',''),td=node('td','За период пока нет данных');td.colSpan=6;tr.append(td);$('skyRows').append(tr);}
      const values=[['Открыли калькулятор',p.arrivals],['Построили карту',p.visitors],['Начали скачивание',p.downloads],['Запросили разбор ИИ',p.requests],['Из них после скачивания той же карты',p.after_download],['Получили готовый разбор',p.answers]];
      for(const [label,value] of values){
        const card=node('article','');card.className='admin-metric';
        card.append(node('span',label),node('strong',count(value)));metrics.append(card);
      }
      rates.textContent='Скачивание · '+percent(p.downloads,p.visitors)+' (PNG '+count(p.png)+', SVG '+count(p.svg)+'). Запрос ИИ · '+percent(p.requests,p.visitors)+'. Среди скачавших запросили ИИ · '+percent(p.after_download,p.downloads)+'.';
    };
    select.onchange();
  }
  function renderJourney(data){
    const {groups,retention,available}=data.journey,total=groups.total?.[0];
    const rate=(a,b)=>b?(100*a/b).toLocaleString('ru-RU',{maximumFractionDigits:1})+'%':'–';
    const seconds=v=>v==null?'–':count(v)+' с';
    const values=[['Открыли сайт',total?.opens],['Начали вопрос',total?.starts],['Отправили',total?.submits],['Получили ответ',total?.answers],['До отправки',seconds(total?.seconds_to_submit)],['С ответом за период',seconds(total?.seconds_read)]];
    $('journeyCards').replaceChildren(...values.map(([k,v])=>{
      const card=node('article','');card.className='admin-metric';
      card.append(node('span',k),node('strong',v??'–'));return card;
    }));
    const select=$('journeyBy');
    if(!$('sampleJourney')&&!groups.ai_service?.length)select.value='article';
    select.onchange=()=>{
      const rows=$('journeyRows');rows.replaceChildren();
      const display=Intl.DisplayNames?new Intl.DisplayNames(['ru'],{type:select.value==='country'?'region':'language'}):null;
      for(const item of groups[select.value]||[]){
        const tr=node('tr',''),td=node('td','');
        if(item.label.startsWith('/')){
          const a=node('a',item.label);a.href=item.label;a.target='_blank';a.rel='noopener noreferrer';td.append(a);
        }else if(select.value==='ai_service')td.textContent=aiNames[item.label]||item.label;
        else td.textContent=item.label==='?'?'Неизвестно':display?.of(item.label)||item.label;
        tr.append(td,...[item.opens,item.starts,item.submits,item.answers,rate(item.answers,item.opens)].map(v=>node('td',v)));rows.append(tr);
      }
      if(!rows.children.length){const tr=node('tr',''),td=node('td',available?'Пока нет данных':'Статистика пока недоступна');td.colSpan=6;tr.append(td);rows.append(tr);}
    };
    select.onchange();
    const reasons={limit:'Лимит',validation:'Ввод',quota:'Квота ИИ',network:'Сеть',provider:'Провайдер',service:'Сервис',format:'Сбой или формат ответа',other:'Другие'};
    const voiceLabels={started:'Начали запись',completed:'Распознано',submitted:'Отправили после диктовки',cancelled:'Отменили',failed:'Ошибки'};
    $('voiceStats').replaceChildren(...Object.entries(voiceLabels).map(([key,label])=>{
      const row=data.journey.voice?.find(r=>r.step==='voice_'+key);
      const card=document.createElement('div'), value=document.createElement('strong');
      value.textContent=available && data.journey.voice ? (row?.events||0)+' / '+(row?.browsers||0) : '—';
      card.append(label,document.createElement('br'),value);
      return card;
    }));
    $('journeyErrors').textContent=(groups.error||[]).map(r=>reasons[r.label]+' · '+r.errors).join(' / ')||'Нет зарегистрированных ошибок';
    $('journeyRetention').textContent=retention.map(r=>'День '+r.n+' · '+(r.eligible?r.returned+' из '+r.eligible+' ('+rate(r.returned,r.eligible)+')':'–')).join(' / ');
  }
  if($('sampleJourney')){
    const sample=(label,opens,starts,submits,answers)=>({label,opens,starts,submits,answers});
    renderJourney({journey:{available:true,
      voice:[{step:'voice_started',events:8,browsers:6},{step:'voice_completed',events:6,browsers:5},
             {step:'voice_submitted',events:4,browsers:4},{step:'voice_cancelled',events:1,browsers:1},
             {step:'voice_failed',events:1,browsers:1}],
      retention:[{n:1,eligible:20,returned:3},{n:7,eligible:15,returned:2},{n:30,eligible:0,returned:0}],
      groups:{ai_service:[sample('chatgpt',16,11,8,7),sample('perplexity',9,6,5,4),sample('claude',7,5,4,4),sample('gemini',5,3,2,1),sample('copilot',4,2,1,1),sample('deepseek',3,2,1,1),sample('grok',2,1,1,1)],total:[{...sample('all',80,43,34,31),seconds_to_submit:52,seconds_read:94}],
        article:[sample('/tr/articles/will-my-ex-return',13,9,7,6),sample('/de/articles/methods',10,5,3,3)],
        page:[sample('/tr/does-he-love-me',30,18,15,14),sample('/de/will-he-text-me',25,15,11,10),sample('/ja/horary-calculator',25,10,8,7)],
        country:[sample('TR',30,18,15,14),sample('DE',25,15,11,10),sample('JP',25,10,8,7)],
        language:[sample('tr',30,18,15,14),sample('de',25,15,11,10),sample('ja',25,10,8,7)],
        error:[{label:'limit',errors:2},{label:'network',errors:1}]}}});
    return;
  }
  function render(data){
    renderJourney(data);
    renderCalculator(data.calculator);
    const t=data.totals;
    const costs=data.costs,money=value=>value==null?'Нет данных':new Intl.NumberFormat('ru-RU',{style:'currency',currency:'USD',minimumFractionDigits:4,maximumFractionDigits:6}).format(value);
    const costValues=[['ИИ на архив за всё время',t.browser_archives&&costs.included_reports?costs.estimated_total_usd/t.browser_archives:null],['Выбранные разборы',costs.included_reports?costs.estimated_total_usd:null],['Текущий месяц · UTC',costs.included_reports?costs.estimated_month_usd:null],['В среднем на разбор',costs.estimated_average_usd]];
    $('costMetrics').replaceChildren(...costValues.map(([label,value])=>{const card=node('article','');card.className='admin-metric';card.append(node('span',label),node('strong',money(value)));return card;}));
    $('costCoverage').textContent=`Учтено разборов: ${costs.included_reports}. Без данных о токенах или известного тарифа: ${costs.excluded_reports}. Тарифы проверены ${costs.rates_checked}.`;
    $('costModels').replaceChildren(...costs.models.map(row=>{const p=node('p','');p.className='admin-breakdown';p.append(node('span',row.model),node('strong',money(row.estimated_usd)));return p;}));
    const values=[['За 24 часа',t.last_24h],['За последние 7 × 24 ч',t.last_7d],['Всего сохранено',t.reports],['Архивов браузеров',t.browser_archives],['Публичных ссылок',t.shared],['Полезно / не полезно',count(t.helpful)+' / '+count(t.not_helpful)],['Входных токенов',t.input_tokens],['Выходных токенов',t.output_tokens]];
    $('metrics').replaceChildren(...values.map(([label,value])=>{const card=node('article','');card.className='admin-metric';card.append(node('span',label),node('strong',typeof value==='string'?value:count(value)));return card;}));
    $('updated').textContent='Обновлено: '+new Date(data.generated_at*1000).toLocaleString('ru-RU');
    const languageNames={ru:'Русский',en:'English',de:'Deutsch',fr:'Français',es:'Español',pt:'Português',tr:'Türkçe',it:'Italiano',pl:'Polski',uk:'Українська',nl:'Nederlands',cs:'Čeština',ja:'日本語',az:'Azərbaycanca',el:'Ελληνικά',ro:'Română'};
    const cards=[['Архивов с 2+ вопросами',t.returning_archives],['Повторных вопросов',t.repeat_questions],['Архивов с возвратом в другой день',t.returned_later],['Ответов с текстом',t.answers]];
    $('repeatMetrics').replaceChildren(...cards.map(([label,value])=>{
      const card=node('article','');card.className='admin-metric';
      card.append(node('span',label),node('strong',count(value)));return card;
    }));
    const outcomes=[['Произошло',t.happened],['Не произошло',t.missed],['Пока неизвестно',t.pending],['Без отметки',t.reports-t.happened-t.missed-t.pending]];
    const bar=$('outcomeBar'),legend=$('outcomeLegend');
    bar.replaceChildren();legend.replaceChildren();
    for(const [label,n] of outcomes){
      const part=node('span','');part.style.flexGrow=String(n);bar.append(part);
      const key=node('span',label+' · '+count(n));legend.append(key);
    }
    const rated=t.helpful+t.not_helpful;
    $('ratingSummary').textContent=rated?'Полезно для '+count(t.helpful)+' из '+count(rated)+' оценённых разборов ('+Math.round(t.helpful*100/rated)+'%). Без оценки: '+count(t.reports-rated)+'.':'Оценок полезности пока нет.';
    const rows=$('languageRows');rows.replaceChildren();
    for(const r of data.languages){
      const tr=node('tr',''),cost=costs.by_language[r.label];
      const cells=[languageNames[r.label]||r.label,r.count,r.answers,r.archives,r.rated?r.helpful+' / '+r.rated:'Нет оценок',cost?.included_reports?money(cost.estimated_total_usd):'Нет данных',(cost?.included_reports||0)+' / '+r.count];
      tr.append(...cells.map(v=>node('td',v)));rows.append(tr);
    }
    if(!data.languages.length){
      const tr=node('tr',''),td=node('td','Пока нет сохранённых разборов');td.colSpan=7;tr.append(td);rows.append(tr);
    }
    breakdown('topics',data.topics,{general:'Общие вопросы',career:'Работа',relationships:'Отношения',home:'Дом и переезд',study:'Учёба',travel:'Путешествия',friendship:'Друзья'});breakdown('models',data.models);
    const q=data.quota;$('quotaText').textContent=`${q.month}: ${count(q.reservations)} из ${q.limit} вызовов · резерв $${(q.reservations*q.reserve_per_call).toFixed(2)} · осталось ${Math.max(0,q.limit-q.reservations)} вызовов`;$('quotaBar').value=q.reservations;
    $('dailyRows').replaceChildren(...data.daily.map(d=>{const tr=node('tr','');tr.append(node('td',d.day),node('td',count(d.reports)),node('td',count(d.answers)),node('td',count(d.archives)));return tr;}));
    const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 960 230');svg.setAttribute('role','img');svg.setAttribute('aria-label','Сохранённые разборы за последние 30 дней; точные значения в таблице ниже.');
    const max=Math.max(1,...data.daily.map(d=>d.reports));
    data.daily.forEach((d,i)=>{const h=160*d.reports/max,rect=document.createElementNS(ns,'rect');for(const [k,v] of Object.entries({x:10+i*31,y:180-h,width:22,height:Math.max(h,1),rx:3,fill:d.reports?'#397455':'#dde3d8'}))rect.setAttribute(k,v);const title=document.createElementNS(ns,'title');title.textContent=d.day+': '+d.reports;rect.append(title);svg.append(rect);if(i%5===0||i===29){const text=document.createElementNS(ns,'text');text.setAttribute('x',10+i*31);text.setAttribute('y','210');text.setAttribute('font-size','12');text.textContent=d.day.slice(5);svg.append(text);}});
    $('dailyChart').replaceChildren(svg);
  }
  let questionsPage=1;
  async function loadQuestions(page=1){
    $('questionsPrev').disabled=true;$('questionsNext').disabled=true;
    $('questionsStatus').textContent='Загружаем вопросы…';
    try{
      const data=await api('questions?page='+page+'&scope='+scope());questionsPage=data.page;
      $('questionsList').replaceChildren();
      for(const row of data.items){
        const card=node('article','');card.className='admin-question';
        const title=node('h3',row.question);
        const meta=node('p',new Date(row.created).toLocaleString('ru-RU')+' · '+row.city+' · '+row.language.toUpperCase()+' · '+row.model);meta.className='hint';
        const details=node('details',''),summary=node('summary','Посмотреть ответ'),body=node('div','');
        details.append(summary,body);let loaded=false;
        details.addEventListener('toggle',async()=>{
          if(!details.open||loaded)return;loaded=true;body.textContent='Загружаем ответ…';
          try{
            const report=await api('questions/'+encodeURIComponent(row.id)),answer=report.answer;
            body.replaceChildren();
            if(!answer){body.append(node('p','Сохранённый ответ отсутствует.'));return;}
            body.append(node('p',answer.summary||''));
            for(const factor of answer.factors||[])body.append(node('p',factor.text||''));
            if(answer.reflection)body.append(node('p',answer.reflection));
          }catch(e){body.textContent=e.message;loaded=false;if(e.status===401)authenticated(false);}
        });
        const badge=node('span',row.is_test?'Тестовый':'Без отметки теста');badge.className='admin-badge'+(row.is_test?' is-test':'');
        const toggle=node('button',row.is_test?'Снять отметку теста':'Отметить как тест');toggle.type='button';toggle.className='test-toggle';
        toggle.onclick=async()=>{toggle.disabled=true;try{await api('questions/'+encodeURIComponent(row.id)+'/test',{is_test:!row.is_test});await load();}catch(e){fail(e);toggle.disabled=false;}};
        card.append(badge,title,meta,details,toggle);$('questionsList').append(card);
      }
      $('questionsStatus').textContent=data.items.length?'':'Пока нет сохранённых вопросов.';
      $('questionsPage').textContent='Страница '+page;
      $('questionsPrev').disabled=page===1;$('questionsNext').disabled=!data.has_more;
    }catch(e){$('questionsStatus').textContent=e.message;if(e.status===401)authenticated(false);}
  }
  $('questionsPrev').onclick=()=>loadQuestions(questionsPage-1);
  $('questionsNext').onclick=()=>loadQuestions(questionsPage+1);
  async function load(){
    $('adminError').hidden=true;$('refresh').disabled=true;$('reportScope').disabled=true;$('adminStatus').textContent='Загружаем статистику…';
    try{const data=await api('stats?scope='+scope());render(data);authenticated(true);await loadQuestions();}
    catch(e){if(e.status===401)authenticated(false);else{authenticated(false);fail(e);}}
    finally{$('refresh').disabled=false;$('reportScope').disabled=false;$('adminStatus').textContent='';}
  }
  $('adminLogin').onsubmit=async e=>{e.preventDefault();$('loginButton').disabled=true;$('adminError').hidden=true;try{await api('login',{username:$('username').value,password:$('password').value});$('password').value='';await load();}catch(e){fail(e);}finally{$('loginButton').disabled=false;}};
  $('logout').onclick=async()=>{try{await api('logout',{});authenticated(false);$('metrics').replaceChildren();$('questionsList').replaceChildren();}catch(e){fail(e);}};
  $('reportScope').onchange=load;
  $('refresh').onclick=load;load();
})();
