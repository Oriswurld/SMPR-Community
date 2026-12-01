/* Scrolls the active pill into view in the phone nav bar. */
(function () {
    function go() {
      var nav = document.querySelector('.dashboard-nav');
      var a = nav && nav.querySelector('.dashboard-nav-link.active');
      if (!a || nav.scrollWidth <= nav.clientWidth) return;
      nav.scrollLeft = a.offsetLeft - (nav.clientWidth - a.offsetWidth) / 2;
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
  })();