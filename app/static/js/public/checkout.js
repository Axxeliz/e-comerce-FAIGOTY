// Variables globales para el mapa
let map, marker;

// 1. INICIALIZACIÓN (Se ejecuta cuando carga la página)
document.addEventListener('DOMContentLoaded', function() {
    // Solo inicializar si existe el contenedor del mapa
    if (document.getElementById('map')) {
        initMap();
    }

    // Listener para los métodos de pago
    initPaymentToggle();
});

function initMap() {
    // Coordenadas iniciales (San Lorenzo / Asunción)
    const initialLat = -25.3375;
    const initialLng = -57.5186;

    map = L.map('map').setView([initialLat, initialLng], 13);
    
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);

    // Pin Rojo Movible
    marker = L.marker([initialLat, initialLng], { draggable: true }).addTo(map);

    // Actualizar inputs de Lat/Lng cuando se mueve el marker
    marker.on('dragend', function (event) {
        updateCoords(marker.getLatLng());
    });
}

function updateCoords(latlng) {
    document.getElementById('lat_input').value = latlng.lat;
    document.getElementById('lng_input').value = latlng.lng;
}

// Función para obtener ubicación real del navegador
function getLocation() {
    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(function(position) {
            const lat = position.coords.latitude;
            const lng = position.coords.longitude;
            map.setView([lat, lng], 16);
            marker.setLatLng([lat, lng]);
            updateCoords({lat: lat, lng: lng});
        }, function(error) {
            alert("No pudimos obtener tu ubicación. Por favor, mueve el pin manualmente.");
        });
    } else {
        alert("La geolocalización no es soportada por este navegador.");
    }
}

// 2. LÓGICA DE PASOS
function goToStep(step) {
    const step1 = document.getElementById('step-1');
    const step2 = document.getElementById('step-2');
    const ind1 = document.getElementById('step-1-indicator');
    const ind2 = document.getElementById('step-2-indicator');

    if (step === 2) {
        // Validación básica
        const inputs = step1.querySelectorAll('[required]');
        let valid = true;
        inputs.forEach(i => { if(!i.value) valid = false; });
        
        if(!valid) {
            alert("Por favor completa tus datos de contacto.");
            return;
        }

        step1.style.display = 'none';
        step2.style.display = 'block';
        ind1.className = 'px-4 py-2 border-bottom border-4 text-muted';
        ind2.className = 'px-4 py-2 border-bottom border-4 border-primary fw-bold';
        window.scrollTo(0,0);
    } else {
        step2.style.display = 'none';
        step1.style.display = 'block';
        ind2.className = 'px-4 py-2 border-bottom border-4 text-muted';
        ind1.className = 'px-4 py-2 border-bottom border-4 border-primary fw-bold';
    }
}

// 3. LÓGICA DE PAGO
function initPaymentToggle() {
    document.querySelectorAll('input[name="payment_method"]').forEach(radio => {
        radio.addEventListener('change', function() {
            const sipapAlert = document.getElementById('sipap-data');
            if (sipapAlert) {
                sipapAlert.style.display = (this.value === 'Transferencia SIPAP Bancaria') ? 'block' : 'none';
            }
        });
    });
}