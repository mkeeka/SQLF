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
