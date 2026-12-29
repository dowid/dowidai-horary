(()=>{
  const root=document.querySelector('.sky');
  if(!root)return;
  const $=id=>document.getElementById(id);
  const lang=document.documentElement.lang;
  const tool=location.pathname.split('/')[2];
  let local=true,opened=false;
  const zone=Intl.DateTimeFormat().resolvedOptions().timeZone;
  function format(){
    const fmt=new Intl.DateTimeFormat(lang,{dateStyle:'medium',timeStyle:'short',timeZone:local?zone:'UTC'});
    for(const stamp of root.querySelectorAll('time'))stamp.textContent=fmt.format(new Date(stamp.dateTime));
    $('skyZone').textContent=local?zone+' ⇄ UTC':'UTC ⇄ '+$('skyZone').dataset.local;
  }
  const month=$('phaseMonth'),type=$('phaseType');
  function filter(){
    if(!month)return;
    const calendar=new Intl.DateTimeFormat('en-US',{month:'numeric',timeZone:local?zone:'UTC'});
    for(const card of root.querySelectorAll('[data-phase]')){
      const m=calendar.format(new Date(card.querySelector('time').dateTime));
      card.hidden=(month.value!=='0'&&month.value!==m)||(type.value!=='all'&&card.dataset.phase!==type.value);
    }
  }
  if(month){
    for(let i=0;i<12;i++)month.add(new Option(new Intl.DateTimeFormat(lang,{month:'long'}).format(new Date(2027,i,15)),String(i+1)));
    month.onchange=type.onchange=filter;
    month.parentElement.hidden=false;
  }
  const wheel=$('wheelForm'), input=$('wheelDate'), clock=root.querySelector('.sky-clock time');
  function dateValue(date){
    const offset=local?date.getTimezoneOffset():0;
    return new Date(date.getTime()-offset*60000).toISOString().slice(0,16);
  }
  function syncWheel(){
    if(!wheel)return;
    input.value=dateValue(new Date(clock.dateTime));
    $('wheelZone').textContent=local?zone:'UTC';
  }
  $('skyZone').onclick=()=>{local=!local;format();filter();syncWheel()};
  if(wheel){
    wheel.hidden=false;
    syncWheel();
    wheel.querySelectorAll('[data-day]').forEach(button=>button.onclick=()=>{
      const date=new Date(), shift=Number(button.dataset.day);
      if(local)date.setDate(date.getDate()+shift);
      else date.setUTCDate(date.getUTCDate()+shift);
      input.value=dateValue(date);
      wheel.requestSubmit();
    });
    let pending;
    wheel.onsubmit=async ev=>{
      ev.preventDefault();
      pending?.abort();
      const controller=pending=new AbortController();
      const output=wheel.querySelector('output');
      const date=new Date(input.value+(local?'':'Z'));
      if(isNaN(date)||dateValue(date)!==input.value){
        output.textContent=wheel.dataset.invalid;return;
      }
      output.textContent='…';
      try{
        const res=await fetch('/api/sky/wheel/'+lang+'/'+tool+'?instant='+encodeURIComponent(date.toISOString()),{signal:controller.signal});
        if(!res.ok)throw Error();
        const html=await res.text();
        if(controller.signal.aborted)return;
        $('wheelPanel').innerHTML=html;
        clock.dateTime=date.toISOString();
        format();
        output.textContent='';
        event('calculated');
      }catch(err){
        if(!controller.signal.aborted)output.textContent=root.dataset.error;
      }
    };
  }
  format();
  function event(action){
    const api=window.HoraryAnalytics,headers=api?.calculatorHeaders();
    if(!headers?.['X-Calculator-Analytics']||!tool)return;
    if(action==='open'&&opened)return;
    opened=true;
    fetch('/api/sky/events/'+lang+'/'+tool+'/'+action,{method:'POST',headers,keepalive:true}).catch(()=>{});
    api.track('sky_'+action);
  }
  root.addEventListener('astroCalculated',()=>event('calculated'));
  event('open');
  document.addEventListener('skyConsent',()=>event('open'));
  root.querySelector('.sky-cta')?.addEventListener('click',()=>event('calculator'));
  root.addEventListener('submit',async ev=>{
    if(ev.target===wheel||ev.target.id==='astroForm')return;
    ev.preventDefault();
    const form=ev.target,btn=form.querySelector('button');
    btn.disabled=true;
    try{
      if(form.id==='moonForm'){
        const res=await fetch('/api/sky/moon/'+lang+'/'+$('moonDay').value);
        if(!res.ok)throw Error();
        const page=new DOMParser().parseFromString(await res.text(),'text/html');
        $('skyData').replaceWith(page.getElementById('skyData'));
        format();
        $('moonDay').focus({preventScroll:true});
      }else{
        const choices=$('hourChoices'),out=$('hourResult');
        choices.replaceChildren();out.textContent='…';
        const query=$('hourCity').value;
        const res=await fetch('/api/cities?q='+encodeURIComponent(query));
        if(!res.ok)throw Error();
        const list=await res.json();
        out.textContent=list.length?'':root.dataset.error;
        for(const city of list){
          const b=document.createElement('button');
          b.type='button';b.textContent=city.name+' · '+city.country;
          b.onclick=async()=>{
            choices.replaceChildren();$('hourCity').value=b.textContent;out.textContent='…';
            try{
              const res=await fetch('/api/sky/hour/'+lang+'/'+city.id);
              if(!res.ok)throw Error();
              const data=await res.json(),fmt=new Intl.DateTimeFormat(lang,{timeStyle:'short',timeZone:data.zone});
              out.textContent=data.planet+' · '+fmt.format(new Date(data.start))+' – '+fmt.format(new Date(data.end))+' · '+data.zone;
            }catch{out.textContent=root.dataset.error;}
          };
          choices.append(b);
        }
      }
    }catch{if(form.id==='moonForm')btn.textContent=root.dataset.error;else $('hourResult').textContent=root.dataset.error;}
    finally{btn.disabled=false;}
  });
})();
