const searchInput = document.querySelector("#courseSearch");
const filterButtons = document.querySelectorAll(".filter-button");
const courseCards = document.querySelectorAll(".course-card");
const emptyState = document.querySelector("#emptyState");

let activeFilter = "All";

function updateCourses() {
    const query = searchInput.value.trim().toLowerCase();
    let visibleCount = 0;

    courseCards.forEach((card) => {
        const matchesFilter = activeFilter === "All" || card.dataset.category === activeFilter;
        const matchesSearch = card.dataset.search.toLowerCase().includes(query);
        const isVisible = matchesFilter && matchesSearch;

        card.hidden = !isVisible;
        if (isVisible) {
            visibleCount += 1;
        }
    });

    emptyState.hidden = visibleCount > 0;
}

filterButtons.forEach((button) => {
    button.addEventListener("click", () => {
        activeFilter = button.dataset.filter;
        filterButtons.forEach((item) => item.classList.toggle("active", item === button));
        updateCourses();
    });
});

searchInput.addEventListener("input", updateCourses);
