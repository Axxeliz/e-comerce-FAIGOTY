document.addEventListener('DOMContentLoaded', function() {
    const extraImagesInput = document.querySelector('input[name="extra_images"]');
    const previewContainer = document.getElementById('new-previews-container');

    if (extraImagesInput) {
        extraImagesInput.addEventListener('change', function() {
            // Limpiamos previsualizaciones anteriores si las hay
            previewContainer.innerHTML = '';

            const files = Array.from(this.files);
            
            files.forEach(file => {
                if (file.type.startsWith('image/')) {
                    const reader = new FileReader();
                    
                    reader.onload = function(e) {
                        const div = document.createElement('div');
                        div.className = 'gallery-thumbnail-container animate-fade-in';
                        div.innerHTML = `
                            <img src="${e.target.result}" class="gallery-img-preview border-success shadow-sm">
                            <span class="badge bg-success position-absolute top-0 start-0 m-1">Nuevo</span>
                        `;
                        previewContainer.appendChild(div);
                    }
                    
                    reader.readAsDataURL(file);
                }
            });
        });
    }
});