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
