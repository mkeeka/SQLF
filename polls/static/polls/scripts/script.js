function slideLeft(sliderId) {
    let slider = document.getElementById(sliderId);
    let cardWidth = document.querySelector('.quiz-card-slide').offsetWidth + 15; 
    let visibleCards = Math.floor(slider.offsetWidth / cardWidth);
    slider.scrollBy({ left: -visibleCards * cardWidth, behavior: 'smooth' });
}

function slideRight(sliderId) {
    let slider = document.getElementById(sliderId);
    let cardWidth = document.querySelector('.quiz-card-slide').offsetWidth + 15; 
    let visibleCards = Math.floor(slider.offsetWidth / cardWidth);
    slider.scrollBy({ left: visibleCards * cardWidth, behavior: 'smooth' });
}


// Slide left and right buttons only appear if quiz slide extends past user screen
document.addEventListener('DOMContentLoaded', function() {
    const slider = document.querySelector('.quiz-slider');
    const leftButton = document.querySelector('.slide-left');
    const rightButton = document.querySelector('.slide-right');

    function updateButtonVisibility() {
        const sliderWidth = slider.clientWidth;
        const contentWidth = slider.scrollWidth;

        if (contentWidth > sliderWidth) {
            leftButton.style.display = 'block';
            rightButton.style.display = 'block';
        } else {
            leftButton.style.display = 'none';
            rightButton.style.display = 'none';
        }
    }

    updateButtonVisibility();
});



function resizeFont(className, maxFontSize, minFontSize, maxHeight, maxWidth) {
    let elements = document.querySelectorAll(`.${className}`);

    elements.forEach(el => {
        let fontSize = maxFontSize;

        el.style.fontSize = fontSize + 'px';
        el.style.height = maxHeight + 'px';
        el.style.width = maxWidth + 'px';
        el.style.lineHeight = 'normal';
        el.style.overflow = 'hidden';
        el.style.whiteSpace = "normal"; 
        el.style.wordWrap = "break-word"; 

        while ((el.scrollHeight > maxHeight || el.scrollWidth > maxWidth) && fontSize > minFontSize) {
            fontSize -= 0.5; 
            el.style.fontSize = fontSize + 'px'; 
        }
    });
}

function resizeAllFonts() {
    resizeFont('quiz-card-slide-title', 20, 16, 55, 220);
    resizeFont('quiz-card-title', 28, 22, 80, 235); 
}

// Run the function when the page loads and when the window is resized
window.addEventListener('load', resizeAllFonts);
window.addEventListener('resize', resizeAllFonts);



// Button to reveal answers on quiz view 
function toggleAnswers(id) {
    var element = document.getElementById(id);
    if (element.style.display === "none") {
        element.style.display = "block";
    } else {
        element.style.display = "none";
    }
}


document.addEventListener("DOMContentLoaded", function() {
    if (window.MathJax) {
        MathJax.typesetPromise().then(() => {
            console.log("MathJax rendering completed.");
        }).catch((err) => console.error("MathJax error:", err));
    } else {
        console.error("MathJax is not loaded yet!");
    }
});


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

