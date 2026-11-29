/* =========================================================
   SMPR ABOUT PAGE — INTERACTIONS
   Adds effects to the existing markup. No content changes.
========================================================= */
(function () {
    'use strict';

    var root = document.documentElement;
    root.classList.add('js');

    var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;

    var $ = function (sel, ctx) { return (ctx || document).querySelector(sel); };
    var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); };
    var clamp = function (n, min, max) { return Math.min(max, Math.max(min, n)); };

    /* ---------- 1. Scroll progress bar ---------- */
    var bar = document.createElement('div');
    bar.className = 'scroll-progress';
    bar.setAttribute('aria-hidden', 'true');
    document.body.appendChild(bar);

    /* ---------- 2. Word-by-word heading reveal ---------- */
    function splitWords(el) {
        var i = 0;
        el.setAttribute('aria-label', el.textContent.replace(/\s+/g, ' ').trim());

        (function walk(node) {
            Array.prototype.slice.call(node.childNodes).forEach(function (child) {
                if (child.nodeType === 3) {
                    var frag = document.createDocumentFragment();
                    child.textContent.split(/(\s+)/).forEach(function (part) {
                        if (!part) return;
                        if (/^\s+$/.test(part)) {
                            frag.appendChild(document.createTextNode(' '));
                            return;
                        }
                        var word = document.createElement('span');
                        word.className = 'word';
                        word.setAttribute('aria-hidden', 'true');
                        var inner = document.createElement('span');
                        inner.className = 'word-inner';
                        inner.textContent = part;
                        inner.style.setProperty('--i', i++);
                        word.appendChild(inner);
                        frag.appendChild(word);
                    });
                    child.replaceWith(frag);
                } else if (child.nodeType === 1 && child.tagName !== 'BR') {
                    walk(child);
                }
            });
        })(el);

        el.classList.add('split');
    }

    var headings = $$(
        '.about-hero h1, .story-left h2, .statement-section h2, .purpose-heading h2,' +
        '.values-heading h2, .leadership-heading h2, .about-final h2'
    );

    /* ---------- 3. Scroll reveal ---------- */
    var revealSelectors = [
        '.about-hero-top', '.about-hero-bottom', '.hero-side-note',
        '.section-label', '.story-photo', '.story-description > *',
        '.statement-section > span', '.statement-section p',
        '.purpose-card', '.value-row',
        '.leadership-heading p', '.leader-card',
        '.about-final > span', '.about-final p'
    ];

    var revealEls = [];
    if (!reduce) {
        headings.forEach(splitWords);

        revealEls = $$(revealSelectors.join(','));
        revealEls.forEach(function (el) {
            var idx = Array.prototype.indexOf.call(el.parentElement.children, el);
            el.style.setProperty('--d', Math.min(idx * 100, 400) + 'ms');
            el.classList.add('reveal');
        });

        var io = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (!entry.isIntersecting) return;
                var el = entry.target;
                io.unobserve(el);
                // small delay so the initial hidden state paints first
                requestAnimationFrame(function () {
                    el.classList.add('in-view');
                });
                if (el.classList.contains('reveal')) {
                    var delay = parseInt(el.style.getPropertyValue('--d'), 10) || 0;
                    // hand control back to hover/tilt styles once revealed
                    setTimeout(function () {
                        el.classList.remove('reveal', 'in-view');
                    }, 1300 + delay);
                }
            });
        }, { threshold: 0.15, rootMargin: '0px 0px -6% 0px' });

        headings.concat(revealEls).forEach(function (el) { io.observe(el); });
    }

    /* ---------- 4. Hero mouse parallax ---------- */
    var hero = $('.about-hero');
    var star = $('.hero-star');

    if (hero && finePointer && !reduce) {
        hero.addEventListener('mousemove', function (e) {
            var r = hero.getBoundingClientRect();
            hero.style.setProperty('--px', (((e.clientX - r.left) / r.width) * 2 - 1).toFixed(3));
            hero.style.setProperty('--py', (((e.clientY - r.top) / r.height) * 2 - 1).toFixed(3));
        });
        hero.addEventListener('mouseleave', function () {
            hero.style.setProperty('--px', 0);
            hero.style.setProperty('--py', 0);
        });
    }

    /* "SCROLL TO EXPLORE" cue */
    var cue = $('.about-hero-bottom span:last-child');
    if (cue) {
        cue.classList.add('scroll-cue');
        cue.setAttribute('role', 'button');
        cue.setAttribute('tabindex', '0');
        var goDown = function () {
            var next = $('.story-section');
            if (next) next.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
        };
        cue.addEventListener('click', goDown);
        cue.addEventListener('keydown', function (e) {
            if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); goDown(); }
        });
    }

    /* ---------- 5. Tilt + spotlight cards ---------- */
    if (finePointer && !reduce) {
        $$('.story-photo, .purpose-card, .leader-card').forEach(function (el) {
            var max = el.classList.contains('story-photo') ? 5 : 8;
            el.setAttribute('data-tilt', max);

            el.addEventListener('mousemove', function (e) {
                var r = el.getBoundingClientRect();
                var x = (e.clientX - r.left) / r.width;
                var y = (e.clientY - r.top) / r.height;
                el.style.setProperty('--ry', ((x - 0.5) * max).toFixed(2) + 'deg');
                el.style.setProperty('--rx', (-(y - 0.5) * max).toFixed(2) + 'deg');
                el.style.setProperty('--mx', (x * 100).toFixed(1) + '%');
                el.style.setProperty('--my', (y * 100).toFixed(1) + '%');
                el.classList.add('is-tilting');
            });

            el.addEventListener('mouseleave', function () {
                el.style.setProperty('--rx', '0deg');
                el.style.setProperty('--ry', '0deg');
                el.classList.remove('is-tilting');
            });
        });
    }

    /* ---------- 6. Magnetic arrow + CTA ---------- */
    if (finePointer && !reduce) {
        $$('.about-final a, .leader-arrow').forEach(function (el) {
            el.classList.add('magnetic');
            var strength = el.classList.contains('leader-arrow') ? 0.45 : 0.3;
            var zone = el.classList.contains('leader-arrow') ? el.closest('.leader-card') : el;

            zone.addEventListener('mousemove', function (e) {
                var r = el.getBoundingClientRect();
                var dx = e.clientX - (r.left + r.width / 2);
                var dy = e.clientY - (r.top + r.height / 2);
                var limit = el.classList.contains('leader-arrow') ? 10 : 14;
                el.style.setProperty('--tx', clamp(dx * strength, -limit, limit).toFixed(1) + 'px');
                el.style.setProperty('--ty', clamp(dy * strength, -limit, limit).toFixed(1) + 'px');
            });
            zone.addEventListener('mouseleave', function () {
                el.style.setProperty('--tx', '0px');
                el.style.setProperty('--ty', '0px');
            });
        });
    }

    /* CTA click ripple */
    var cta = $('.about-final a');
    if (cta && !reduce) {
        cta.addEventListener('click', function (e) {
            var r = cta.getBoundingClientRect();
            var dot = document.createElement('span');
            dot.className = 'ripple';
            dot.style.left = (e.clientX - r.left) + 'px';
            dot.style.top = (e.clientY - r.top) + 'px';
            cta.appendChild(dot);
            setTimeout(function () { dot.remove(); }, 700);
        });
    }

    /* ---------- 7. Values: click / keyboard / tap highlight ---------- */
    var rows = $$('.value-row');
    rows.forEach(function (row) {
        row.setAttribute('tabindex', '0');
        row.setAttribute('role', 'button');
        row.setAttribute('aria-pressed', 'false');

        var toggle = function () {
            var willOpen = !row.classList.contains('is-active');
            rows.forEach(function (r) {
                r.classList.remove('is-active');
                r.setAttribute('aria-pressed', 'false');
            });
            if (willOpen) {
                row.classList.add('is-active');
                row.setAttribute('aria-pressed', 'true');
            }
        };

        row.addEventListener('click', toggle);
        row.addEventListener('keydown', function (e) {
            if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); }
        });
    });

    /* ---------- 8. Scroll-linked effects ---------- */
    var progressEls = $$('.statement-section h2, .about-final h2');
    var ticking = false;

    function onScroll() {
        if (ticking) return;
        ticking = true;
        requestAnimationFrame(function () {
            var max = root.scrollHeight - window.innerHeight;
            bar.style.transform = 'scaleX(' + (max > 0 ? window.scrollY / max : 0).toFixed(4) + ')';

            if (!reduce) {
                if (star) star.style.setProperty('--rot', (window.scrollY * 0.25).toFixed(1) + 'deg');
                progressEls.forEach(function (el) {
                    var r = el.getBoundingClientRect();
                    var p = clamp((window.innerHeight - r.top) / (window.innerHeight * 0.9), 0, 1);
                    el.style.setProperty('--p', p.toFixed(3));
                });
            }
            ticking = false;
        });
    }

    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    onScroll();

    /* ---------- 9. Side dot navigation ---------- */
    var sections = [
        ['.about-hero', 'INTRO'],
        ['.story-section', 'THE STORY'],
        ['.statement-section', 'OUR KIND OF SOCIAL'],
        ['.purpose-section', 'WHAT DRIVES US'],
        ['.values-section', 'WHAT WE BELIEVE'],
        ['.leadership-section', 'THE PEOPLE'],
        ['.about-final', 'JOIN US']
    ].map(function (pair) { return { el: $(pair[0]), label: pair[1] }; })
     .filter(function (s) { return s.el; });

    if (sections.length) {
        var nav = document.createElement('nav');
        nav.className = 'dot-nav';
        nav.setAttribute('aria-label', 'Page sections');

        var dots = sections.map(function (s) {
            var b = document.createElement('button');
            b.type = 'button';
            b.setAttribute('data-label', s.label);
            b.setAttribute('aria-label', 'Go to ' + s.label.toLowerCase());
            b.addEventListener('click', function () {
                s.el.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
            });
            nav.appendChild(b);
            return b;
        });
        document.body.appendChild(nav);

        var spy = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (!entry.isIntersecting) return;
                var idx = sections.findIndex(function (s) { return s.el === entry.target; });
                dots.forEach(function (d, n) { d.classList.toggle('active', n === idx); });
            });
        }, { rootMargin: '-45% 0px -45% 0px' });

        sections.forEach(function (s) { spy.observe(s.el); });
    }

    /* ---------- 10. Cursor follower (desktop only) ---------- */
    if (finePointer && !reduce) {
        var ring = document.createElement('div');
        ring.className = 'cursor-ring';
        ring.setAttribute('aria-hidden', 'true');
        document.body.appendChild(ring);

        var tx = 0, ty = 0, cx = 0, cy = 0, running = false;

        var loop = function () {
            cx += (tx - cx) * 0.18;
            cy += (ty - cy) * 0.18;
            ring.style.transform = 'translate3d(' + cx.toFixed(1) + 'px,' + cy.toFixed(1) + 'px,0)';
            if (Math.abs(tx - cx) > 0.1 || Math.abs(ty - cy) > 0.1) {
                requestAnimationFrame(loop);
            } else {
                running = false;
            }
        };

        window.addEventListener('mousemove', function (e) {
            tx = e.clientX;
            ty = e.clientY;
            ring.classList.add('visible');
            if (!running) { running = true; requestAnimationFrame(loop); }
        }, { passive: true });

        document.addEventListener('mouseleave', function () { ring.classList.remove('visible'); });

        var growSel = 'a, button, [role="button"], .value-row, .leader-card, .purpose-card, .story-photo';
        document.addEventListener('mouseover', function (e) {
            ring.classList.toggle('grow', !!e.target.closest(growSel));
        });
    }
})();