/* SMPR - phone menu helpers. Works with your existing main.js (which toggles .active on .nav-links).
   Adds: cross icon state (aria-expanded), close on link tap, outside tap and Escape. */
   (() => {
    const nav = document.querySelector('.nav-links');
    const btn = document.querySelector('.menu-toggle');
    if (!nav || !btn) return;

    const sync = () => btn.setAttribute('aria-expanded', nav.classList.contains('active') ? 'true' : 'false');
    new MutationObserver(sync).observe(nav, { attributes: true, attributeFilter: ['class'] });
    sync();

    const close = () => nav.classList.remove('active');
    nav.addEventListener('click', (e) => { if (e.target.closest('a')) close(); });
    document.addEventListener('click', (e) => {
        if (nav.classList.contains('active') && !nav.contains(e.target) && !btn.contains(e.target)) close();
    });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') close(); });
})();