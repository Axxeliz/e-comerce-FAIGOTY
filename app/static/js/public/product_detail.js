document.addEventListener('DOMContentLoaded', function() {
    
    // ==========================================
    // 1. SINCRONIZACIÓN CARRUSEL PRINCIPAL
    // ==========================================
    const carouselEl = document.getElementById('productCarousel');
    const thumbnails = document.querySelectorAll('.thumbnail-img');

    if (carouselEl && thumbnails.length > 0) {
        carouselEl.addEventListener('slide.bs.carousel', function (event) {
            const index = event.to; 
            thumbnails.forEach(thumb => thumb.classList.remove('active'));
            if (thumbnails[index]) {
                thumbnails[index].classList.add('active');
                thumbnails[index].scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
            }
        });

        thumbnails.forEach(thumb => {
            thumb.addEventListener('click', function() {
                thumbnails.forEach(t => t.classList.remove('active'));
                this.classList.add('active');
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
        lightboxThumbnails = Array.from(document.querySelectorAll('.lightbox-thumb'));
        
        lightboxModalEl.addEventListener('show.bs.modal', function () {
            const activeItem = carouselEl.querySelector('.carousel-item.active');
            if (activeItem) {
                currentLightboxIndex = parseInt(activeItem.getAttribute('data-index') || 0);
                updateLightbox();
            }
        });

        const imgContainer = document.getElementById('lightboxImgContainer');
        if (imgContainer) {
            imgContainer.addEventListener('click', function(e) {
                if (e.target === imgContainer) {
                    const modalInstance = bootstrap.Modal.getInstance(lightboxModalEl);
                    if (modalInstance) modalInstance.hide();
                }
            });
        }
    }

    function updateLightbox() {
        if (!lightboxImg || lightboxThumbnails.length === 0) return;
        const targetSrc = lightboxThumbnails[currentLightboxIndex].src;
        
        lightboxImg.classList.remove('zoomed');
        lightboxImg.style.transform = 'scale(1)';
        lightboxImg.classList.add('cursor-zoom-in');
        lightboxImg.classList.remove('cursor-zoom-out');
        
        lightboxImg.src = targetSrc;

        lightboxThumbnails.forEach((thumb, idx) => {
            thumb.classList.toggle('active', idx === currentLightboxIndex);
            if (idx === currentLightboxIndex) {
                thumb.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
            }
        });
    }

    if (lightboxPrevBtn) {
        lightboxPrevBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            if (currentLightboxIndex > 0) currentLightboxIndex--;
            else currentLightboxIndex = lightboxThumbnails.length - 1;
            updateLightbox();
        });
    }

    if (lightboxNextBtn) {
        lightboxNextBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            if (currentLightboxIndex < lightboxThumbnails.length - 1) currentLightboxIndex++;
            else currentLightboxIndex = 0;
            updateLightbox();
        });
    }

    window.changeLightboxImageByIndex = function(index) {
        currentLightboxIndex = index;
        updateLightbox();
    };

    if (lightboxImg) {
        lightboxImg.addEventListener('click', function(e) {
            e.stopPropagation();
            this.classList.toggle('zoomed');
            if (this.classList.contains('zoomed')) {
                this.style.transform = 'scale(2)';
                this.classList.remove('cursor-zoom-in');
                this.classList.add('cursor-zoom-out');
            } else {
                this.style.transform = 'scale(1)';
                this.classList.remove('cursor-zoom-out');
                this.classList.add('cursor-zoom-in');
            }
        });
    }

    // ==========================================
    // 3. DESCRIPCIÓN COLAPSABLE
    // ==========================================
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

    // ==========================================
    // 4. CONTROL DE CANTIDAD
    // ==========================================
    const btnMinus = document.getElementById('btn-minus');
    const btnPlus = document.getElementById('btn-plus');
    const inputQty = document.getElementById('quantity');

    if (btnMinus && btnPlus && inputQty) {
        const maxStock = parseInt(inputQty.getAttribute('max'));
        btnMinus.addEventListener('click', () => { let val = parseInt(inputQty.value); if (val > 1) inputQty.value = val - 1; });
        btnPlus.addEventListener('click', () => { let val = parseInt(inputQty.value); if (val < maxStock) inputQty.value = val + 1; });
    }

    // ==========================================
    // 5. COPIAR ENLACE
    // ==========================================
    const copyBtn = document.getElementById('copyLinkBtn');
    const urlInput = document.getElementById('shareUrlInput');

    if (copyBtn && urlInput) {
        copyBtn.addEventListener('click', function() {
            urlInput.select(); urlInput.setSelectionRange(0, 99999);
            if (navigator.clipboard) navigator.clipboard.writeText(urlInput.value).then(() => showCopiedFeedback(copyBtn));
            else { document.execCommand('copy'); showCopiedFeedback(copyBtn); }
        });
    }

    function showCopiedFeedback(btn) {
        const originalHtml = btn.innerHTML;
        btn.innerHTML = '<i class="bi bi-check-lg"></i>';
        btn.classList.remove('btn-dark'); btn.classList.add('btn-success');
        setTimeout(() => { btn.innerHTML = originalHtml; btn.classList.remove('btn-success'); btn.classList.add('btn-dark'); }, 2000);
    }
});