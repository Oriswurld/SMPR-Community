// static/js/membership.js
// Swaps the prices on the plan cards when the billing period changes.
(() => {
    const dataEl = document.getElementById('price-data');
    if (!dataEl) return;
  
    const data = JSON.parse(dataEl.textContent);
    const radios = document.querySelectorAll('input[name="period"]');
    const cards = document.querySelectorAll('.mp-plan');
  
    const apply = (key) => {
      cards.forEach((card) => {
        const info = data[card.dataset.plan];
        const p = info && info.prices[key];
        if (!p) return;
  
        const set = (role, text) => {
          const el = card.querySelector('[data-role="' + role + '"]');
          if (!el) return null;
          el.textContent = text;
          el.hidden = !text;
          return el;
        };
  
        const price = set('per-month', p.per_month_display);
        set('was', p.was_display ? card.dataset.cur + p.was_display : '');
        set('billed', p.billed_text);
        set('save', p.save_text);
  
        const choose = card.querySelector('[data-role="choose"]');
        if (choose) choose.href = p.checkout_url;
  
        // a small tick so the change is noticed
        if (price) {
          price.classList.remove('is-tick');
          void price.offsetWidth;
          price.classList.add('is-tick');
        }
      });
    };
  
    radios.forEach((r) => r.addEventListener('change', () => r.checked && apply(r.value)));
    const checked = document.querySelector('input[name="period"]:checked');
    if (checked) apply(checked.value);
  })();