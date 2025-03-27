
// Button to make edit buttons available
document.addEventListener("DOMContentLoaded", function () {
    const toggleButton = document.getElementById("toggle-update-questions");
    const updateButtons = document.querySelectorAll(".update-question, .delete-question");

    toggleButton.addEventListener("click", function () {
        updateButtons.forEach(button => {
            button.classList.toggle("hidden");
        });
    });
});