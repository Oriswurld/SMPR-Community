/* SMPR auth page: login / signup switching & rotating community quotes
   Matches auth.html + auth.css. Save as static/js/auth.js */
   (() => {
    'use strict';

    const section = document.querySelector('.auth-section');
    const title   = document.getElementById('auth-title');
    const desc    = document.getElementById('auth-description');

    const tabs = {
        login:  document.getElementById('login-tab'),
        signup: document.getElementById('signup-tab'),
    };

    const forms = {
        login:  document.getElementById('login-form'),
        signup: document.getElementById('signup-form'),
    };

    if (!section || !tabs.login || !tabs.signup || !forms.login || !forms.signup) return;

    const COPY = {
        login: {
            title: 'Welcome back',
            text:  'Good to have you back. Log in and catch up with your people.',
        },
        signup: {
            title: 'Join the community',
            text:  'Create your account and start making memories with your people.',
        },
    };

    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const canHover     = window.matchMedia('(hover: hover)').matches; // avoids popping the keyboard on phones
    let current = null;

    /* ---------- heading ---------- */
    function setHeading(mode) {
        title.textContent = COPY[mode].title;

        const dot = document.createElement('span');
        dot.textContent = '.';
        title.appendChild(dot);

        desc.textContent = COPY[mode].text;

        if (!reduceMotion && title.animate) {
            const keyframes = [
                { opacity: 0, transform: 'translateY(10px)' },
                { opacity: 1, transform: 'translateY(0)' },
            ];
            const options = { duration: 350, easing: 'ease-out' };
            title.animate(keyframes, options);
            desc.animate(keyframes, options);
        }
    }

    /* ---------- switching ---------- */
    function switchMode(mode, { focus = true, updateHash = true } = {}) {
        if (!forms[mode] || mode === current) return;
        current = mode;

        Object.keys(forms).forEach((key) => {
            const active = key === mode;
            tabs[key].classList.toggle('active', active);
            tabs[key].setAttribute('aria-selected', String(active));
            forms[key].classList.toggle('hidden', !active);
        });

        setHeading(mode);

        if (updateHash) {
            history.replaceState(null, '', `${location.pathname}${location.search}#${mode}`);
        }

        if (focus && canHover) {
            const first = forms[mode].querySelector('input:not([type="hidden"])');
            if (first) setTimeout(() => first.focus({ preventScroll: true }), 60);
        }
    }

    tabs.login.addEventListener('click',  () => switchMode('login'));
    tabs.signup.addEventListener('click', () => switchMode('signup'));

    document.querySelectorAll('[data-switch]').forEach((btn) => {
        btn.addEventListener('click', () => switchMode(btn.dataset.switch));
    });

    /* ---------- which form to show first ----------
       1. /auth/?mode=signup or /auth/#signup  (e.g. a "Sign up" link elsewhere)
       2. data-initial-mode="signup" on .auth-section (e.g. re-show signup after a failed POST)
       3. login                                                                 */
    function readInitialMode() {
        const fromQuery = new URLSearchParams(location.search).get('mode');
        const fromHash  = location.hash.replace('#', '');
        const fromAttr  = section.dataset.initialMode;

        return [fromQuery, fromHash, fromAttr].find((m) => m === 'login' || m === 'signup') || 'login';
    }

    // Tab buttons need a role for assistive tech
    tabs.login.setAttribute('role', 'tab');
    tabs.signup.setAttribute('role', 'tab');
    tabs.login.parentElement.setAttribute('role', 'tablist');

    switchMode(readInitialMode(), { focus: false, updateHash: false });

    window.addEventListener('hashchange', () => {
        const mode = location.hash.replace('#', '');
        if (mode === 'login' || mode === 'signup') switchMode(mode, { updateHash: false });
    });

    /* ---------- confirm password must match ---------- */
    const pw1 = document.getElementById('signup-password');
    const pw2 = document.getElementById('signup-confirm-password');

    function checkPasswords() {
        if (!pw1 || !pw2) return;
        const mismatch = pw2.value !== '' && pw1.value !== pw2.value;
        pw2.setCustomValidity(mismatch ? 'Passwords do not match.' : '');
    }

    if (pw1 && pw2) {
        pw1.addEventListener('input', checkPasswords);
        pw2.addEventListener('input', checkPasswords);
    }

    /* ---------- stop double submits ---------- */
    Object.values(forms).forEach((form) => {
        form.addEventListener('submit', () => {
            const btn = form.querySelector('.auth-submit');
            if (!btn) return;

            btn.dataset.label = btn.innerHTML;
            btn.disabled = true;
            btn.textContent = 'Please wait…';
        });
    });

    // If the person hits Back, the browser may restore a disabled button
    window.addEventListener('pageshow', (event) => {
        if (!event.persisted) return;

        document.querySelectorAll('.auth-submit').forEach((btn) => {
            if (btn.dataset.label) btn.innerHTML = btn.dataset.label;
            btn.disabled = false;
        });
    });

    /* ---------- rotating community quotes (shuffled) ---------- */
    const quoteWrap = document.querySelector('.vibe-quote-wrap');
    const quoteEl   = document.getElementById('vibe-quote');
    const authorEl  = document.getElementById('vibe-author');
    const vibeCard  = document.querySelector('.auth-vibe-card');

    if (quoteWrap && quoteEl && authorEl) {
        const QUOTES = [
            {
                text: '“Came for one weekend hangout and found my favorite people in the city.”',
                author: '— Uche, Member',
            },
            {
                text: '“No awkward small talk—just good energy, spontaneous plans, and real friendships.”',
                author: '— Gamer, Member',
            },
            {
                text: '“They’re legit my family now and there’s literally no dull time with them.”',
                author: '— Nita, Member',
            },
            {
                text: '“From game nights to random Friday linkups, SMPR actually makes weekends feel alive.”',
                author: '— Trouble Fire, Member',
            },
            {
                text: '“You show up solo once and leave with a whole crew looking out for you.”',
                author: '— David, Member',
            },
            {
                text: '“Zero clout chasing, just genuine people who actually show up when plans are made.”',
                author: '— Chinedu, Member',
            },
            {
                text: '“You dont just get to make money, you get to make friends.”',
                author: '— Henrriatta, Member',
            },
        ];

        // Fisher-Yates shuffle so the order is random each visit without immediate repeats
        for (let i = QUOTES.length - 1; i > 0; i--) {
            const j = Math.floor(Math.random() * (i + 1));
            [QUOTES[i], QUOTES[j]] = [QUOTES[j], QUOTES[i]];
        }

        let index = 0;
        let paused = false;

        function renderQuote(item) {
            quoteEl.textContent = item.text;
            authorEl.textContent = item.author;
        }

        renderQuote(QUOTES[0]);

        if (!reduceMotion) {
            if (vibeCard) {
                vibeCard.addEventListener('mouseenter', () => { paused = true; });
                vibeCard.addEventListener('mouseleave', () => { paused = false; });
            }

            setInterval(() => {
                if (paused || document.hidden) return;

                quoteWrap.classList.add('is-fading');

                setTimeout(() => {
                    index = (index + 1) % QUOTES.length;
                    renderQuote(QUOTES[index]);
                    quoteWrap.classList.remove('is-fading');
                }, 350);
            }, 4500);
        }
    }
    
    document.querySelectorAll('.password-toggle').forEach((btn) => {
        btn.addEventListener('click', () => {
            const input = document.getElementById(btn.dataset.target);
            if (!input) return;
    
            const isHidden = input.type === 'password';
            input.type = isHidden ? 'text' : 'password';
            btn.classList.toggle('is-visible', isHidden);
            btn.setAttribute('aria-pressed', String(isHidden));
            btn.setAttribute('aria-label', isHidden ? 'Hide password' : 'Show password');
        });
    });
})();