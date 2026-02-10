document.addEventListener('DOMContentLoaded', function() {
    const mapElement = document.getElementById('admin-map');
    
    if (mapElement) {
        // 1. Obtener datos y validar
        let lat = parseFloat(mapElement.dataset.lat);
        let lng = parseFloat(mapElement.dataset.lng);
        const customerName = mapElement.dataset.name || "Cliente";

        // Si no hay coordenadas válidas (ej: null, NaN, o 0,0), usar centro de Asunción/Paraguay por defecto
        const defaultLat = -25.2637;
        const defaultLng = -57.5759;
        let hasValidCoords = true;

        if (isNaN(lat) || isNaN(lng) || (lat === 0 && lng === 0)) {
            lat = defaultLat;
            lng = defaultLng;
            hasValidCoords = false;
            console.warn("Coordenadas no válidas, usando ubicación por defecto.");
        }

        // 2. Inicializar Mapa
        // Desactivamos el zoom con scroll para no molestar al bajar por la página
        const map = L.map('admin-map', {
            scrollWheelZoom: false 
        }).setView([lat, lng], hasValidCoords ? 15 : 12);

        // 3. Capa de Tiles (OpenStreetMap)
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors'
        }).addTo(map);

        // 4. Marcador
        if (hasValidCoords) {
            const marker = L.marker([lat, lng]).addTo(map);
            marker.bindPopup(`
                <div style="text-align: center;">
                    <strong style="color: #d63384;">${customerName}</strong><br>
                    Ubicación de entrega 📍
                </div>
            `).openPopup();
        } else {
            // Mensaje opcional si no hay ubicación
            L.popup()
                .setLatLng([lat, lng])
                .setContent("⚠️ Sin coordenadas GPS precisas.")
                .openOn(map);
        }
    }
});