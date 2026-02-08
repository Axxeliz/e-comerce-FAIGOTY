document.addEventListener('DOMContentLoaded', function() {
    const quantityInput = document.getElementById('quantity');
    const descText = document.getElementById('description-text');
    const readMoreBtn = document.getElementById('read-more-btn');

    // 1. Control de Cantidad
    window.incrementValue = function() {
        let value = parseInt(quantityInput.value, 10) || 1;
        const max = parseInt(quantityInput.getAttribute('max'), 10);
        if (value < max) quantityInput.value = value + 1;
    };

    window.decrementValue = function() {
        let value = parseInt(quantityInput.value, 10) || 1;
        if (value > 1) quantityInput.value = value - 1;
    };

    // 2. Lógica de "Ver más" en descripción
    if (readMoreBtn && descText) {
        readMoreBtn.addEventListener('click', function() {
            descText.classList.toggle('expanded');
            readMoreBtn.textContent = descText.classList.contains('expanded') ? 'Ver menos' : 'Ver más';
        });
    }
});