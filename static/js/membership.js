// static/js/membership.js
// Used by both membership pages. Every part does nothing if its elements
// are not on the page, so the same file works for the plans page and the
// review page.
(() => {
    const root = document.documentElement;
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const fine = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  
    // Elements only start hidden once the script is running, so nothing is
    // ever stuck invisible if it fails to load.
    if (!reduce) root.classList.add('mp-js');
  
    const fmt = (n) => Math.round(n).toLocaleString('en-US');
  
    // number that rolls up or down to a new value
    const countTo = (el, to, dur) => {
      const from = Number(el.dataset.val !== undefined ? el.dataset.val : to);
      el.dataset.val = to;
      const id = (el._tw = (el._tw || 0) + 1);
      if (reduce || from === to) { el.textContent = fmt(to); return; }
      const t0 = performance.now();
      const step = (now) => {
        if (el._tw !== id) return;
        const p = Math.min(Math.max((now - t0) / (dur || 650), 0), 1);
        const eased = 1 - Math.pow(1 - p, 3);
        el.textContent = fmt(from + (to - from) * eased);
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    };
  
    // restart a one-shot CSS animation
    const replay = (el, cls) => {
      if (!el) return;
      el.classList.remove(cls);
      void el.offsetWidth;
      el.classList.add(cls);
    };
  
    /* ---------- Reveal on scroll ---------- */
    const reveals = document.querySelectorAll('.mp-reveal');
    if (reveals.length) {
      if (reduce || !('IntersectionObserver' in window)) {
        reveals.forEach((el) => el.classList.add('is-in'));
      } else {
        const io = new IntersectionObserver((entries) => {
          entries.forEach((e) => {
            if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); }
          });
        }, { threshold: 0.15 });
        reveals.forEach((el) => io.observe(el));
      }
    }
  
    /* ---------- Plans page ---------- */
    const dataEl = document.getElementById('price-data');
    if (dataEl) {
      const data = JSON.parse(dataEl.textContent);
      const radios = document.querySelectorAll('input[name="period"]');
      const cards = document.querySelectorAll('.mp-plan');
  
      // sliding pill behind the billing options
      const periods = document.querySelector('.mp-periods');
      const pill = periods && periods.querySelector('.mp-periods-pill');
      const movePill = (animate) => {
        if (!pill) return;
        const on = periods.querySelector('input:checked');
        const label = on && on.closest('.mp-period');
        if (!label) return;
        pill.style.transition = animate && !reduce ? '' : 'none';
        pill.style.width = label.offsetWidth + 'px';
        pill.style.transform = 'translateX(' + label.offsetLeft + 'px)';
        periods.classList.add('has-pill');
      };
  
      const apply = (key, first) => {
        cards.forEach((card) => {
          const info = data[card.dataset.plan];
          const p = info && info.prices[key];
          if (!p) return;
          const cur = card.dataset.cur || '';
          const q = (role) => card.querySelector('[data-role="' + role + '"]');
  
          const price = q('per-month');
          if (price) {
            if (first && !reduce) price.dataset.val = 0;   // first view: count up from zero
            countTo(price, p.per_month, first ? 1100 : 650);
          }
  
          const was = q('was');
          if (was) { was.textContent = p.was_display ? cur + p.was_display : ''; was.hidden = !p.was_display; }
  
          const amount = q('billed-amount');
          const cycle = q('billed-cycle');
          if (amount) amount.textContent = p.billed_amount;
          if (cycle) cycle.textContent = p.billed_cycle;
          if (!first) replay(q('billed'), 'is-flash');
  
          const save = q('save');
          if (save) {
            const had = !save.hidden;
            save.textContent = p.save_text;
            save.hidden = !p.save_text;
            if (p.save_text && (!had || !first)) replay(save, 'is-pop');
          }
  
          const choose = q('choose');
          if (choose) choose.href = p.checkout_url;
        });
      };
  
      radios.forEach((r) => r.addEventListener('change', () => {
        if (!r.checked) return;
        movePill(true);
        apply(r.value, false);
      }));
  
      const checked = document.querySelector('input[name="period"]:checked');
      if (checked) apply(checked.value, true);
      movePill(false);
      window.addEventListener('resize', () => movePill(false));
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => movePill(false));
  
      // spotlight that follows the cursor, plus a slight tilt (mouse only)
      if (fine && !reduce) {
        cards.forEach((card) => {
          card.addEventListener('pointermove', (e) => {
            const r = card.getBoundingClientRect();
            const x = e.clientX - r.left;
            const y = e.clientY - r.top;
            card.style.setProperty('--mx', x + 'px');
            card.style.setProperty('--my', y + 'px');
            card.style.setProperty('--ry', ((x / r.width - 0.5) * 5).toFixed(2) + 'deg');
            card.style.setProperty('--rx', ((0.5 - y / r.height) * 4).toFixed(2) + 'deg');
          });
          card.addEventListener('pointerleave', () => {
            card.style.setProperty('--rx', '0deg');
            card.style.setProperty('--ry', '0deg');
          });
        });
      }
    }
  
    /* ---------- Review page ---------- */
    document.querySelectorAll('[data-count]').forEach((el) => {
      const to = Number(el.dataset.count);
      if (isNaN(to)) return;
      el.dataset.val = 0;
      if (!reduce) el.textContent = '0';
      countTo(el, to, 1200);
    });
  
    const pay = document.getElementById('payBtn');
    const note = document.getElementById('payNote');
    if (pay && note) {
      pay.addEventListener('click', () => {
        if (pay.classList.contains('is-busy')) return;
        pay.classList.add('is-busy');
        pay.setAttribute('aria-busy', 'true');
        note.hidden = true;
        setTimeout(() => {
          pay.classList.remove('is-busy');
          pay.removeAttribute('aria-busy');
          note.hidden = false;
          replay(note, 'is-pop');
        }, reduce ? 0 : 900);
      });
    }
  })();