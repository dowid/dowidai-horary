(() => {
  const form=$('chartForm'), result=$('result'), panel=$('calcPanel');
  const labels=JSON.parse(panel.dataset.labels);
  const clock=$('chartZone'), manual=$('manualTime'), time=$('chartTime');
  const back=result.querySelector('.back'), originalBack=back.textContent;
  const details=$('planetTable').closest('details');
  const title=details.querySelector('summary'), originalTitle=title.textContent;
  const zoneName=clock.options[0].textContent;
  let busy=false, revision=0;
  function cityChanged(){
    clock.options[0].textContent=zoneName+(city?' · '+city.timezone:'');
  }
  function availability(){
    $('openAI').disabled=servicePaused;
    $('openAI').textContent=servicePaused?labels.unavailable:labels.ai+' ↗';
  }
  function reset(){
    panel.hidden=true;
    $('interpretation').hidden=false;
    result.classList.remove('chart-only');
    title.textContent=originalTitle;
    back.textContent=originalBack;
    details.open=false;
  }
  window.HoraryCalculator={availability,cityChanged,reset};
  availability();
  function mode(){
    $('chartFields').hidden=!manual.checked;
    time.required=manual.checked;
    time.disabled=!manual.checked;
    $('chartError').hidden=true;
  }
  form.addEventListener('change',mode);
  back.addEventListener('click',()=>{if(current?.id==='chart')reset()});
  $('city').addEventListener('input',cityChanged);
  mode();
  if(['#questionForm','#question'].includes(location.hash))form.scrollIntoView();
  function fail(message){
    $('chartError').textContent=message;
    $('chartError').hidden=false;
  }
  document.addEventListener('horaryview',()=>{revision++});
  form.onsubmit=async e=>{
    e.preventDefault();
    if(busy||readingBusy)return;
    if(!city)return fail(t('Выберите город из выпадающего списка.'));
    const selected=city, stamp=revision;
    busy=true;
    $('chartError').hidden=true;
    const build=$('buildChart');
    const disabled=Array.from(form.elements).filter(el=>!el.disabled);
    disabled.forEach(el=>el.disabled=true);
    build.setAttribute('aria-busy','true');
    const old=Array.from(build.childNodes);
    build.textContent=labels.build+' …';
    try{
      const r=await api('/api/chart',{method:'POST',headers:calculatorHeaders(),body:JSON.stringify({
        city_id:selected.id,language,clock:clock.value,moment:manual.checked?time.value:null
      })});
      if(stamp!==revision)return;
      const instant=new Date(r.data.time);
      const local=instant.toLocaleString(locale,{timeZone:selected.timezone,dateStyle:'medium',timeStyle:'medium'});
      current=r;shared=false;r.cityId=selected.id;
      renderChart(r);
      result.classList.add('chart-only');
      back.textContent='← '+labels.edit;
      title.textContent=labels.details;
      $('resultLabel').textContent=labels.chart;
      $('resultQuestion').textContent=r.city+' · '+selected.country;
      $('resultMeta').textContent=local+' · '+selected.timezone+'  /  '+instant.toISOString().slice(0,19).replace('T',' ')+' UTC';
      for(const id of ['resultClarifications','readingLanguageNote','ownerActions','interpretation','aiSection'])$(id).hidden=true;
      $('resultMessage').textContent='';
      window.HoraryJournal.result(null,api);
      $('calcOffer').hidden=false;
      panel.hidden=false;
      $('consent').checked=false;
      $('formError').hidden=true;
      details.open=true;
      details.querySelector('p:last-child')?.classList.add('ai-source');
      view('result');
      result.focus();
      track('chart_built');
    }catch(err){
      const key=err.message;
      fail(['latitude','invalid_time','dst'].includes(key)?labels[key]:
        key==='invalid_city'?t('Выберите город из выпадающего списка.'):t('Сервис временно недоступен. Попробуйте позже.'));
    }finally{
      disabled.forEach(el=>el.disabled=false);
      busy=false;
      build.removeAttribute('aria-busy');
      build.replaceChildren(...old);
    }
  };
  $('openAI').onclick=()=>{
    if(servicePaused||current?.id!=='chart')return;
    $('calcOffer').hidden=true;
    $('aiSection').hidden=false;
    $('aiSection').scrollIntoView({block:'start'});
    $('question').focus({preventScroll:true});
    track('chart_ai_opened');
  };
})();