(() => {
    'use strict';

    // 1. Live preview of Full Name & Avatar Initial as the user types
    const firstInput = document.querySelector('input[name="first_name"]');
    const lastInput = document.querySelector('input[name="last_name"]');
    const previewName = document.getElementById('editPreviewName');
    const avatarEl = document.getElementById('editAvatar');

    if (previewName && (firstInput || lastInput)) {
        const fallback = previewName.dataset.fallback || '';
        const updatePreview = () => {
            const full = [firstInput?.value.trim(), lastInput?.value.trim()]
                .filter(Boolean)
                .join(' ');
            const display = full || fallback;
            previewName.textContent = display;
            if (avatarEl && display) {
                avatarEl.textContent = display.charAt(0).toUpperCase();
            }
        };

        firstInput?.addEventListener('input', updatePreview);
        lastInput?.addEventListener('input', updatePreview);
    }

    // 2. Show / Hide Passwords toggle
    const toggle = document.getElementById('togglePasswords');
    const passwordForm = document.getElementById('passwordForm');

    if (toggle && passwordForm) {
        toggle.addEventListener('change', () => {
            const type = toggle.checked ? 'text' : 'password';
            passwordForm
                .querySelectorAll('input[type="password"], input[type="text"]')
                .forEach((input) => {
                    input.type = type;
                });
        });
    }

    // 3. Auto-scroll to password form if password validation failed
    if (passwordForm?.dataset.hasErrors === 'true') {
        passwordForm.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
})();