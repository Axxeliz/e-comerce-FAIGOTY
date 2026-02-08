document.addEventListener('DOMContentLoaded', function() {
    
    //  1. SINCRONIZACIÓN CARRUSEL Y MINIATURAS (Para Product Detail)
    const carouselEl = document.getElementById('productCarousel');
    const thumbnails = document.querySelectorAll('.thumbnail-img');

    if (carouselEl && thumbnails.length > 0) {
        // Al cambiar el carrusel (manual o flechas), actualizar miniaturas
        carouselEl.addEventListener('slide.bs.carousel', function (event) {
            const index = event.to; // Índice al que va
            
            // Quitar clase active de todas
            thumbnails.forEach(thumb => thumb.classList.remove('active'));
            
            // Agregar active a la correcta
            if (thumbnails[index]) {
                thumbnails[index].classList.add('active');
                // Scroll automático para que la miniatura siempre esté visible
                thumbnails[index].scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
            }
        });

        // Al hacer clic en miniatura
        thumbnails.forEach(thumb => {
            thumb.addEventListener('click', function() {
                thumbnails.forEach(t => t.classList.remove('active'));
                this.classList.add('active');
            });
        });
    }

    // --- 2. DESCRIPCIÓN COLAPSABLE (Ver más / Ver menos) ---
    const descContent = document.getElementById('desc-content');
    const toggleBtn = document.getElementById('toggle-desc-btn');

    if (descContent && toggleBtn) {
        toggleBtn.addEventListener('click', function() {
            const isCollapsed = descContent.classList.contains('collapsed');
            
            if (isCollapsed) {
                // Expandir
                descContent.classList.remove('collapsed');
                toggleBtn.innerHTML = 'Ver menos <i class="bi bi-chevron-up"></i>';
            } else {
                // Colapsar
                descContent.classList.add('collapsed');
                toggleBtn.innerHTML = 'Ver descripción completa <i class="bi bi-chevron-down"></i>';
            }
        });
    }

    // --- 3. CONTROL DE CANTIDAD (+/-) ---
    const btnMinus = document.getElementById('btn-minus');
    const btnPlus = document.getElementById('btn-plus');
    const inputQty = document.getElementById('quantity');

    if (btnMinus && btnPlus && inputQty) {
        const maxStock = parseInt(inputQty.getAttribute('max'));

        btnMinus.addEventListener('click', () => {
            let val = parseInt(inputQty.value);
            if (val > 1) {
                inputQty.value = val - 1;
            }
        });

        btnPlus.addEventListener('click', () => {
            let val = parseInt(inputQty.value);
            if (val < maxStock) {
                inputQty.value = val + 1;
            }
        });
    }

    // --- 4. WISHLIST AJAX (Sincronizado) ---
    // Seleccionamos todos los botones de wishlist (Home y Detail)
    const wishlistBtns = document.querySelectorAll('.wishlist-btn, .wishlist-float-btn');
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');

    wishlistBtns.forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation(); // Evitar click en tarjeta del home

            const url = this.dataset.url;
            const icon = this.querySelector('i');
            const wasActive = this.classList.contains('active');

            // Cambio visual inmediato
            this.classList.toggle('active');
            
            // Actualizar icono
            if (!wasActive) {
                icon.classList.remove('bi-heart');
                icon.classList.add('bi-heart-fill');
            } else {
                icon.classList.remove('bi-heart-fill');
                icon.classList.add('bi-heart');
            }

            // Petición al servidor
            if (url) {
                fetch(url, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrfToken
                    }
                })
                .then(response => {
                    if (!response.ok) throw new Error('Error en servidor');
                    return response.json();
                })
                .then(data => {
                    console.log('Wishlist update:', data.action);
                })
                .catch(error => {
                    console.error(error);
                    // Revertir si falla
                    this.classList.toggle('active');
                    if (wasActive) {
                        icon.classList.remove('bi-heart');
                        icon.classList.add('bi-heart-fill');
                    } else {
                        icon.classList.remove('bi-heart-fill');
                        icon.classList.add('bi-heart');
                    }
                });
            }
        });
    });

    // --- 5. CARRUSEL HOVER DEL HOME (Mantenemos esta lógica también) ---
    const cardWrappers = document.querySelectorAll('.card-img-wrapper');
    cardWrappers.forEach(wrapper => {
        const img = wrapper.querySelector('.hover-carousel');
        if (!img) return;

        const originalSrc = img.src;
        const galleryAttr = img.getAttribute('data-gallery'); 
        
        if (galleryAttr && galleryAttr.trim().length > 0) {
            const galleryImages = galleryAttr.split(',').filter(url => url.trim() !== '');
            if (galleryImages.length > 0) {
                let interval;
                let currentIndex = 0;

                wrapper.addEventListener('mouseenter', () => {
                    interval = setInterval(() => {
                        img.style.opacity = '0.7'; 
                        setTimeout(() => {
                            img.src = galleryImages[currentIndex]; 
                            img.style.opacity = '1';
                            currentIndex = (currentIndex + 1) % galleryImages.length; 
                        }, 150);
                    }, 2500); 
                });

                wrapper.addEventListener('mouseleave', () => {
                    clearInterval(interval);
                    img.src = originalSrc; 
                    img.style.opacity = '1';
                    currentIndex = 0;
                });
            }
        }
    });
});