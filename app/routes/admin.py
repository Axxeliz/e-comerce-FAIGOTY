import os
import secrets
from PIL import Image # Librería Pillow para manejar imágenes
from flask import Blueprint, render_template, url_for, flash, redirect, request, current_app, abort
from flask_login import login_required, current_user
from app import db
from app.models import Product, Order
from app.forms import ProductForm

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# --- DECORADOR DE SEGURIDAD ---
# Esta función personalizada evita que usuarios normales entren al panel
def admin_required(f):
    from functools import wraps
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            abort(403) # Error "Prohibido"
        return f(*args, **kwargs)
    return decorated_function

# --- FUNCIÓN AUXILIAR PARA IMÁGENES ---
def save_picture(form_picture):
    # 1. Generar nombre aleatorio (hex) para no repetir nombres
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_fn = random_hex + f_ext
    
    # 2. Crear la ruta completa: app/static/uploads/nombre.jpg
    picture_path = os.path.join(current_app.root_path, 'static/uploads', picture_fn)
    
    # 3. Redimensionar imagen (Opcional, para ahorrar espacio)
    output_size = (500, 500) # Máximo 500x500 px
    i = Image.open(form_picture)
    i.thumbnail(output_size)
    
    # 4. Guardar
    i.save(picture_path)
    
    return picture_fn

# --- RUTAS ---

@admin_bp.route('/')
@admin_required
def dashboard():
    # Panel principal: Muestra productos y órdenes recientes
    products = Product.query.all()
    # Traemos órdenes ordenadas por fecha (más nuevas primero)
    orders = Order.query.order_by(Order.date_ordered.desc()).all()
    return render_template('admin/dashboard.html', products=products, orders=orders)

@admin_bp.route('/product/new', methods=['GET', 'POST'])
@admin_required
def new_product():
    form = ProductForm()
    if form.validate_on_submit():
        # Manejo de la imagen
        image_file = 'default.jpg' # Imagen por defecto si no suben nada
        if form.image.data:
            image_file = save_picture(form.image.data)
            
        product = Product(
            name=form.name.data,
            price=form.price.data,
            stock=form.stock.data,
            description=form.description.data,
            image_file=image_file
        )
        db.session.add(product)
        db.session.commit()
        flash('Producto creado exitosamente.', 'success')
        return redirect(url_for('admin.dashboard'))
        
    return render_template('admin/product_form.html', title='Nuevo Producto', form=form, legend='Nuevo Producto')

@admin_bp.route('/product/<int:product_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    form = ProductForm()
    
    if form.validate_on_submit():
        product.name = form.name.data
        product.price = form.price.data
        product.stock = form.stock.data
        product.description = form.description.data
        
        # Solo actualizamos imagen si subieron una nueva
        if form.image.data:
            # (Opcional: Aquí podrías borrar la foto vieja del disco para limpiar)
            picture_file = save_picture(form.image.data)
            product.image_file = picture_file
            
        db.session.commit()
        flash('Producto actualizado.', 'success')
        return redirect(url_for('admin.dashboard'))
    
    elif request.method == 'GET':
        # Rellenar el formulario con los datos actuales
        form.name.data = product.name
        form.price.data = product.price
        form.stock.data = product.stock
        form.description.data = product.description
        
    return render_template('admin/product_form.html', title='Editar Producto', form=form, legend='Editar Producto', product=product)

@admin_bp.route('/product/<int:product_id>/delete', methods=['POST'])
@admin_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    # Aquí es ideal borrar también la imagen asociada del disco
    db.session.delete(product)
    db.session.commit()
    flash('Producto eliminado.', 'success')
    return redirect(url_for('admin.dashboard'))