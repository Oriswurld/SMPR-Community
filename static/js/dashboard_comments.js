
document.addEventListener("DOMContentLoaded", function () {

    // =====================================
    // PREVENT DOUBLE INITIALIZATION
    // =====================================

    if (window.smprCommentsInitialized) return;
    window.smprCommentsInitialized = true;


    // =====================================
    // HELPER: GET CSRF TOKEN
    // =====================================

    function getCsrfToken(section) {
        const token = section.querySelector(
            "input[name='csrfmiddlewaretoken']"
        );

        return token ? token.value : "";
    }


    // =====================================
    // HELPER: HANDLE JSON RESPONSES
    // =====================================

    async function getResponseData(response) {

        const responseText = await response.text();

        let data;

        try {
            data = JSON.parse(responseText);
        } catch (error) {
            throw new Error(
                `Server returned an unexpected response (HTTP ${response.status}). Please check your Django view or URL.`
            );
        }

        if (!response.ok || !data.success) {
            throw new Error(
                data.error || `Request failed (HTTP ${response.status}).`
            );
        }

        return data;
    }


    // =====================================
    // HELPER: FORMAT TIMESTAMP
    // =====================================

    function formatCommentTime(dateString) {

        if (!dateString) return "Just now";

        const date = new Date(dateString);

        if (Number.isNaN(date.getTime())) {
            return dateString;
        }

        return date.toLocaleString(undefined, {
            month: "short",
            day: "numeric",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit"
        });
    }


    // =====================================
    // CREATE COMMENT ELEMENT
    // =====================================

    function createCommentElement(data) {

        const comment = document.createElement("div");

        comment.className = "discussion-comment";

        comment.dataset.commentId = data.id;
        comment.dataset.editUrl = data.edit_url || "";
        comment.dataset.deleteUrl = data.delete_url || "";

        const avatar = document.createElement("div");

        avatar.className = "comment-avatar";
        avatar.textContent = data.author.charAt(0).toUpperCase();

        const contentWrapper = document.createElement("div");

        contentWrapper.className = "comment-content";

        const meta = document.createElement("div");

        meta.className = "comment-meta";

        const author = document.createElement("strong");

        author.textContent = data.author;

        const time = document.createElement("small");

        time.textContent = data.created_at || "Just now";

        meta.append(author, time);

        const paragraph = document.createElement("p");

        paragraph.className = "comment-text";
        paragraph.textContent = data.content;

        contentWrapper.append(meta, paragraph);

        // Only show editing controls to the comment owner.
        if (data.is_owner !== false) {

            const controls = document.createElement("div");

            controls.className = "comment-controls";

            const editButton = document.createElement("button");

            editButton.type = "button";
            editButton.className = "comment-edit-btn";
            editButton.innerHTML = "<span>✎</span> Edit";

            const deleteButton = document.createElement("button");

            deleteButton.type = "button";
            deleteButton.className = "comment-delete-btn";
            deleteButton.innerHTML = "<span>×</span> Delete";

            controls.append(editButton, deleteButton);

            contentWrapper.append(controls);
        }

        comment.append(avatar, contentWrapper);

        return comment;
    }


    // =====================================
    // CANCEL INLINE EDITOR
    // =====================================

    function cancelEditing(comment) {

        if (!comment) return;

        const textarea = comment.querySelector(".comment-edit-area");
        const actions = comment.querySelector(".comment-edit-actions");
        const paragraph = comment.querySelector(".comment-text");
        const controls = comment.querySelector(".comment-controls");

        if (textarea) textarea.remove();

        if (actions) actions.remove();

        if (paragraph) paragraph.style.display = "";

        if (controls) controls.style.display = "";
    }


    // =====================================
    // LOAD MORE COMMENTS
    // =====================================

    async function loadMoreComments(button) {

        if (!button || button.disabled) return;

        const section = button.closest(".discussion-comments");

        if (!section) return;

        const commentsList = section.querySelector(".comments-list");

        const countElement = section.querySelector(".comment-count");

        if (!commentsList) return;

        const offset = parseInt(button.dataset.offset || "2", 10);

        const limit = parseInt(button.dataset.limit || "10", 10);

        const total = parseInt(countElement?.textContent || "0", 10);

        button.disabled = true;
        button.textContent = "Loading comments...";

        try {

            const url = new URL(
                button.dataset.loadUrl,
                window.location.origin
            );

            url.searchParams.set("offset", offset);
            url.searchParams.set("limit", limit);

            const response = await fetch(url, {
                method: "GET",
                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            const data = await getResponseData(response);

            data.comments.forEach(function (commentData) {

                const isEdited =
                    commentData.updated_at &&
                    commentData.created_at &&
                    new Date(commentData.updated_at).getTime() >
                    new Date(commentData.created_at).getTime();

                const comment = createCommentElement({

                    id: commentData.id,

                    author: commentData.author,

                    content: commentData.content,

                    created_at: isEdited
                        ? "Edited · " + formatCommentTime(commentData.updated_at)
                        : formatCommentTime(commentData.created_at),

                    edit_url: commentData.edit_url,

                    delete_url: commentData.delete_url,

                    is_owner: commentData.is_owner

                });

                comment.dataset.createdAt = commentData.created_at;
                comment.dataset.updatedAt = commentData.updated_at;

                commentsList.appendChild(comment);

            });

            const newOffset = offset + data.comments.length;

            button.dataset.offset = newOffset;

            if (!data.has_more || data.comments.length === 0) {

                button.remove();

            } else {

                const remaining = Math.max(
                    total - newOffset,
                    0
                );

                button.textContent =
                    `Load more comments (${remaining} remaining)`;

                button.disabled = false;
            }

        } catch (error) {

            button.textContent = "Try again";

            button.disabled = false;

            console.error("Loading comments error:", error);
        }
    }


    // =====================================
    // CREATE COMMENTS WITHOUT REFRESHING
    // =====================================

    document.querySelectorAll(".discussion-comment-form").forEach(function (form) {

        form.addEventListener("submit", async function (event) {

            event.preventDefault();

            if (form.dataset.submitting === "true") return;

            const input = form.querySelector("[name='content']");

            const button = form.querySelector("button");

            const section = form.closest(".discussion-comments");

            if (!input || !button || !section) return;

            const commentsList = section.querySelector(".comments-list");

            const countElement = section.querySelector(".comment-count");

            const errorElement = section.querySelector(".comment-error");

            const content = input.value.trim();

            if (!content) return;

            if (content.length > 1000) {

                if (errorElement) {
                    errorElement.textContent =
                        "Comment cannot exceed 1000 characters.";
                }

                return;
            }

            form.dataset.submitting = "true";

            button.disabled = true;

            if (errorElement) errorElement.textContent = "";

            try {

                const response = await fetch(form.action, {

                    method: "POST",

                    body: new FormData(form),

                    headers: {
                        "X-Requested-With": "XMLHttpRequest"
                    }

                });

                const data = await getResponseData(response);

                const emptyMessage = commentsList.querySelector(".no-comments");

                if (emptyMessage) {
                    emptyMessage.remove();
                }

                const newComment = createCommentElement(data.comment);

                // Newest comments always appear first.
                commentsList.prepend(newComment);

                // Keep the initial two-comment display tidy.
                const loadButton = section.querySelector(".load-more-comments");

                if (loadButton) {

                    const visibleComments =
                        commentsList.querySelectorAll(".discussion-comment");

                    if (visibleComments.length > 2) {

                        visibleComments[visibleComments.length - 1].remove();

                    }

                    loadButton.dataset.offset =
                        parseInt(loadButton.dataset.offset || "2", 10);

                    const remaining = Math.max(
                        parseInt(data.comment_count, 10) -
                        parseInt(loadButton.dataset.offset, 10),
                        0
                    );

                    if (remaining > 0) {

                        loadButton.textContent =
                            `View all ${remaining} older comments`;

                    } else {

                        loadButton.remove();

                    }
                }

                if (countElement) {
                    countElement.textContent = data.comment_count;
                }

                input.value = "";

            } catch (error) {

                if (errorElement) {
                    errorElement.textContent = error.message;
                }

                console.error("Comment creation error:", error);

            } finally {

                form.dataset.submitting = "false";

                button.disabled = false;

            }

        });

    });


    // =====================================
    // DELETE COMMENT MODAL
    // =====================================

    const deleteModal = document.getElementById("deleteCommentModal");

    const confirmDeleteButton =
        deleteModal?.querySelector(".delete-confirm-btn");

    const cancelDeleteButton =
        deleteModal?.querySelector(".delete-cancel-btn");

    const closeDeleteButton =
        deleteModal?.querySelector(".delete-modal-close");

    let commentToDelete = null;


    function closeDeleteModal() {

        if (deleteModal) {
            deleteModal.classList.remove("active");
        }

        commentToDelete = null;
    }


    function openDeleteModal(comment) {

        if (!deleteModal) return;

        commentToDelete = comment;

        deleteModal.classList.add("active");
    }


    // =====================================
    // ALL COMMENT BUTTON ACTIONS
    // ONE DELEGATED EVENT LISTENER
    // =====================================

    document.addEventListener("click", async function (event) {

        const target = event.target;

        if (!(target instanceof Element)) return;


        // =================================
        // LOAD MORE COMMENTS
        // =================================

        const loadMoreButton = target.closest(".load-more-comments");

        if (loadMoreButton) {

            await loadMoreComments(loadMoreButton);

            return;
        }


        // =================================
        // EDIT COMMENT: OPEN EDITOR
        // =================================

        const editButton = target.closest(".comment-edit-btn");

        if (editButton) {

            const comment = editButton.closest(".discussion-comment");

            if (!comment) return;

            if (comment.querySelector(".comment-edit-area")) return;

            const paragraph = comment.querySelector(".comment-text");

            const controls = comment.querySelector(".comment-controls");

            if (!paragraph || !controls) return;

            const textarea = document.createElement("textarea");

            textarea.className = "comment-edit-area";

            textarea.maxLength = 1000;

            textarea.value = paragraph.textContent;

            const actions = document.createElement("div");

            actions.className = "comment-edit-actions";

            const saveButton = document.createElement("button");

            saveButton.type = "button";

            saveButton.className = "comment-save-btn";

            saveButton.textContent = "Save";

            const cancelButton = document.createElement("button");

            cancelButton.type = "button";

            cancelButton.className = "comment-cancel-btn";

            cancelButton.textContent = "Cancel";

            actions.append(saveButton, cancelButton);

            paragraph.style.display = "none";

            controls.style.display = "none";

            paragraph.after(textarea, actions);

            textarea.focus();

            textarea.setSelectionRange(
                textarea.value.length,
                textarea.value.length
            );

            return;
        }


        // =================================
        // CANCEL COMMENT EDIT
        // =================================

        const cancelButton = target.closest(".comment-cancel-btn");

        if (cancelButton) {

            const comment = cancelButton.closest(".discussion-comment");

            cancelEditing(comment);

            return;
        }


        // =================================
        // SAVE EDITED COMMENT
        // =================================

        const saveButton = target.closest(".comment-save-btn");

        if (saveButton) {

            if (saveButton.disabled) return;

            const comment = saveButton.closest(".discussion-comment");

            if (!comment) return;

            const section = comment.closest(".discussion-comments");

            const textarea = comment.querySelector(".comment-edit-area");

            const paragraph = comment.querySelector(".comment-text");

            if (!section || !textarea || !paragraph) return;

            const content = textarea.value.trim();

            if (!content) {

                alert("Comment cannot be empty.");

                return;
            }

            if (content.length > 1000) {

                alert("Comment cannot exceed 1000 characters.");

                return;
            }

            if (content === paragraph.textContent) {

                cancelEditing(comment);

                return;
            }

            saveButton.disabled = true;

            try {

                const formData = new FormData();

                formData.append("content", content);

                formData.append(
                    "csrfmiddlewaretoken",
                    getCsrfToken(section)
                );

                const response = await fetch(comment.dataset.editUrl, {

                    method: "POST",

                    body: formData,

                    headers: {
                        "X-Requested-With": "XMLHttpRequest"
                    }

                });

                const data = await getResponseData(response);

                paragraph.textContent = data.content;

                // Update edited timestamp.
                const time = comment.querySelector(".comment-meta small");

                if (time) {
                    time.textContent = `Edited · ${data.updated_at}`;
                }

                cancelEditing(comment);

            } catch (error) {

                alert(error.message);

                console.error("Comment editing error:", error);

            } finally {

                if (saveButton.isConnected) {
                    saveButton.disabled = false;
                }

            }

            return;
        }


        // =================================
        // DELETE COMMENT
        // =================================

        const deleteButton = target.closest(".comment-delete-btn");

        if (deleteButton) {

            const comment = deleteButton.closest(".discussion-comment");

            if (!comment || deleteButton.disabled) return;

            openDeleteModal(comment);

            return;
        }

    });


    // =====================================
    // MODAL BUTTON EVENTS
    // =====================================

    cancelDeleteButton?.addEventListener("click", closeDeleteModal);

    closeDeleteButton?.addEventListener("click", closeDeleteModal);

    deleteModal?.addEventListener("click", function (event) {

        if (event.target === deleteModal) {
            closeDeleteModal();
        }

    });

    document.addEventListener("keydown", function (event) {

        if (
            event.key === "Escape" &&
            deleteModal?.classList.contains("active")
        ) {
            closeDeleteModal();
        }

    });


    // =====================================
    // CONFIRM COMMENT DELETION
    // =====================================

    confirmDeleteButton?.addEventListener("click", async function () {

        if (!commentToDelete || confirmDeleteButton.disabled) return;

        const comment = commentToDelete;

        const section = comment.closest(".discussion-comments");

        if (!section) return;

        confirmDeleteButton.disabled = true;

        try {

            const formData = new FormData();

            formData.append(
                "csrfmiddlewaretoken",
                getCsrfToken(section)
            );

            const response = await fetch(comment.dataset.deleteUrl, {

                method: "POST",

                body: formData,

                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }

            });

            const data = await getResponseData(response);

            const commentsList = section.querySelector(".comments-list");

            const countElement = section.querySelector(".comment-count");

            comment.remove();

            if (countElement) {
                countElement.textContent = data.comment_count;
            }

            const loadButton = section.querySelector(".load-more-comments");

            if (loadButton) {

                const loadedComments =
                    commentsList.querySelectorAll(".discussion-comment").length;

                const currentOffset =
                    parseInt(loadButton.dataset.offset || "2", 10);

                // Keep the offset aligned with the number of loaded comments.
                const newOffset = Math.max(
                    2,
                    currentOffset - 1
                );

                loadButton.dataset.offset = newOffset;

                const remaining = Math.max(
                    parseInt(data.comment_count, 10) - newOffset,
                    0
                );

                if (remaining > 0) {

                    loadButton.textContent =
                        `Load more comments (${remaining} remaining)`;

                } else {

                    loadButton.remove();

                }

            }

            if (
                commentsList &&
                commentsList.querySelectorAll(".discussion-comment").length === 0
            ) {

                const emptyMessage = document.createElement("p");

                emptyMessage.className = "no-comments";

                emptyMessage.textContent =
                    "No comments yet. Start the conversation.";

                commentsList.appendChild(emptyMessage);

            }

            closeDeleteModal();

        } catch (error) {

            alert(error.message);

            console.error("Comment deletion error:", error);

        } finally {

            confirmDeleteButton.disabled = false;

        }

    });

});
