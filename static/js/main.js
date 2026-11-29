
document.addEventListener('DOMContentLoaded', function () {

    // MOBILE NAVIGATION
    const menuToggle = document.querySelector('.menu-toggle');
    const navLinks = document.querySelector('.nav-links');

    if (menuToggle && navLinks) {
        menuToggle.addEventListener('click', function () {
            navLinks.classList.toggle('active');
        });

        navLinks.querySelectorAll('a').forEach(link => {
            link.addEventListener('click', function () {
                navLinks.classList.remove('active');
            });
        });
    }

    // SCROLL REVEAL ANIMATIONS
    const revealElements = document.querySelectorAll(
        '.section-label, .about h2, .activities h2, ' +
        '.activity-card, .event-placeholder, .value-card, ' +
        '.team-card, .gallery-placeholder, .final-cta h2'
    );

    revealElements.forEach(element => {
        element.classList.add('reveal');
    });

    const observer = new IntersectionObserver(entries => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('revealed');
                observer.unobserve(entry.target);
            }
        });
    }, {
        threshold: 0.15
    });

    revealElements.forEach(element => {
        observer.observe(element);
    });

    console.log('SMPR JavaScript loaded successfully!');
});
