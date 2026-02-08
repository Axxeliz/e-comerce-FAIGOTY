document.addEventListener('DOMContentLoaded', function() {
    const mapElement = document.getElementById('admin-map');
    
    if (mapElement) {
        // Recogemos los datos del HTML (Data Attributes)
        const lat = parseFloat(mapElement.dataset.lat);
        const lng = parseFloat(mapElement.dataset.lng);
        const customerName = mapElement.dataset.name;

        // Inicializamos el mapa centrado en esas coordenadas
        const map = L.map('admin-map').setView([lat, lng], 16);

        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors'
        }).addTo(map);

        // Agregamos el marcador (NO es movible)
        const marker = L.marker([lat, lng]).addTo(map);
        
        // Popup con el nombre del cliente
        marker.bindPopup(`<b>Entregar a:</b><br>${customerName}`).openPopup();
    }
});