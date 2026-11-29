(function () {
    'use strict';
    var wrap = document.getElementById('ntWrap');
    if (!wrap) return;

    var bell = document.getElementById('ntBell');
    var panel = document.getElementById('ntPanel');
    var list = document.getElementById('ntList');
    var badge = document.getElementById('ntBadge');
    var readAll = document.getElementById('ntReadAll');
    var lastUnread = badge && !badge.hidden ? parseInt(badge.textContent, 10) || 0 : 0;
    var open = false;

    // Move the panel to <body> so it can sit above the whole page
    // (inside the sidebar it is trapped under the main content).
    document.body.appendChild(panel);

    function setBadge(n) {
        if (n > lastUnread && !open) {            // something new arrived: ring once
            bell.classList.remove('is-ringing');
            void bell.offsetWidth;
            bell.classList.add('is-ringing');
        }
        lastUnread = n;
        badge.hidden = n === 0;
        badge.textContent = n > 9 ? '9+' : String(n);
        bell.setAttribute('aria-label', 'Notifications' + (n ? ', ' + n + ' unread' : ''));
        readAll.hidden = n === 0;
    }

    function row(n) {
        var a = document.createElement('a');
        a.className = 'nt-item' + (n.unread ? ' is-unread' : '');
        a.dataset.kind = n.kind;
        a.href = n.href;

        var ico = document.createElement('span');
        ico.className = 'nt-ico';
        ico.setAttribute('aria-hidden', 'true');
        ico.textContent = n.glyph;

        var text = document.createElement('span');
        text.className = 'nt-text';
        var t = document.createElement('strong');
        t.textContent = n.title;
        text.appendChild(t);
        if (n.body) {
            var b = document.createElement('span');
            b.textContent = n.body;
            text.appendChild(b);
        }
        var time = document.createElement('time');
        time.textContent = n.ago;
        text.appendChild(time);

        a.appendChild(ico);
        a.appendChild(text);
        if (n.unread) {
            var dot = document.createElement('i');
            dot.className = 'nt-dot';
            a.appendChild(dot);
        }
        return a;
    }

    function render(data) {
        list.textContent = '';
        if (!data.items.length) {
            var e = document.createElement('div');
            e.className = 'nt-state nt-state-empty';
            e.innerHTML = '<i>✳</i><strong>Nothing yet</strong><span>New events, polls and replies will show up here.</span>';
            list.appendChild(e);
        } else {
            data.items.forEach(function (n, i) {
                var el = row(n);
                el.style.setProperty('--i', i);
                list.appendChild(el);
            });
        }
        setBadge(data.unread);
        var all = panel.querySelector('.nt-foot a');
        if (all) all.textContent = data.total > data.items.length ? 'See all ' + data.total + ' notifications' : 'See all notifications';
    }

    function load(quiet) {
        return fetch(wrap.dataset.feed, { headers: { 'X-Requested-With': 'fetch' }, credentials: 'same-origin' })
            .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
            .then(function (d) { if (quiet) { setBadge(d.unread); } else { render(d); } })
            .catch(function () {
                if (!quiet) {
                    list.innerHTML = '<p class="nt-state">Couldn&rsquo;t load notifications. Try again in a moment.</p>';
                }
            });
    }

    function place() {
        if (window.innerWidth <= 720) { panel.style.top = panel.style.left = ''; return; }
        var r = bell.getBoundingClientRect();
        var h = Math.min(panel.offsetHeight || 460, window.innerHeight - 24);
        var top = Math.min(Math.max(12, r.top - 6), window.innerHeight - h - 12);
        var side = document.querySelector('.dashboard-sidebar');
        var left = (side ? side.getBoundingClientRect().right : r.right) + 14;
        panel.style.top = top + 'px';
        panel.style.left = left + 'px';
    }

    function toggle(force) {
        open = typeof force === 'boolean' ? force : !open;
        bell.setAttribute('aria-expanded', String(open));
        panel.setAttribute('aria-hidden', String(!open));
        if (open) {
            place();
            panel.classList.add('is-open');
            load(false);
        } else {
            panel.classList.remove('is-open');
        }
    }

    bell.addEventListener('click', function (e) { e.stopPropagation(); toggle(); });
    panel.addEventListener('click', function (e) { e.stopPropagation(); });
    document.addEventListener('click', function () { if (open) toggle(false); });
    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && open) { toggle(false); bell.focus(); }
    });
    window.addEventListener('resize', function () { if (open) place(); });

    readAll.addEventListener('click', function () {
        var body = new FormData();
        body.append('csrfmiddlewaretoken', wrap.dataset.csrf);
        fetch(wrap.dataset.readAll, { method: 'POST', body: body, headers: { 'X-Requested-With': 'fetch' }, credentials: 'same-origin' })
            .then(function () {
                list.querySelectorAll('.is-unread').forEach(function (el) { el.classList.remove('is-unread'); });
                list.querySelectorAll('.nt-dot').forEach(function (el) { el.remove(); });
                setBadge(0);
            });
    });

    readAll.hidden = lastUnread === 0;

    // Quietly check for new notifications once a minute while the tab is visible
    setInterval(function () { if (!document.hidden) load(true); }, 60000);
    document.addEventListener('visibilitychange', function () { if (!document.hidden) load(true); });
})();