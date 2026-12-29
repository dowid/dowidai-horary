(()=>{
  const form=document.getElementById('astroForm');
  if(!form)return;
  const output=document.getElementById('astroOutput'), day=form.elements.day;
  const fields=[...form.querySelectorAll('fieldset')], lang=document.documentElement.lang;
  const fallback=form.closest('.sky').dataset.error;
  const make=(tag,value)=>{const el=document.createElement(tag);el.textContent=value;return el};
  let version=0, file, manual=false, example=false;
  function clear(){
    version++;
    if(file)URL.revokeObjectURL(file);
    output.replaceChildren();
    output.removeAttribute('aria-busy');
  }
  form.oninput=()=>{example=false;clear()};
  function today(zone){
    return new Intl.DateTimeFormat('sv-SE',{timeZone:zone}).format(new Date());
  }
  if(day){
    day.value=today();
    day.oninput=()=>{manual=true};
    for(const button of form.querySelectorAll('[data-shift]'))button.onclick=()=>{
      manual=true;
      if(!day.value)day.value=today();
      day.stepUp(Number(button.dataset.shift));
      clear();
      if(fields[0].dataset.city)form.requestSubmit();
    };
  }
  function select(panel,city){
    clear();
    panel.dataset.city=city.id;
    const place=panel.querySelector('input');
    place.value=city.name+' · '+city.country;
    place.setCustomValidity('');
    panel.querySelector('.matches').replaceChildren();
    panel.querySelector('small').textContent=city.timezone;
    if(day&&!manual)day.value=today(city.timezone);
  }
  for(const panel of fields){
    const place=panel.querySelector('input'), list=panel.querySelector('.matches');
    let timer;
    place.oninput=()=>{
      clearTimeout(timer);
      place.setCustomValidity('');
      delete panel.dataset.city;
      panel.querySelector('small').textContent='';
      list.replaceChildren();
      const q=place.value;
      if(q.trim().length<2)return;
      timer=setTimeout(async()=>{
        try{
          const response=await fetch('/api/cities?q='+encodeURIComponent(q));
          if(!response.ok)throw Error();
          const cities=await response.json();
          if(place.value!==q)return;
          list.replaceChildren();
          for(const c of cities){
            const button=make('button',c.name+' · '+c.country+' · '+c.timezone);
            button.type='button';
            button.onclick=()=>select(panel,c);
            list.append(button);
          }
          if(!cities.length)list.textContent=form.dataset.pick;
        }catch{if(place.value===q)list.textContent=fallback}
      },250);
    };
  }
  form.querySelector('.try-example').onclick=()=>{
    manual=false;
    fields.forEach((panel,i)=>{
      select(panel,i?{id:'1850147',name:'Tokyo',country:'JP',timezone:'Asia/Tokyo'}:
        {id:'2950159',name:'Berlin',country:'DE',timezone:'Europe/Berlin'});
      if(!day){
        panel.querySelector('[name=moment]').value=i?'1992-08-14T09:15':'1990-05-10T15:30';
        panel.querySelector('select').value='city';
      }
    });
    example=true;
    form.requestSubmit();
  };
  form.onsubmit=async event=>{
    event.preventDefault();
    clear();
    const id=version;
    for(const panel of fields)if(!panel.dataset.city){
      const place=panel.querySelector('input');
      place.setCustomValidity(form.dataset.pick);
      place.reportValidity();
      return;
    }
    const [first,second]=fields.map(p=>({language:lang,city_id:p.dataset.city,
      moment:p.querySelector('[name=moment]')?.value,clock:p.querySelector('select')?.value}));
    output.setAttribute('aria-busy','true');
    output.textContent='✳ …';
    const tool=location.pathname.split('/')[2];
    try{
      const response=await fetch('/api/tools/'+tool,{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({first,second,day:day?.value})});
      const result=await response.json();
      if(version!==id)return;
      if(!response.ok){
        output.textContent=form.getAttribute('data-'+(result.detail==='sunrise'?'latitude':result.detail))||fallback;
        return;
      }
      output.replaceChildren(make('h2',result.title));
      if(result.svg){
        file=URL.createObjectURL(new Blob([result.svg],{type:'image/svg+xml'}));
        const image=new Image(),save=make('a','SVG ↓');
        image.src=save.href=file;
        image.alt=result.title;
        save.download='askhorary-chart.svg';
        output.append(image,save);
      }
      const list=document.createElement('dl');
      for(const [key,value,active] of result.rows){
        const row=document.createElement('div');
        if(active)row.setAttribute('aria-current','time');
        row.append(make('dt',key),make('dd',value));
        list.append(row);
      }
      output.append(list);
      if(!example)form.dispatchEvent(new Event('astroCalculated',{bubbles:true}));
      if(output.getBoundingClientRect().top>innerHeight*.75)output.scrollIntoView({block:'start'});
    }catch{if(version===id)output.textContent=fallback}
    finally{if(version===id)output.removeAttribute('aria-busy')}
  };
})();
