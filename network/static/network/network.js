document.addEventListener('DOMContentLoaded', function() {
    // CSRF helper
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    // Like / Unlike handler
    document.querySelectorAll('.like-btn').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const postId = this.dataset.postId;
            const csrftoken = getCookie('csrftoken');

            fetch(`/posts/${postId}/like`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrftoken,
                    'Content-Type': 'application/json'
                }
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error('Network response was not ok');
                }
                return response.json();
            })
            .then(data => {
                // Update count
                const countSpan = document.getElementById(`like-count-${postId}`);
                if (countSpan) {
                    countSpan.textContent = data.likes_count;
                }

                // Update icon
                const icon = this.querySelector('.heart-icon');
                if (icon) {
                    if (data.liked) {
                        icon.className = 'fa-solid fa-heart text-danger heart-icon';
                        // Add temporary pulse animation class
                        icon.classList.add('heart-pulse');
                        setTimeout(() => icon.classList.remove('heart-pulse'), 300);
                    } else {
                        icon.className = 'fa-regular fa-heart text-muted heart-icon';
                    }
                }
            })
            .catch(error => console.error('Error toggling like:', error));
        });
    });

    // Edit Post handler
    document.querySelectorAll('.edit-btn').forEach(button => {
        button.addEventListener('click', function() {
            const postId = this.dataset.postId;
            const contentParagraph = document.getElementById(`post-content-${postId}`);
            const originalContent = contentParagraph.textContent.trim();

            // Check if already editing this post
            if (contentParagraph.querySelector('textarea')) return;

            // Hide the edit button
            this.style.display = 'none';

            // Create inline edit form
            const editWrapper = document.createElement('div');
            editWrapper.className = 'edit-wrapper mt-2';

            const textarea = document.createElement('textarea');
            textarea.className = 'form-control mb-2 rounded-lg';
            textarea.rows = 3;
            textarea.value = originalContent;

            const buttonContainer = document.createElement('div');
            buttonContainer.className = 'd-flex justify-content-end gap-2';

            const saveBtn = document.createElement('button');
            saveBtn.className = 'btn btn-primary btn-sm rounded-pill px-3 mr-2';
            saveBtn.innerHTML = '<i class="fa-solid fa-check mr-1"></i>Save';

            const cancelBtn = document.createElement('button');
            cancelBtn.className = 'btn btn-outline-secondary btn-sm rounded-pill px-3';
            cancelBtn.innerHTML = '<i class="fa-solid fa-xmark mr-1"></i>Cancel';

            buttonContainer.appendChild(saveBtn);
            buttonContainer.appendChild(cancelBtn);
            editWrapper.appendChild(textarea);
            editWrapper.appendChild(buttonContainer);

            // Hide original text and append edit wrapper
            contentParagraph.style.display = 'none';
            contentParagraph.parentNode.insertBefore(editWrapper, contentParagraph.nextSibling);

            // Cancel action
            cancelBtn.addEventListener('click', function() {
                editWrapper.remove();
                contentParagraph.style.display = 'block';
                button.style.display = 'inline-block';
            });

            // Save action
            saveBtn.addEventListener('click', function() {
                const newContent = textarea.value.trim();
                if (!newContent) {
                    alert('Post content cannot be empty.');
                    return;
                }

                const csrftoken = getCookie('csrftoken');

                fetch(`/posts/${postId}/edit`, {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': csrftoken,
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        content: newContent
                    })
                })
                .then(response => {
                    if (!response.ok) {
                        return response.json().then(err => { throw new Error(err.error || 'Server error') });
                    }
                    return response.json();
                })
                .then(data => {
                    contentParagraph.textContent = data.content;
                    editWrapper.remove();
                    contentParagraph.style.display = 'block';
                    button.style.display = 'inline-block';
                })
                .catch(error => {
                    console.error('Error saving post:', error);
                    alert(error.message || 'Error occurred while saving the post.');
                });
            });
        });
    });
});
