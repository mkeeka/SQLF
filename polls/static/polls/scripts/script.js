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
    resizeFont('quiz-card-title', 28, 22, 80, 245); 
}

// Run the function when the page loads and when the window is resized
window.addEventListener('load', resizeAllFonts);
window.addEventListener('resize', resizeAllFonts);
