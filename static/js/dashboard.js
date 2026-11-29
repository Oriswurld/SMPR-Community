/* SMPR dashboard: highlights the current sidebar link
   Save as static/js/dashboard.js */
   (() => {
    'use strict';

    const nav = document.querySelector('.dashboard-nav');
    if (!nav) return;

    const trim = (path) => path.replace(/\/+$/, '') || '/';
    const here = trim(location.pathname);

    // every nav link except Logout
    const items = [...nav.querySelectorAll('.dashboard-nav-link:not(.logout-link)')].map((a) => {
        const url = new URL(a.href, location.href);
        return { a, path: trim(url.pathname), hash: url.hash };
    });

    /* ---------- active state ---------- */
    function setActive(item) {
        items.forEach(({ a }) => {
            a.classList.remove('active');
            a.removeAttribute('aria-current');
        });

        if (!item) return;

        item.a.classList.add('active');
        item.a.setAttribute('aria-current', 'page');
        keepInView(item.a);
    }

    // On phones the menu is a swipeable row: keep the active pill visible
    function keepInView(link) {
        if (nav.scrollWidth <= nav.clientWidth) return;

        const left = link.offsetLeft - (nav.clientWidth - link.offsetWidth) / 2;
        nav.scrollTo({ left, behavior: 'smooth' });
    }

    /* ---------- the dashboard page: scroll-spy ----------
       "Overview" is active at the top; "My Membership" and "Settings"
       take over as their sections reach the upper part of the screen. */
    const overview = items.find((i) => !i.hash && i.path === here);

    const sections = items
        .filter((i) => i.hash && i.path === here)
        .map((i) => ({ item: i, el: document.querySelector(i.hash) }))
        .filter((s) => s.el);

    if (sections.length) {
        let ticking = false;

        const update = () => {
            ticking = false;

            const line = window.innerHeight * 0.35;
            const atBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4;

            let current = overview;
            let best = -Infinity;

            sections.forEach(({ item, el }) => {
                const top = el.getBoundingClientRect().top;
                if (top <= line && top > best) {
                    best = top;
                    current = item;
                }
            });

            // short last section (Settings) should still light up at the very bottom
            if (atBottom) current = sections[sections.length - 1].item;

            setActive(current);
        };

        const onScroll = () => {
            if (ticking) return;
            ticking = true;
            requestAnimationFrame(update);
        };

        window.addEventListener('scroll', onScroll, { passive: true });
        window.addEventListener('resize', onScroll);
        window.addEventListener('hashchange', onScroll);
        update();
        return;
    }

    /* ---------- any other page (Events, Community, ...) ---------- */
    const exact = items.find((i) => i.path === here);

    // longest prefix wins, e.g. /events/12/ highlights Events
    const prefix = items
        .filter((i) => i.path !== '/' && here.startsWith(i.path + '/'))
        .sort((a, b) => b.path.length - a.path.length)[0];

    setActive(exact || prefix || null);
})();