(() => {
  const field = document.getElementById('question');
  function choose(text) {
    if (!field || field.readOnly || !text) return;
    if (field.value.trim() && field.value !== text && !field.dataset.preset) {
      field.focus();
      return;
    }
    field.value = text;
    field.dispatchEvent(new Event('input', {bubbles:true}));
    field.dataset.preset = 'true';
    field.focus({preventScroll:true});
    field.scrollIntoView({block:'center'});
  }
  field?.addEventListener('input', () => delete field.dataset.preset);
  document.querySelectorAll('.guide-pick,.extra-pick').forEach(button =>
    button.addEventListener('click', () => choose(button.textContent)));
  const match = location.hash.match(/^#sample-(\d+)$/);
  if (match) {
    const sample = document.getElementById('sample-list')?.content.children[Number(match[1])-1];
    if (sample) choose(sample.textContent);
  }
})();
