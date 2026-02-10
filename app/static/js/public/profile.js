// Previsualizar imagen de perfil al seleccionarla
function previewImage(event) {
    const reader = new FileReader();
    reader.onload = function() {
        const output = document.getElementById('preview-img');
        output.src = reader.result;
    }
    if (event.target.files[0]) {
        reader.readAsDataURL(event.target.files[0]);
    }
}

document.addEventListener('DOMContentLoaded', function() {
    // Lógica del Modal de Reseñas
    const reviewModal = document.getElementById('reviewModal');
    if (reviewModal) {
        reviewModal.addEventListener('show.bs.modal', function (event) {
            // Botón que disparó el modal
            const button = event.relatedTarget;
            
            // Extraer info de los data attributes
            const productId = button.getAttribute('data-product-id');
            const productName = button.getAttribute('data-product-name');
            const productImg = button.getAttribute('data-product-img');
            
            // Actualizar el contenido del modal
            const modalTitle = reviewModal.querySelector('#review-prod-name');
            const modalImg = reviewModal.querySelector('#review-prod-img');
            const reviewForm = reviewModal.querySelector('#reviewForm');
            
            modalTitle.textContent = productName;
            modalImg.src = productImg;
            
            // Actualizar la acción del formulario para apuntar al producto correcto
            // La ruta en Flask es /product/<id>/review
            reviewForm.action = `/product/${productId}/review`;
        });
    }
});