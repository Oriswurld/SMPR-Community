document.addEventListener("DOMContentLoaded", function () {

    const likeForms = document.querySelectorAll(".discussion-like-form");

    likeForms.forEach(function (form) {

        form.addEventListener("submit", async function (event) {

            event.preventDefault();

            const button = form.querySelector(".discussion-like-btn");
            const label = button.querySelector(".like-label");
            const countElement = button.querySelector(".like-count");

            if (button.disabled) return;

            button.disabled = true;

            try {

                const response = await fetch(form.action, {
                    method: "POST",
                    body: new FormData(form),
                    headers: {
                        "X-Requested-With": "XMLHttpRequest"
                    }
                });

                if (!response.ok) {
                    throw new Error("Like request failed");
                }

                const data = await response.json();

                button.dataset.liked = data.liked;

                button.classList.toggle("liked", data.liked);

                label.textContent = data.liked ? "♥ Liked" : "♡ Like";

                countElement.textContent = data.like_count;

            } catch (error) {

                console.error("Like error:", error);

            } finally {

                button.disabled = false;

            }

        });

    });

});