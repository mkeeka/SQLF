function slideLeft() {
    let slider = document.querySelector('.quiz-slider');
    let cardWidth = document.querySelector('.quiz-card-slide').offsetWidth + 15; 
    let visibleCards = Math.floor(slider.offsetWidth / cardWidth);
    slider.scrollBy({ left: -visibleCards * cardWidth, behavior: 'smooth' });
}

function slideRight() {
    let slider = document.querySelector('.quiz-slider');
    let cardWidth = document.querySelector('.quiz-card-slide').offsetWidth + 15; 
    let visibleCards = Math.floor(slider.offsetWidth / cardWidth);
    slider.scrollBy({ left: visibleCards * cardWidth, behavior: 'smooth' });
}


function resizeFont() {
    var elements = document.getElementsByClassName('quiz-card-slide-title'); // Select all quiz titles

    for (let i = 0; i < elements.length; i++) {
        let el = elements[i];
        let fontSize = 20; // Default font size

        el.style.fontSize = fontSize + 'px'; // Set the font size to the default (20px)
        el.style.height = '55px'; // Set the fixed height
        el.style.lineHeight = 'normal'; // Allow text to wrap
        el.style.overflow = 'hidden'; // Hide overflow

        // Reset any previous changes to prevent residual styling
        el.style.whiteSpace = "normal"; 
        el.style.wordWrap = "break-word"; 

        // Check if the text overflows vertically or horizontally (height or width)
        while ((el.scrollHeight > 55 || el.scrollWidth > 220) && fontSize > 16) {
            fontSize -= 0.5; // Decrease the font size by 1px
            el.style.fontSize = fontSize + 'px'; // Apply the updated font size
        }
    }
}

// Run the function when the page loads and when the window is resized
window.addEventListener('load', resizeFont);
window.addEventListener('resize', resizeFont);
