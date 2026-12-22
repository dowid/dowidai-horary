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
  $('skyZone').onclick=()=>{local=!local;format()};
  format();
  function event(action){
    const api=window.HoraryAnalytics,headers=api?.calculatorHeaders();
    if(!headers?.['X-Calculator-Analytics']||!tool)return;
    if(action==='open'&&opened)return;
    opened=true;
    fetch('/api/sky/events/'+lang+'/'+tool+'/'+action,{method:'POST',headers,keepalive:true}).catch(()=>{});
    api.track('sky_'+action);
  }
  event('open');
  document.addEventListener('skyConsent',()=>event('open'));
  root.querySelector('.sky-cta')?.addEventListener('click',()=>event('calculator'));
  root.addEventListener('submit',async ev=>{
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
