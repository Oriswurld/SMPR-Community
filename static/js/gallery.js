
document.addEventListener('DOMContentLoaded', function () {

    const filterButtons = document.querySelectorAll('.gallery-filter');
    const galleryItems = document.querySelectorAll('.gallery-item');
    const emptyMessage = document.querySelector('.gallery-empty');

    filterButtons.forEach(button => {

        button.addEventListener('click', function () {

            // Get selected category
            const selectedFilter = this.dataset.filter;

            // Remove active class from all buttons
            filterButtons.forEach(btn => {
                btn.classList.remove('active');
            });

            // Activate clicked button
            this.classList.add('active');

            let visibleCount = 0;

            // Filter gallery pictures
            galleryItems.forEach(item => {

                const category = item.dataset.category;

                if (
                    selectedFilter === 'all' ||
                    category === selectedFilter
                ) {
                    item.hidden = false;
                    visibleCount++;
                } else {
                    item.hidden = true;
                }

            });

            // Display message if category is empty
            emptyMessage.hidden = visibleCount !== 0;

        });

    });

});
