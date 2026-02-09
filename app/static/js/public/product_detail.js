document.addEventListener('DOMContentLoaded', function() {
    
    // ==========================================
    // 1. SINCRONIZACIÓN CARRUSEL PRINCIPAL
    // ==========================================
    const carouselEl = document.getElementById('productCarousel');
    const thumbnails = document.querySelectorAll('.thumbnail-img');

    if (carouselEl && thumbnails.length > 0) {
        // Al cambiar el slide del carrusel, actualizamos la miniatura activa
        carouselEl.addEventListener('slide.bs.carousel', function (event) {
            const index = event.to; 
            
            // Quitar clase active de todas
            thumbnails.forEach(thumb => thumb.classList.remove('active'));
            
            // Agregar active a la correcta y hacer scroll
            if (thumbnails[index]) {
                thumbnails[index].classList.add('active');
                thumbnails[index].scrollIntoView({ 
                    behavior: 'smooth', 
                    block: 'nearest', 
                    inline: 'center' 
                });
            }
        });

        // Al hacer clic en una miniatura, mover el carrusel
        thumbnails.forEach(thumb => {
            thumb.addEventListener('click', function() {
                thumbnails.forEach(t => t.classList.remove('active'));
                this.classList.add('active');
                // Bootstrap maneja el cambio de slide via data-bs-target, 
                // aquí solo reforzamos el estilo visual inmediato.
            });
        });
    }

    // ==========================================
    // 2. LIGHTBOX (VISOR DE FOTOS PREMIUM)
    // ==========================================
    const lightboxModalEl = document.getElementById('lightboxModal');
    const lightboxImg = document.getElementById('lightboxImage');
    const lightboxPrevBtn = document.getElementById('lightboxPrev');
    const lightboxNextBtn = document.getElementById('lightboxNext');
    
    let currentLightboxIndex = 0;
    let lightboxThumbnails = [];

    if (lightboxModalEl && carouselEl) {
        // Obtenemos todas las miniaturas dentro del lightbox
        lightboxThumbnails = Array.from(document.querySelectorAll('.lightbox-thumb'));
        
        // Evento al abrir el modal
        lightboxModalEl.addEventListener('show.bs.modal', function () {
            // Detectar índice activo del carrusel principal para empezar ahí
            const activeItem = carouselEl.querySelector('.carousel-item.active');
            if (activeItem) {
                // Obtenemos el índice del data-index que pusimos en el HTML
                currentLightboxIndex = parseInt(activeItem.getAttribute('data-index') || 0);
                updateLightbox();
            }
        });

        // Cerrar al hacer clic en el fondo negro (pero no en la imagen)
        const imgContainer = document.getElementById('lightboxImgContainer');
        if (imgContainer) {
            imgContainer.addEventListener('click', function(e) {
                if (e.target === imgContainer) {
                    // Instancia de Bootstrap para cerrar
                    const modalInstance = bootstrap.Modal.getInstance(lightboxModalEl);
                    if (modalInstance) modalInstance.hide();
                }
            });
        }
    }

    // Función interna para actualizar la imagen grande y las miniaturas activas
    function updateLightbox() {
        if (!lightboxImg || lightboxThumbnails.length === 0) return;
        
        // Obtener src de la miniatura correspondiente
        const targetSrc = lightboxThumbnails[currentLightboxIndex].src;
        
        // Resetear Zoom al cambiar de foto
        lightboxImg.classList.remove('zoomed');
        lightboxImg.style.transform = 'scale(1)';
        lightboxImg.classList.add('cursor-zoom-in');
        lightboxImg.classList.remove('cursor-zoom-out');
        
        // Cambiar imagen
        lightboxImg.src = targetSrc;

        // Actualizar borde activo en miniaturas del lightbox
        lightboxThumbnails.forEach((thumb, idx) => {
            thumb.classList.toggle('active', idx === currentLightboxIndex);
            if (idx === currentLightboxIndex) {
                thumb.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
            }
        });
    }

    // Botón Anterior
    if (lightboxPrevBtn) {
        lightboxPrevBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            if (currentLightboxIndex > 0) {
                currentLightboxIndex--;
            } else {
                currentLightboxIndex = lightboxThumbnails.length - 1; // Loop al final
            }
            updateLightbox();
        });
    }

    // Botón Siguiente
    if (lightboxNextBtn) {
        lightboxNextBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            if (currentLightboxIndex < lightboxThumbnails.length - 1) {
                currentLightboxIndex++;
            } else {
                currentLightboxIndex = 0; // Loop al inicio
            }
            updateLightbox();
        });
    }

    // Exponer función global para que el onclick del HTML funcione
    window.changeLightboxImageByIndex = function(index) {
        currentLightboxIndex = index;
        updateLightbox();
    };

    // Zoom Toggle (Clic en la imagen grande)
    if (lightboxImg) {
        lightboxImg.addEventListener('click', function(e) {
            e.stopPropagation(); // Evitar que se cierre el modal
            
            this.classList.toggle('zoomed');
            
            if (this.classList.contains('zoomed')) {
                // Aplicar Zoom
                this.style.transform = 'scale(2)';
                this.classList.remove('cursor-zoom-in');
                this.classList.add('cursor-zoom-out');
            } else {
                // Quitar Zoom
                this.style.transform = 'scale(1)';
                this.classList.remove('cursor-zoom-out');
                this.classList.add('cursor-zoom-in');
            }
        });
    }

    // 3. DESCRIPCIÓN COLAPSABLE
    const descContent = document.getElementById('desc-content');
    const toggleBtn = document.getElementById('toggle-desc-btn');

    if (descContent && toggleBtn) {
        toggleBtn.addEventListener('click', function() {
            const isCollapsed = descContent.classList.contains('collapsed');
            
            if (isCollapsed) {
                descContent.classList.remove('collapsed');
                toggleBtn.innerHTML = 'Ver menos <i class="bi bi-chevron-up"></i>';
            } else {
                descContent.classList.add('collapsed');
                toggleBtn.innerHTML = 'Ver más <i class="bi bi-chevron-down"></i>';
            }
        });
    }

    // 4. CONTROL DE CANTIDAD (+ / -)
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

    // 5. WISHLIST AJAX (Con Animación)
    const wishlistBtns = document.querySelectorAll('.wishlist-btn, .wishlist-float-btn');
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');

    wishlistBtns.forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();

            const url = this.dataset.url;
            const icon = this.querySelector('i');
            const wasActive = this.classList.contains('active');

            // Cambio visual inmediato (Optimistic UI)
            this.classList.toggle('active');
            
            if (!wasActive) {
                // Activar
                icon.classList.remove('bi-heart');
                icon.classList.add('bi-heart-fill');
                
                // Agregar clase de animación
                this.classList.add('animating');
                setTimeout(() => {
                    this.classList.remove('animating');
                }, 400); // Duración de la animación en CSS
            } else {
                // Desactivar
                icon.classList.remove('bi-heart-fill');
                icon.classList.add('bi-heart');
            }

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
                    console.log('Wishlist updated:', data.action);
                })
                .catch(error => {
                    console.error(error);
                    // Revertir cambio si hay error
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

    // 6. COPIAR ENLACE AL PORTAPAPELES
    const copyBtn = document.getElementById('copyLinkBtn');
    const urlInput = document.getElementById('shareUrlInput');

    if (copyBtn && urlInput) {
        copyBtn.addEventListener('click', function() {
            // Seleccionar texto (soporte móvil)
            urlInput.select();
            urlInput.setSelectionRange(0, 99999);

            // Intentar API moderna, fallback a execCommand
            if (navigator.clipboard) {
                navigator.clipboard.writeText(urlInput.value)
                    .then(() => showCopiedFeedback(copyBtn))
                    .catch(err => console.error('Error al copiar: ', err));
            } else {
                document.execCommand('copy');
                showCopiedFeedback(copyBtn);
            }
        });
    }

    function showCopiedFeedback(btn) {
        const originalHtml = btn.innerHTML;
        
        // Cambiar icono a check verde
        btn.innerHTML = '<i class="bi bi-check-lg"></i>';
        btn.classList.remove('btn-dark');
        btn.classList.add('btn-success');

        // Restaurar después de 2 seg
        setTimeout(() => {
            btn.innerHTML = originalHtml;
            btn.classList.remove('btn-success');
            btn.classList.add('btn-dark');
        }, 2000);
    }

    // ==========================================
    // 7. HOVER CARRUSEL (Productos Relacionados)
    // ==========================================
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
                    // Cambiar imagen cada 1.5s
                    interval = setInterval(() => {
                        img.style.opacity = '0.7'; // Efecto fade out
                        setTimeout(() => {
                            img.src = galleryImages[currentIndex];
                            img.style.opacity = '1'; // Fade in
                            currentIndex = (currentIndex + 1) % galleryImages.length;
                        }, 150);
                    }, 1500);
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