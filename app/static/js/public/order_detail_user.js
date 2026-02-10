document.addEventListener('DOMContentLoaded', function() {
    
    // --- 1. MAPA (LOGICA ROBUSTA) ---
    const mapDiv = document.getElementById('user-map');
    if (mapDiv) {
        let lat = parseFloat(mapDiv.dataset.lat);
        let lng = parseFloat(mapDiv.dataset.lng);
        
        // Coordenadas por defecto si fallan (Asunción)
        let isValid = true;
        if (isNaN(lat) || isNaN(lng) || (lat === 0 && lng === 0)) {
            lat = -25.2637;
            lng = -57.5759;
            isValid = false;
        }

        const map = L.map('user-map', { scrollWheelZoom: false }).setView([lat, lng], isValid ? 15 : 12);
        
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors'
        }).addTo(map);

        if (isValid) {
            L.marker([lat, lng]).addTo(map)
                .bindPopup("<b>Tu punto de entrega 📍</b>")
                .openPopup();
        }
    }

    // --- 2. MODAL DE RESEÑAS (PASAR DATOS) ---
    const reviewModal = document.getElementById('reviewModal');
    if (reviewModal) {
        reviewModal.addEventListener('show.bs.modal', function(event) {
            // Botón que disparó el modal
            const button = event.relatedTarget;
            
            // Extraer datos del botón
            const productId = button.getAttribute('data-product-id');
            const productName = button.getAttribute('data-product-name');
            const productImg = button.getAttribute('data-product-img');

            // Actualizar contenido del modal
            document.getElementById('reviewProductId').value = productId;
            document.getElementById('reviewProductName').textContent = productName;
            document.getElementById('reviewProductImg').src = productImg;
            
            // Resetear formulario (estrellas y texto)
            document.getElementById('reviewForm').reset();
        });
    }
});