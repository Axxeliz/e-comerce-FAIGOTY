document.addEventListener('DOMContentLoaded', function() {
    const fileInput = document.getElementById('reference_image');
    const previewImg = document.getElementById('image-preview');
    const uploadText = document.getElementById('upload-text');
    const uploadIcon = document.getElementById('upload-icon');

    // Escuchar cambios en el input de archivo
    fileInput.addEventListener('change', function(event) {
        const file = event.target.files[0];

        if (file) {
            // Validar que sea imagen
            if (!file.type.startsWith('image/')) {
                alert('Por favor selecciona un archivo de imagen válido.');
                this.value = ''; // Reset
                return;
            }

            // Crear URL temporal para previsualizar
            const reader = new FileReader();
            reader.onload = function(e) {
                previewImg.src = e.target.result;
                previewImg.style.display = 'block'; // Mostrar imagen
                
                // Cambiar el texto e icono
                uploadText.textContent = `Archivo seleccionado: ${file.name}`;
                uploadText.classList.add('fw-bold', 'text-success');
                uploadIcon.className = 'bi bi-check-circle-fill text-success fs-1 mb-2';
            }
            reader.readAsDataURL(file);
        } else {
            // Si cancela la selección
            previewImg.style.display = 'none';
            uploadText.textContent = 'Arrastra tu imagen aquí o haz clic para buscar';
            uploadText.classList.remove('fw-bold', 'text-success');
            uploadIcon.className = 'bi bi-cloud-arrow-up fs-1 mb-2 text-muted';
        }
    });
});