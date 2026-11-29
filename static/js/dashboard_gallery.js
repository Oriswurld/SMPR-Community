/* =========================================================
   SMPR - Dashboard Gallery (photos + videos)
   File: static/js/dashboard_gallery.js

   Handles:
   1. Scroll-in animations
   2. Animated stat counters
   3. Category + type (photo / video) filtering
   4. Fullscreen viewer for photos AND videos
      (click, arrows, keyboard, swipe)

   A tile becomes a video when it has data-type="video" and one of:
     data-video="..."  a video file you host (mp4 / webm)
     data-embed="..."  a YouTube or Vimeo embed URL
   With neither, the viewer shows a "video placeholder".
   ========================================================= */

   (function () {
    "use strict";

    var page = document.getElementById("dgPage");
    if (!page) return;

    // Lets the CSS hide tiles until they scroll into view
    // (without JS everything simply stays visible)
    page.classList.add("dg-js");

    var reduceMotion = window.matchMedia &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    function all(selector, root) {
        return Array.prototype.slice.call((root || document).querySelectorAll(selector));
    }

    function typeOf(item) {
        return item.getAttribute("data-type") === "video" ? "video" : "photo";
    }

    var items = all(".dg-item", page);
    var categoryButtons = all(".dg-filter", page);
    var typeButtons = all(".dg-type", page);
    var revealables = all("[data-reveal]", page);
    var emptyMessage = document.getElementById("dgEmpty");
    var showing = document.getElementById("dgShowing");

    /* ---------------------------------------------------------
       1. Scroll-in animations
       --------------------------------------------------------- */
    items.forEach(function (item, index) {
        item.style.setProperty("--i", index % 6);
    });

    var revealTargets = items.concat(revealables);

    if ("IntersectionObserver" in window && !reduceMotion) {
        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add("is-visible");
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });

        revealTargets.forEach(function (el) { observer.observe(el); });
    } else {
        revealTargets.forEach(function (el) { el.classList.add("is-visible"); });
    }

    /* ---------------------------------------------------------
       2. Animated stat counters (counted from the page itself)
       --------------------------------------------------------- */
    function animateCount(el, target) {
        if (reduceMotion || target === 0) {
            el.textContent = target;
            return;
        }

        var duration = 1100;
        var start = null;
        el.textContent = 0;

        function tick(timestamp) {
            if (start === null) start = timestamp;
            var progress = Math.min((timestamp - start) / duration, 1);
            var eased = 1 - Math.pow(1 - progress, 3);
            el.textContent = Math.round(target * eased);
            if (progress < 1) requestAnimationFrame(tick);
        }

        requestAnimationFrame(tick);
    }

    var counts = {
        photos: items.filter(function (item) { return typeOf(item) === "photo"; }).length,
        videos: items.filter(function (item) { return typeOf(item) === "video"; }).length,
        categories: Math.max(categoryButtons.length - 1, 0)     // minus the "All" button
    };

    all("[data-count]", page).forEach(function (el) {
        var target = counts[el.getAttribute("data-count")] || 0;
        setTimeout(function () { animateCount(el, target); }, 450);
    });

    /* ---------------------------------------------------------
       3. Filtering (category + type work together)
       --------------------------------------------------------- */
    var state = {
        category: "all",
        categoryLabel: "",
        type: "all"
    };

    function restartAnimation(item) {
        item.classList.remove("is-visible");
        void item.offsetWidth;                 // force reflow so it replays
        item.classList.add("is-visible");
    }

    function updateShowing(count) {
        if (!showing) return;

        var noun = state.type === "photo" ? "photo"
                 : state.type === "video" ? "video"
                 : "moment";
        if (count !== 1) noun += "s";

        var where = state.category !== "all" ? " in " + state.categoryLabel : "";
        showing.textContent = "Showing " + count + " " + noun + where;
    }

    function applyFilters() {
        var visibleCount = 0;

        items.forEach(function (item) {
            var categoryMatch = state.category === "all" ||
                item.getAttribute("data-category") === state.category;
            var typeMatch = state.type === "all" || typeOf(item) === state.type;
            var match = categoryMatch && typeMatch;

            item.hidden = !match;

            if (match) {
                item.style.setProperty("--i", Math.min(visibleCount, 7));
                restartAnimation(item);
                visibleCount++;
            }
        });

        if (emptyMessage) emptyMessage.hidden = visibleCount !== 0;
        updateShowing(visibleCount);
    }

    function activate(buttons, active) {
        buttons.forEach(function (button) {
            var on = button === active;
            button.classList.toggle("is-active", on);
            button.setAttribute("aria-pressed", on ? "true" : "false");
        });
    }

    categoryButtons.forEach(function (button) {
        button.addEventListener("click", function () {
            if (button.classList.contains("is-active")) return;

            activate(categoryButtons, button);
            state.category = button.getAttribute("data-filter");
            state.categoryLabel = button.textContent.trim();
            applyFilters();
        });
    });

    typeButtons.forEach(function (button) {
        button.addEventListener("click", function () {
            if (button.classList.contains("is-active")) return;

            activate(typeButtons, button);
            state.type = button.getAttribute("data-type");
            applyFilters();
        });
    });

    /* ---------------------------------------------------------
       4. Fullscreen viewer
       --------------------------------------------------------- */
    var lightbox = document.getElementById("dgLightbox");
    if (!lightbox) return;

    // Move it to <body> so it always covers the whole dashboard
    document.body.appendChild(lightbox);

    var stage = lightbox.querySelector(".dg-lb-stage");
    var mediaBox = document.getElementById("dgLbPhoto");
    var categoryEl = document.getElementById("dgLbCategory");
    var titleEl = document.getElementById("dgLbTitle");
    var countEl = document.getElementById("dgLbCount");
    var closeBtn = lightbox.querySelector(".dg-lb-close");
    var prevBtn = lightbox.querySelector(".dg-lb-prev");
    var nextBtn = lightbox.querySelector(".dg-lb-next");

    var current = null;
    var lastFocused = null;
    var closeTimer = null;

    // Only these hosts may be embedded
    var ALLOWED_EMBED_HOSTS = [
        "youtube.com",
        "youtube-nocookie.com",
        "player.vimeo.com"
    ];

    function safeEmbedUrl(raw) {
        if (!raw) return null;

        try {
            var url = new URL(raw, window.location.href);
            var host = url.hostname.replace(/^www\./, "");

            if (url.protocol === "https:" && ALLOWED_EMBED_HOSTS.indexOf(host) !== -1) {
                return url.href;
            }
        } catch (error) {
            /* invalid URL: fall through */
        }

        return null;
    }

    function visibleItems() {
        return items.filter(function (item) { return !item.hidden; });
    }

    function isOpen() {
        return !lightbox.hidden && lightbox.classList.contains("is-open");
    }

    // Copy the placeholder gradient (photo-one, photo-two...) onto the viewer
    function copyPlaceholder(item) {
        var holder = item.querySelector(".dg-photo");
        if (!holder) return;

        Array.prototype.forEach.call(holder.classList, function (name) {
            if (/^photo-/.test(name)) mediaBox.classList.add(name);
        });
    }

    function renderPhoto(item) {
        var img = item.querySelector("img");

        if (img) {
            var clone = document.createElement("img");
            clone.src = img.currentSrc || img.src;
            clone.alt = img.alt || "";
            mediaBox.appendChild(clone);
            return;
        }

        copyPlaceholder(item);

        var label = item.querySelector(".dg-photo-label");
        if (label) {
            var span = document.createElement("span");
            span.textContent = label.textContent;
            mediaBox.appendChild(span);
        }
    }

    function renderVideo(item) {
        var embedUrl = safeEmbedUrl(item.getAttribute("data-embed"));
        var file = item.getAttribute("data-video");
        var thumb = item.querySelector("img");
        var title = item.querySelector(".dg-overlay h3");

        if (embedUrl) {
            // YouTube / Vimeo
            var iframe = document.createElement("iframe");
            iframe.src = embedUrl + (embedUrl.indexOf("?") === -1 ? "?" : "&") + "autoplay=1";
            iframe.title = title ? title.textContent : "Video";
            iframe.allow = "autoplay; fullscreen; picture-in-picture; encrypted-media";
            iframe.allowFullscreen = true;
            mediaBox.appendChild(iframe);
            return;
        }

        if (file) {
            // A video file you host
            var video = document.createElement("video");
            video.src = file;
            video.controls = true;
            video.playsInline = true;
            video.preload = "metadata";
            if (thumb) video.poster = thumb.currentSrc || thumb.src;
            mediaBox.appendChild(video);

            var attempt = video.play();
            if (attempt && attempt.catch) attempt.catch(function () { /* user can press play */ });
            return;
        }

        // Placeholder: no video attached yet
        copyPlaceholder(item);

        var play = document.createElement("div");
        play.className = "dg-lb-play";
        play.textContent = "▶";
        mediaBox.appendChild(play);

        var label = item.querySelector(".dg-photo-label");
        if (label) {
            var span = document.createElement("span");
            span.textContent = label.textContent + " (placeholder)";
            mediaBox.appendChild(span);
        }
    }

    function render(item) {
        var list = visibleItems();
        var position = list.indexOf(item);
        var isVideo = typeOf(item) === "video";

        mediaBox.className = "dg-lb-photo" + (isVideo ? " is-video" : "");
        mediaBox.innerHTML = "";

        if (isVideo) {
            renderVideo(item);
        } else {
            renderPhoto(item);
        }

        // Replay the little swap animation
        mediaBox.classList.remove("is-swapping");
        void mediaBox.offsetWidth;
        mediaBox.classList.add("is-swapping");

        // Caption
        var category = item.querySelector(".dg-overlay span");
        var title = item.querySelector(".dg-overlay h3");
        categoryEl.textContent = (category ? category.textContent : "") + (isVideo ? " · VIDEO" : "");
        titleEl.textContent = title ? title.textContent : "";
        countEl.textContent = (position + 1) + " / " + list.length;

        // Arrows are pointless with a single tile
        var single = list.length < 2;
        prevBtn.hidden = single;
        nextBtn.hidden = single;
    }

    // Stop any playing video / embed (used on close)
    function stopMedia() {
        var video = mediaBox.querySelector("video");
        if (video) video.pause();

        var iframe = mediaBox.querySelector("iframe");
        if (iframe) iframe.src = "about:blank";
    }

    function openLightbox(item) {
        lastFocused = document.activeElement;
        current = item;
        render(item);

        clearTimeout(closeTimer);
        lightbox.hidden = false;
        document.body.classList.add("dg-lock");

        // Two frames so the opening transition actually plays
        requestAnimationFrame(function () {
            requestAnimationFrame(function () {
                lightbox.classList.add("is-open");
            });
        });

        closeBtn.focus();
    }

    function closeLightbox() {
        stopMedia();

        lightbox.classList.remove("is-open");
        document.body.classList.remove("dg-lock");

        closeTimer = setTimeout(function () {
            lightbox.hidden = true;
            mediaBox.innerHTML = "";
        }, 320);

        if (lastFocused && lastFocused.focus) lastFocused.focus();
    }

    function step(direction) {
        var list = visibleItems();
        if (list.length < 2) return;

        var position = list.indexOf(current);
        current = list[(position + direction + list.length) % list.length];
        render(current);                       // render() replaces (and so stops) the old media
    }

    function trapFocus(event) {
        var focusable = all("button:not([hidden]), video[controls], iframe", lightbox);
        if (!focusable.length) return;

        var first = focusable[0];
        var last = focusable[focusable.length - 1];

        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    }

    // Open from a click or from the keyboard
    items.forEach(function (item) {
        item.addEventListener("click", function () { openLightbox(item); });

        item.addEventListener("keydown", function (event) {
            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                openLightbox(item);
            }
        });
    });

    // Close (backdrop and × button both carry data-close)
    lightbox.addEventListener("click", function (event) {
        if (event.target.closest("[data-close]")) closeLightbox();
    });

    prevBtn.addEventListener("click", function () { step(-1); });
    nextBtn.addEventListener("click", function () { step(1); });

    document.addEventListener("keydown", function (event) {
        if (!isOpen()) return;

        var onVideo = event.target && event.target.tagName === "VIDEO";

        if (event.key === "Escape") {
            closeLightbox();
        } else if (event.key === "ArrowLeft" && !onVideo) {
            step(-1);                          // on a video, arrows seek instead
        } else if (event.key === "ArrowRight" && !onVideo) {
            step(1);
        } else if (event.key === "Tab") {
            trapFocus(event);
        }
    });

    // Swipe left / right on touch screens (not on a video, so seeking still works)
    var touchStartX = null;

    stage.addEventListener("touchstart", function (event) {
        touchStartX = event.target.closest("video, iframe")
            ? null
            : event.changedTouches[0].clientX;
    }, { passive: true });

    stage.addEventListener("touchend", function (event) {
        if (touchStartX === null) return;

        var deltaX = event.changedTouches[0].clientX - touchStartX;
        touchStartX = null;

        if (Math.abs(deltaX) > 50) step(deltaX < 0 ? 1 : -1);
    }, { passive: true });
})();