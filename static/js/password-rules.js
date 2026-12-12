(function () {
    var pw = document.getElementById('signup-password');
    var pw2 = document.getElementById('signup-confirm-password');
    var user = document.getElementById('signup-username');
    var email = document.getElementById('signup-email');
    var list = document.getElementById('pw-rules');
    if (!pw || !pw2 || !list) return;

    function contains(p, s) {
        s = (s || '').toLowerCase().trim();
        return s.length >= 3 && p.indexOf(s) !== -1;
    }

    // Map each rule shown on the page (Django's own wording) to a live check
    var lengthMin = 8;
    list.querySelectorAll('li').forEach(function (li) {
        if (li.dataset.rule) return;               // e.g. the "match" item
        var t = li.textContent.toLowerCase();
        if (t.indexOf('characters') > -1) {
            li.dataset.rule = 'length';
            var n = t.match(/(\d+)\s+characters/);
            if (n) lengthMin = parseInt(n[1], 10);
        } else if (t.indexOf('numeric') > -1) {
            li.dataset.rule = 'numeric';
        } else if (t.indexOf('similar') > -1) {
            li.dataset.rule = 'similar';
        } else if (t.indexOf('common') > -1) {
            li.dataset.rule = 'common';            // checked on the server only
        }
    });

    var rules = {
        length:  function (v) { return v.length >= lengthMin; },
        numeric: function (v) { return v.length > 0 && !/^\d+$/.test(v); },
        similar: function (v) {
            var p = v.toLowerCase();
            var local = ((email && email.value) || '').split('@')[0];
            return v.length > 0 &&
                   !contains(p, user && user.value) &&
                   !contains(p, local);
        },
        match:   function (v) { return v.length > 0 && v === pw2.value; },
        common:  null                              // can't be checked in the browser
    };

    function update() {
        var v = pw.value, all = true;
        list.querySelectorAll('li').forEach(function (li) {
            var fn = rules[li.dataset.rule];
            if (!fn) return;                       // "too common" stays neutral
            var ok = fn(v);
            if (!ok) all = false;
            li.classList.toggle('ok', ok);
            li.classList.toggle('bad', !ok && v.length > 0);
        });
        return all;
    }

    [pw, pw2, user, email].forEach(function (el) {
        if (el) el.addEventListener('input', update);
    });

    // block submit until the visible rules pass
    pw.form.addEventListener('submit', function (e) {
        if (!update()) {
            e.preventDefault();
            pw.focus();
            list.classList.remove('shake');
            void list.offsetWidth;
            list.classList.add('shake');
        }
    });
    update();
})();