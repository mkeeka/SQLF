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


function resizeFont() {         // resize for quiz-card-slide-title
    var elements = document.getElementsByClassName('quiz-card-slide-title'); 

    for (let i = 0; i < elements.length; i++) {
        let el = elements[i];
        let fontSize = 20; 

        el.style.fontSize = fontSize + 'px'; 
        el.style.height = '55px'; 
        el.style.lineHeight = 'normal'; 
        el.style.overflow = 'hidden'; 

        // Reset any previous changes to prevent residual styling
        el.style.whiteSpace = "normal"; 
        el.style.wordWrap = "break-word"; 

        while ((el.scrollHeight > 55 || el.scrollWidth > 220) && fontSize > 16) {
            fontSize -= 0.5; 
            el.style.fontSize = fontSize + 'px'; 
        }
    }
}

// Run the function when the page loads and when the window is resized
window.addEventListener('load', resizeFont);
window.addEventListener('resize', resizeFont);
