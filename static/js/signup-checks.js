(function () {
    var form = document.getElementById('signup-form');
    if (!form) return;

    var nameIn = document.getElementById('signup-name');
    var userIn = document.getElementById('signup-username');
    var mailIn = document.getElementById('signup-email');
    var checkUrl = form.dataset.checkUsername;
    var emailUrl = form.dataset.checkEmail;
    var etimer = null, eticket = 0;

    // true = ok, false = blocked, null = not checked yet
    var state = { name: null, username: null, email: null };

    function show(input, hintId, kind, text) {
        var el = document.getElementById(hintId);
        input.classList.remove('is-ok', 'is-bad');
        el.className = 'field-hint';
        el.textContent = '';
        if (!kind) return;
        el.textContent = text;
        el.classList.add('show', kind);
        if (kind === 'ok') input.classList.add('is-ok');
        if (kind === 'bad') input.classList.add('is-bad');
    }

    /* ---------- full name ---------- */
    nameIn.addEventListener('input', function () {
        var v = nameIn.value.trim();
        if (!v) { state.name = null; return show(nameIn, 'hint-name', null); }
        if (v.length < 2 || !/[A-Za-z\u00C0-\u024F]/.test(v)) {
            state.name = false;
            return show(nameIn, 'hint-name', 'bad', 'Enter your full name.');
        }
        state.name = true;
        show(nameIn, 'hint-name', 'ok', 'Nice to meet you, ' + v.split(/\s+/)[0] + '.');
    });

    /* ---------- username: format, then availability ---------- */
    var timer = null, ticket = 0;

    userIn.addEventListener('input', function () {
        var v = userIn.value.trim();
        clearTimeout(timer);
        ticket++;
        if (!v) { state.username = null; return show(userIn, 'hint-username', null); }
        if (!/^[\w.-]+$/.test(v)) {
            state.username = false;
            return show(userIn, 'hint-username', 'bad', 'Use letters, numbers, dots, dashes or underscores only.');
        }
        if (v.length < 3)  { state.username = false; return show(userIn, 'hint-username', 'bad', 'At least 3 characters.'); }
        if (v.length > 30) { state.username = false; return show(userIn, 'hint-username', 'bad', 'No more than 30 characters.'); }

        state.username = null;
        show(userIn, 'hint-username', 'wait', 'Checking availability\u2026');
        var mine = ticket;
        timer = setTimeout(function () {
            fetch(checkUrl + '?username=' + encodeURIComponent(v), { headers: { 'Accept': 'application/json' } })
                .then(function (r) { return r.json(); })
                .then(function (data) {
                    if (mine !== ticket) return;           // user kept typing
                    state.username = !!data.ok;
                    show(userIn, 'hint-username', data.ok ? 'ok' : 'bad', data.message);
                })
                .catch(function () {
                    if (mine !== ticket) return;
                    state.username = null;                  // server will decide on submit
                    show(userIn, 'hint-username', null);
                });
        }, 400);
    });

    /* ---------- email: format + common typos ---------- */
    var typos = {
        'gmial.com': 'gmail.com', 'gmai.com': 'gmail.com', 'gamil.com': 'gmail.com', 'gmail.co': 'gmail.com',
        'yahooo.com': 'yahoo.com', 'yaho.com': 'yahoo.com',
        'hotmial.com': 'hotmail.com', 'hotmal.com': 'hotmail.com', 'outlok.com': 'outlook.com'
    };

    mailIn.addEventListener('input', function () {
        var v = mailIn.value.trim();
        clearTimeout(etimer);
        eticket++;
        if (!v) { state.email = null; return show(mailIn, 'hint-email', null); }
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v)) {
            state.email = false;
            return show(mailIn, 'hint-email', 'bad', 'Enter a valid email address.');
        }
        var parts = v.split('@'), dom = parts[1].toLowerCase();
        if (typos[dom]) {
            state.email = true;
            return show(mailIn, 'hint-email', 'warn', 'Did you mean ' + parts[0] + '@' + typos[dom] + '?');
        }

        state.email = null;
        show(mailIn, 'hint-email', 'wait', 'Checking\u2026');
        var mine = eticket;
        etimer = setTimeout(function () {
            fetch(emailUrl + '?email=' + encodeURIComponent(v), { headers: { 'Accept': 'application/json' } })
                .then(function (r) { return r.json(); })
                .then(function (data) {
                    if (mine !== eticket) return;
                    state.email = !!data.ok;
                    show(mailIn, 'hint-email', data.ok ? 'ok' : 'bad', data.message);
                })
                .catch(function () {
                    if (mine !== eticket) return;
                    state.email = null;
                    show(mailIn, 'hint-email', null);
                });
        }, 450);
    });

    /* ---------- don't submit while a field is clearly wrong ---------- */
    form.addEventListener('submit', function (e) {
        var order = [['name', nameIn], ['username', userIn], ['email', mailIn]];
        for (var i = 0; i < order.length; i++) {
            if (state[order[i][0]] === false) {
                e.preventDefault();
                order[i][1].focus();
                return;
            }
        }
    });
})();