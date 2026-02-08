document.addEventListener('DOMContentLoaded', function() {
    
    // --- 1. CARRUSEL DE PRODUCTOS AL PASAR EL MOUSE ---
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
                    // Retraso de 2.5 segundos para no marear
                    interval = setInterval(() => {
                        img.style.opacity = '0.7'; // Efecto visual suave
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

    // --- 2. BOTÓN DE FAVORITOS (LÓGICA AJAX REAL + TOKEN CSRF) ---
    const wishlistBtns = document.querySelectorAll('.wishlist-btn');
    
    // Obtenemos el token del meta tag (Asegúrate de que base.html tenga <meta name="csrf-token" ...>)
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');

    wishlistBtns.forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.preventDefault(); 
            e.stopPropagation(); 

            const url = this.dataset.url;
            const icon = this.querySelector('i');
            const wasActive = this.classList.contains('active');

            // Optimismo: Cambiamos visualmente antes de esperar al servidor
            this.classList.toggle('active');
            
            if (!wasActive) {
                icon.classList.remove('bi-heart');
                icon.classList.add('bi-heart-fill');
            } else {
                icon.classList.remove('bi-heart-fill');
                icon.classList.add('bi-heart');
            }

            if (url) {
                fetch(url, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrfToken // <--- IMPORTANTE: Enviamos el token
                    }
                })
                .then(response => {
                    if (!response.ok) {
                        throw new Error('Error en la respuesta del servidor');
                    }
                    return response.json();
                })
                .then(data => {
                    console.log('Wishlist actualizada:', data.action);
                })
                .catch(error => {
                    console.error('Error:', error);
                    // Si hubo error, revertimos el cambio visual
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

    // 3. BOTONES AGREGAR AL CARRITO
    const addCartBtns = document.querySelectorAll('.btn-add-cart');
    addCartBtns.forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.stopPropagation();
        });
    });
});