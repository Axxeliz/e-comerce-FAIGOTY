document.addEventListener('DOMContentLoaded', function() {

    // ==========================================
    // 1. SISTEMA GLOBAL DE WISHLIST (FAVORITOS)
    // ==========================================
    // Aplica a: Botones de tarjetas (.wishlist-btn) y Botón flotante del detalle (.wishlist-float-btn)
    const wishlistBtns = document.querySelectorAll('.wishlist-btn, .wishlist-float-btn');
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');

    if (wishlistBtns.length > 0) {
        wishlistBtns.forEach(btn => {
            // Evitamos duplicar listeners si el script se carga dos veces
            if (btn.dataset.listenerAttached === 'true') return;
            btn.dataset.listenerAttached = 'true';

            btn.addEventListener('click', function(e) {
                e.preventDefault();
                e.stopPropagation(); // Evita entrar al producto si tocas el corazón

                const url = this.dataset.url;
                const icon = this.querySelector('i');
                const wasActive = this.classList.contains('active');

                // --- OPTIMISTIC UI (Cambio visual inmediato) ---
                this.classList.toggle('active');
                
                if (!wasActive) {
                    // ACTIVATE (Like)
                    if(icon) {
                        icon.classList.remove('bi-heart');
                        icon.classList.add('bi-heart-fill');
                    }
                    // Animación "Pop"
                    this.classList.add('animating');
                    setTimeout(() => {
                        this.classList.remove('animating');
                    }, 400); 
                } else {
                    // DEACTIVATE (Dislike)
                    if(icon) {
                        icon.classList.remove('bi-heart-fill');
                        icon.classList.add('bi-heart');
                    }
                }

                // --- PETICIÓN AL SERVIDOR ---
                if (url) {
                    fetch(url, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': csrfToken
                        }
                    })
                    .then(response => {
                        if (!response.ok) throw new Error('Error de red');
                        return response.json();
                    })
                    .then(data => {
                        console.log('Wishlist updated:', data.action);
                    })
                    .catch(error => {
                        console.error('Error wishlist:', error);
                        // Revertir cambios visuales si falla
                        this.classList.toggle('active');
                        if (wasActive) {
                            if(icon) { icon.classList.remove('bi-heart'); icon.classList.add('bi-heart-fill'); }
                        } else {
                            if(icon) { icon.classList.remove('bi-heart-fill'); icon.classList.add('bi-heart'); }
                        }
                    });
                }
            });
        });
    }

    // ==========================================
    // 2. CARRUSEL HOVER (CAMBIO DE FOTO AL PASAR MOUSE)
    // ==========================================
    const cardWrappers = document.querySelectorAll('.card-img-wrapper');
    
    if (cardWrappers.length > 0) {
        cardWrappers.forEach(wrapper => {
            const img = wrapper.querySelector('.hover-carousel');
            if (!img) return;

            const originalSrc = img.src;
            const galleryAttr = img.getAttribute('data-gallery');
            
            // Solo activar si hay imágenes en la galería
            if (galleryAttr && galleryAttr.trim().length > 0) {
                const galleryImages = galleryAttr.split(',').filter(url => url.trim() !== '');
                
                if (galleryImages.length > 0) {
                    let interval;
                    let currentIndex = 0;

                    // Al entrar el mouse: inicia el ciclo
                    wrapper.addEventListener('mouseenter', () => {
                        // Cambia la primera vez rápido, luego sigue el intervalo
                        interval = setInterval(() => {
                            img.style.opacity = '0.7'; // Efecto fade out breve
                            setTimeout(() => {
                                img.src = galleryImages[currentIndex];
                                img.style.opacity = '1'; // Fade in
                                currentIndex = (currentIndex + 1) % galleryImages.length;
                            }, 150);
                        }, 1500); // Velocidad del cambio (1.5s)
                    });

                    // Al salir el mouse: restaura la original
                    wrapper.addEventListener('mouseleave', () => {
                        clearInterval(interval);
                        img.src = originalSrc;
                        img.style.opacity = '1';
                        currentIndex = 0;
                    });
                }
            }
        });
    }
    
