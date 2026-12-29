(() => {
  const {language, locale, t} = window.HoraryI18n;
  const strings = {
    ru:'Дневник вопросов|Что произошло?|Без отметки|Пока неизвестно|Произошло|Не произошло|Был ли разбор полезен?|Да|Нет|Сохранено|Не удалось сохранить. Попробуйте ещё раз.|Все вопросы|Мои отметки не видны по публичной ссылке.|Загрузка…|Последние 100 вопросов',
    en:'Question journal|What happened?|Unmarked|Still unknown|Happened|Did not happen|Was this reading helpful?|Yes|No|Saved|Could not save. Try again.|All questions|Your marks are hidden from public links.|Loading…|Last 100 questions',
    de:'Fragentagebuch|Was ist passiert?|Ohne Eintrag|Noch offen|Eingetreten|Nicht eingetreten|War die Deutung hilfreich?|Ja|Nein|Gespeichert|Speichern fehlgeschlagen. Bitte erneut versuchen.|Alle Fragen|Deine Angaben sind über den öffentlichen Link nicht sichtbar.|Wird geladen…|Letzte 100 Fragen',
    fr:'Journal des questions|Que s’est-il passé ?|Sans réponse|Encore incertain|Réalisé|Non réalisé|Cette lecture vous a-t-elle aidé ?|Oui|Non|Enregistré|Échec de l’enregistrement. Réessayez.|Toutes les questions|Vos choix sont masqués dans le lien public.|Chargement…|100 dernières questions',
    es:'Diario de preguntas|¿Qué pasó?|Sin marcar|Aún no lo sé|Ocurrió|No ocurrió|¿Te sirvió la lectura?|Sí|No|Guardado|No se pudo guardar. Inténtalo de nuevo.|Todas las preguntas|Tus marcas no se ven en el enlace público.|Cargando…|Últimas 100 preguntas',
    pt:'Diário de perguntas|O que aconteceu?|Sem marcação|Ainda não sei|Aconteceu|Não aconteceu|A leitura foi útil?|Sim|Não|Salvo|Não foi possível salvar. Tente novamente.|Todas as perguntas|Suas marcações ficam ocultas no link público.|Carregando…|Últimas 100 perguntas',
    tr:'Soru günlüğü|Ne oldu?|İşaretlenmedi|Henüz belli değil|Gerçekleşti|Gerçekleşmedi|Yorum yararlı oldu mu?|Evet|Hayır|Kaydedildi|Kaydedilemedi. Tekrar deneyin.|Tüm sorular|İşaretleriniz paylaşılan bağlantıda görünmez.|Yükleniyor…|Son 100 soru',
    it:'Diario delle domande|Cosa è successo?|Senza indicazione|Ancora incerto|È successo|Non è successo|La lettura è stata utile?|Sì|No|Salvato|Salvataggio non riuscito. Riprova.|Tutte le domande|Le tue scelte non compaiono nel link pubblico.|Caricamento…|Ultime 100 domande',
    pl:'Dziennik pytań|Co się wydarzyło?|Bez oznaczenia|Jeszcze nie wiadomo|Wydarzyło się|Nie wydarzyło się|Czy interpretacja była pomocna?|Tak|Nie|Zapisano|Nie udało się zapisać. Spróbuj ponownie.|Wszystkie pytania|Twoje oznaczenia nie są widoczne w publicznym linku.|Ładowanie…|Ostatnie 100 pytań',
    uk:'Щоденник запитань|Що сталося?|Без позначки|Поки невідомо|Сталося|Не сталося|Чи був розбір корисним?|Так|Ні|Збережено|Не вдалося зберегти. Спробуйте ще раз.|Усі запитання|Позначки не видно за публічним посиланням.|Завантаження…|Останні 100 запитань',
    nl:'Vragendagboek|Wat is er gebeurd?|Niet gemarkeerd|Nog onbekend|Gebeurd|Niet gebeurd|Was de duiding nuttig?|Ja|Nee|Opgeslagen|Opslaan mislukt. Probeer opnieuw.|Alle vragen|Je keuzes zijn niet zichtbaar via de openbare link.|Laden…|Laatste 100 vragen',
    cs:'Deník otázek|Co se stalo?|Bez označení|Zatím nevím|Stalo se|Nestalo se|Byl výklad užitečný?|Ano|Ne|Uloženo|Uložení se nezdařilo. Zkuste to znovu.|Všechny otázky|Vaše volby nejsou vidět ve veřejném odkazu.|Načítání…|Posledních 100 otázek',
    az:"Sual jurnalı|Nə baş verdi?|Qeydsiz|Hələ məlum deyil|Baş verdi|Baş vermədi|Şərh faydalı oldumu?|Bəli|Xeyr|Saxlanıldı|Saxlanmadı. Yenidən cəhd edin.|Bütün suallar|Sizin işarələriniz ictimai keçidlərdən gizlidir.|Yüklənir…|Son 100 sual",
    el:"Ημερολόγιο ερωτήσεων|Τι συνέβη;|Χωρίς σήμανση|Ακόμα άγνωστο|Συνέβη|Δεν συνέβη|Ήταν χρήσιμη αυτή η ανάγνωση;|Ναι|Όχι|Αποθηκεύτηκε|Δεν ήταν δυνατή η αποθήκευση. Προσπάθησε ξανά.|Όλες οι ερωτήσεις|Οι σημειώσεις σου είναι κρυφές από δημόσιους συνδέσμους.|Φόρτωση…|Τελευταίες 100 ερωτήσεις",
    ro:"Jurnalul întrebărilor|Ce s-a întâmplat?|Nemarcat|Încă necunoscut|S-a întâmplat|Nu s-a întâmplat|A fost această interpretare utilă?|Da|Nu|Salvat|Nu s-a putut salva. Încearcă din nou.|Toate întrebările|Marcajele tale sunt ascunse din linkurile publice.|Se încarcă…|Ultimele 100 întrebări",
    ja:'質問日記|結果はどうでしたか？|未記入|まだ不明|起きた|起きなかった|解説は役に立ちましたか？|はい|いいえ|保存しました|保存できませんでした。再試行してください。|すべての質問|記録した結果や評価は公開リンクには表示されません。|読み込み中…|最新の100件'
  };
  const s = strings[language].split('|');
  const outcomes = [[null,s[2]],['pending',s[3]],['happened',s[4]],['missed',s[5]]];
  const el = (tag, label='', cls='') => {
    const item = document.createElement(tag);
    item.className=cls;
    item.textContent=label;
    return item;
  };
  function button(label, action) {
    const b=el('button',label);
    b.type='button';
    b.onclick=action;
    return b;
  }
  function editor(row, api, refresh=()=>{}) {
    const panel=el('div','','diary-editor');
    const status=el('span','','diary-status');
    status.setAttribute('role','status');
    for (const [field,title,choices] of [['outcome',s[1],outcomes],['feedback',s[6],[[1,s[7]],[0,s[8]]]]]) {
      const group=el('fieldset');
      group.append(el('legend',title));
      const sync=()=>choices.forEach(([v],i)=>group.children[i+1].setAttribute('aria-pressed',String((row[field]??null)===v)));
      for (const [value,label] of choices) {
        const b=button(label,async()=>{
          if ((row[field]??null)===value) return;
          const isOutcome=field==='outcome';
          panel.querySelectorAll('button').forEach(b=>b.disabled=true);
          status.textContent=s[13];
          try {
            await api('/api/readings/'+encodeURIComponent(row.id)+(isOutcome?'/journal':'/feedback'),
              {method:'POST',body:JSON.stringify(isOutcome?{outcome:value}:{value})});
            if(!isOutcome)window.HoraryAnalytics?.track('feedback_sent');
            row[field]=value;
            sync();
            status.textContent=s[9];
            refresh();
          } catch {
            status.textContent=s[10];
          } finally {
            panel.querySelectorAll('button').forEach(b=>b.disabled=false);
          }
        });
        group.append(b);
      }
      sync();
      panel.append(group);
    }
    panel.append(status);
    return panel;
  }
  function archive(rows,target,api,open) {
    const filter=el('div','','diary-filters');
    const list=el('div');
    const choices=[['all',s[11]],...outcomes];
    let selected='all';
    const cards=rows.map(row=>{
      const card=el('article','','archive-item diary-card');
      const launch=button(t('Открыть разбор ↗'),async()=>{
        launch.disabled=true;
        try {open(await api('/api/readings/'+encodeURIComponent(row.id)));}
        catch(e){card.prepend(el('p',e.message,'error'));}
        finally{launch.disabled=false;}
      });
      card.append(el('p',new Date(row.created).toLocaleDateString(locale)+' · '+row.city),el('h3',row.question),launch,editor(row,api,update));
      return card;
    });
    function update() {
      const matches=(r,key)=>key==='all'||(r.outcome??null)===key;
      choices.forEach(([key,label],i)=>{
        const b=filter.children[i];
        b.textContent=label+' · '+rows.filter(r=>matches(r,key)).length;
        b.setAttribute('aria-pressed',String(selected===key));
      });
      const visible=cards.filter((_,i)=>matches(rows[i],selected));
      list.replaceChildren(...(visible.length?visible:[el('p',choices.find(([key])=>key===selected)[1]+' · 0')]));
    }
    for (const [key,label] of choices)filter.append(button(label,()=>{selected=key;update();}));
    target.replaceChildren(el('h2',s[0]),el('p',s[12],'hint'));
    if (rows.length===100)target.append(el('p',s[14],'hint'));
    if (document.querySelector('script[data-environment="preview"]')) {
      const sample=button('＋ '+t('Посмотреть пример')+' · TEST',async()=>{
        sample.disabled=true;
        try {
          await api('/api/preview/journal-example',{method:'POST'});
          archive(await api('/api/archive'),target,api,open);
        } catch {
          sample.disabled=false;
          target.append(el('p',s[10],'error'));
        }
      });
      sample.className='diary-sample';
      target.append(sample);
    }
    if (!rows.length)target.append(el('p',t('Здесь появятся ваши разборы. Начните с одного вопроса.')));
    else {target.append(filter,list);update();}
  }
  window.HoraryJournal={archive,result(row,api){
    const host=document.getElementById('diaryResult');
    host.replaceChildren();
    host.hidden=!row;
    if(row)host.append(el('h2',s[0]),el('p',s[12],'hint'),editor(row,api));
  }};
})();