// ==========================================
    // 3. LÓGICA DE "COMPRAR AHORA" (QUICK BUY)
    // ==========================================
    const quickBuyBtns = document.querySelectorAll('.quick-buy-trigger');
    const quickBuyModalEl = document.getElementById('quickBuyModal');
    let quickBuyModal = null;

    if (quickBuyModalEl) {
        quickBuyModal = new bootstrap.Modal(quickBuyModalEl);
    }

    if (quickBuyBtns.length > 0) {
        quickBuyBtns.forEach(btn => {
            btn.addEventListener('click', function(e) {
                e.preventDefault();
                
                // 1. Obtener datos de la tarjeta
                const card = this.closest('.product-card');
                const rawData = card.querySelector('.product-data-json').textContent;
                const product = JSON.parse(rawData); // Parsear JSON seguro
                
                const hasColors = product.colors.length > 0;
                const hasSizes = product.sizes.length > 0;

                // 2. Si NO tiene opciones, añadir directo y redirigir
                if (!hasColors && !hasSizes) {
                    // Creamos un formulario temporal para hacer el POST y redirigir
                    const form = document.createElement('form');
                    form.method = 'POST';
                    form.action = `/add_to_cart/${product.id}`; // Ajusta tu ruta si es diferente
                    
                    const inputQty = document.createElement('input');
                    inputQty.type = 'hidden';
                    inputQty.name = 'quantity';
                    inputQty.value = '1';
                    
                    const inputNext = document.createElement('input');
                    inputNext.type = 'hidden';
                    inputNext.name = 'next'; // El backend debe leer esto para redirigir
                    inputNext.value = 'checkout'; // O 'cart'

                    form.appendChild(inputQty);
                    form.appendChild(inputNext);
                    document.body.appendChild(form);
                    form.submit();
                    return;
                }

                // 3. Si TIENE opciones, llenar y abrir Modal
                document.getElementById('qb-image').src = product.image;
                document.getElementById('qb-name').textContent = product.name;
                document.getElementById('qb-price').textContent = 'Gs. ' + new Intl.NumberFormat('es-PY').format(product.price);
                
                // Configurar acción del formulario del modal
                const formModal = document.getElementById('quickBuyForm');
                formModal.action = `/add_to_cart/${product.id}`;

                // Renderizar Colores
                const colorContainer = document.getElementById('qb-colors-container');
                const colorList = document.getElementById('qb-colors-list');
                colorList.innerHTML = ''; // Limpiar
                if (hasColors) {
                    colorContainer.classList.remove('d-none');
                    product.colors.forEach((color, index) => {
                        const html = `
                            <input type="radio" class="btn-check" name="color" id="qb_c_${index}" value="${color}" required>
                            <label class="btn btn-outline-dark btn-sm rounded-pill px-3" for="qb_c_${index}">${color}</label>
                        `;
                        colorList.insertAdjacentHTML('beforeend', html);
                    });
                } else {
                    colorContainer.classList.add('d-none');
                }

                // Renderizar Tallas
                const sizeContainer = document.getElementById('qb-sizes-container');
                const sizeList = document.getElementById('qb-sizes-list');
                sizeList.innerHTML = ''; // Limpiar
                if (hasSizes) {
                    sizeContainer.classList.remove('d-none');
                    product.sizes.forEach((size, index) => {
                        const html = `
                            <input type="radio" class="btn-check" name="size" id="qb_s_${index}" value="${size}" required>
                            <label class="btn btn-outline-dark btn-sm rounded-pill px-3" for="qb_s_${index}">${size}</label>
                        `;
                        sizeList.insertAdjacentHTML('beforeend', html);
                    });
                } else {
                    sizeContainer.classList.add('d-none');
                }

                // Mostrar Modal
                quickBuyModal.show();
            });
        });
    }
}); 