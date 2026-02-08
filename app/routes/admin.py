import io
import os
import secrets
from PIL import Image
from flask import Blueprint, render_template, url_for, flash, redirect, request, current_app, abort, send_file
from flask_login import login_required, current_user
from app import db
from app.models import (CustomOrder, Product, ProductImage, Order, Category, 
                        User, Coupon, StockLog, Color, Size)
from app.forms import ProductForm, CouponForm
import pandas as pd
from datetime import datetime, timedelta, date
from sqlalchemy import func
import json

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# FUNCIONES DE SEGURIDAD Y UTILIDAD

def admin_required(f):
    from functools import wraps
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated_function

def save_picture(form_picture, folder='uploads'):
    """Guarda una imagen con nombre aleatorio y redimensionada"""
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(current_app.root_path, 'static', folder, picture_fn)
    
    output_size = (800, 800) 
    i = Image.open(form_picture)
    i.thumbnail(output_size)
    i.save(picture_path)
    
    return picture_fn

def delete_picture(filename, folder='uploads'):
    """Elimina físicamente un archivo de la carpeta static"""
    if filename and filename != 'default.jpg':
        path = os.path.join(current_app.root_path, 'static', folder, filename)
        if os.path.exists(path):
            os.remove(path)

# DASHBOARD E INVENTARIO

@admin_bp.route('/')
@admin_required
def dashboard():
    recent_products = Product.query.order_by(Product.id.desc()).limit(5).all()
    orders = Order.query.order_by(Order.date_ordered.desc()).all()
    all_categories = Category.query.all()
    
    dates = []
    sales_values = []
    today = date.today()
    
    for i in range(6, -1, -1):
        target_date = today - timedelta(days=i)
        dates.append(target_date.strftime('%d/%m')) 
        day_orders = Order.query.filter(func.date(Order.date_ordered) == target_date)\
                                .filter(Order.status != 'Cancelado').all()
        daily_total = sum(order.total_price for order in day_orders)
        sales_values.append(daily_total)

    return render_template('admin/dashboard.html', 
                           products=recent_products, 
                           orders=orders, 
                           all_categories=all_categories,
                           chart_dates=json.dumps(dates),
                           chart_values=json.dumps(sales_values))

@admin_bp.route('/inventory')
@admin_required
def inventory():
    search_query = request.args.get('q', '')
    category_id = request.args.get('category_id', type=int)
    query = Product.query
    
    if search_query:
        query = query.filter(Product.name.ilike(f'%{search_query}%') | 
                             Product.description.ilike(f'%{search_query}%'))
    if category_id:
        query = query.filter_by(category_id=category_id)
        
    products = query.order_by(Product.id.desc()).all()
    all_categories = Category.query.all()
    
    return render_template('admin/inventory.html', 
                           products=products, 
                           all_categories=all_categories)

# GESTIÓN DE PRODUCTOS

@admin_bp.route("/product/new", methods=['GET', 'POST'])
@admin_required
def new_product():
    form = ProductForm()
    # Cargar opciones para los selects
    form.category.choices = [(c.id, c.name) for c in Category.query.all()]
    form.colors.choices = [(c.id, c.name) for c in Color.query.all()]
    form.sizes.choices = [(s.id, s.name) for s in Size.query.all()]

    if form.validate_on_submit():
        filename = 'default.jpg'
        if form.image.data:
            filename = save_picture(form.image.data)
        
        product = Product(
            name=form.name.data,
            description=form.description.data,
            price=form.price.data,
            stock=form.stock.data,
            model_type=form.model_type.data,
            image_file=filename,
            category_id=form.category.data
        )
        product.colors = Color.query.filter(Color.id.in_(form.colors.data)).all()
        product.sizes = Size.query.filter(Size.id.in_(form.sizes.data)).all()
        
        db.session.add(product)
        db.session.commit()

        # Guardar Galería
        extra_images = request.files.getlist('extra_images')
        for f in extra_images:
            if f and f.filename != '':
                img_filename = save_picture(f)
                new_img = ProductImage(image_file=img_filename, product=product)
                db.session.add(new_img)
        
        db.session.add(StockLog(product=product, change=form.stock.data, reason="Stock Inicial"))
        db.session.commit()
        
        flash('Producto y galería creados exitosamente.', 'success')
        return redirect(url_for('admin.inventory'))
        
    return render_template('admin/product_form.html', title='Nuevo Producto', form=form)

@admin_bp.route("/product/<int:product_id>/edit", methods=['GET', 'POST'])
@admin_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    form = ProductForm()
    
    # Cargar opciones SIEMPRE antes de validar
    form.category.choices = [(c.id, c.name) for c in Category.query.all()]
    form.colors.choices = [(c.id, c.name) for c in Color.query.all()]
    form.sizes.choices = [(s.id, s.name) for s in Size.query.all()]

    # FIX: Evitar error de validación si no se sube imagen nueva al editar
    if request.method == 'POST' and not form.image.data:
        from wtforms.validators import DataRequired
        form.image.validators = [v for v in form.image.validators if not isinstance(v, DataRequired)]

    if form.validate_on_submit():
        if form.image.data:
            delete_picture(product.image_file)
            product.image_file = save_picture(form.image.data)
        
        product.name = form.name.data
        product.description = form.description.data
        product.price = form.price.data
        product.model_type = form.model_type.data
        product.category_id = form.category.data
        
        # Actualizar Variantes
        product.colors = Color.query.filter(Color.id.in_(form.colors.data)).all()
        product.sizes = Size.query.filter(Size.id.in_(form.sizes.data)).all()
        
        if product.stock != form.stock.data:
            diff = form.stock.data - product.stock
            db.session.add(StockLog(product=product, change=diff, reason="Ajuste Manual"))
            product.stock = form.stock.data

        # Añadir fotos a la galería
        extra_images = request.files.getlist('extra_images')
        for f in extra_images:
            if f and f.filename != '':
                img_filename = save_picture(f)
                new_img = ProductImage(image_file=img_filename, product=product)
                db.session.add(new_img)
            
        db.session.commit()
        flash('Producto actualizado correctamente.', 'success')
        return redirect(url_for('admin.inventory'))
        
    elif request.method == 'GET':
        form.name.data = product.name
        form.price.data = product.price
        form.description.data = product.description
        form.stock.data = product.stock
        form.model_type.data = product.model_type
        form.category.data = product.category_id
        form.colors.data = [c.id for c in product.colors]
        form.sizes.data = [s.id for s in product.sizes]

    return render_template('admin/product_form.html', form=form, product=product, legend='Editar Producto')

@admin_bp.route('/product/<int:product_id>/delete', methods=['POST'])
@admin_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    delete_picture(product.image_file)
    for img in product.images:
        delete_picture(img.image_file)
    db.session.delete(product)
    db.session.commit()
    flash('Producto eliminado.', 'success')
    return redirect(url_for('admin.inventory'))

@admin_bp.route('/product/image/<int:image_id>/delete', methods=['POST'])
@admin_required
def delete_gallery_image(image_id):
    img = ProductImage.query.get_or_404(image_id)
    product_id = img.product_id
    delete_picture(img.image_file)
    db.session.delete(img)
    db.session.commit()
    flash('Imagen de galería eliminada.', 'info')
    return redirect(url_for('admin.edit_product', product_id=product_id))

# CATEGORÍAS

@admin_bp.route('/create_category', methods=['POST'])
@admin_required
def create_category():
    name = request.form.get('name')
    if name:
        existing = Category.query.filter_by(name=name).first()
        if not existing:
            db.session.add(Category(name=name))
            db.session.commit()
            flash(f'Categoría "{name}" creada.', 'success')
        else:
            flash('Esa categoría ya existe.', 'warning')
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/category/<int:cat_id>/edit', methods=['POST'])
@admin_required
def edit_category(cat_id):
    category = Category.query.get_or_404(cat_id)
    new_name = request.form.get('name')
    if new_name:
        category.name = new_name
        db.session.commit()
        flash(f'Categoría actualizada a "{new_name}"', 'success')
    return redirect(url_for('admin.inventory'))

@admin_bp.route('/category/<int:cat_id>/delete', methods=['POST'])
@admin_required
def delete_category(cat_id):
    category = Category.query.get_or_404(cat_id)
    if category.products:
        flash(f'No puedes eliminar "{category.name}" porque tiene productos asociados.', 'danger')
    else:
        db.session.delete(category)
        db.session.commit()
        flash('Categoría eliminada.', 'info')
    return redirect(url_for('admin.inventory'))

# PEDIDOS

@admin_bp.route('/orders')
@admin_required
def view_orders():
    # Obtenemos el filtro de la URL (ej: ?status=Pendiente)
    status_filter = request.args.get('status')
    query = Order.query
    # Si hay un filtro y no es "Todos", aplicamos el filtro
    if status_filter and status_filter != 'Todos':
        query = query.filter_by(status=status_filter)
    # Ordenamos siempre por fecha descendente (lo más nuevo arriba)
    orders = query.order_by(Order.date_ordered.desc()).all()
    # Pasamos el filtro actual a la plantilla para resaltar el botón activo
    return render_template('admin/orders.html', orders=orders, current_status=status_filter)
@admin_bp.route('/order/<int:order_id>/status/<string:new_status>')
@admin_required
def update_order_status(order_id, new_status):
    order = Order.query.get_or_404(order_id)
    allowed = ['Pendiente', 'Enviado', 'Entregado', 'Cancelado']
    if new_status in allowed:
        order.status = new_status
        db.session.commit()
        flash(f'Pedido #{order.id} actualizado a: {new_status}', 'success')
    else:
        flash('Estado no válido.', 'danger')
    return redirect(url_for('admin.view_orders'))

# CUPONES

@admin_bp.route('/coupons', methods=['GET', 'POST'])
@admin_required
def manage_coupons():
    form = CouponForm()
    if form.validate_on_submit():
        code = form.code.data.upper() 
        if not Coupon.query.filter_by(code=code).first():
            db.session.add(Coupon(code=code, discount=form.discount.data))
            db.session.commit()
            flash(f'Cupón {code} creado.', 'success')
        else:
            flash('El cupón ya existe.', 'warning')
        return redirect(url_for('admin.manage_coupons'))
    return render_template('admin/coupons.html', form=form, coupons=Coupon.query.all())

@admin_bp.route('/coupon/delete/<int:coupon_id>')
@admin_required
def delete_coupon(coupon_id):
    coupon = Coupon.query.get_or_404(coupon_id)
    db.session.delete(coupon)
    db.session.commit()
    flash('Cupón eliminado.', 'success')
    return redirect(url_for('admin.manage_coupons'))

# EXPORTACIONES

@admin_bp.route('/export/orders')
@admin_required
def export_orders():
    orders = Order.query.all()
    data = [{
        'ID': o.id, 'Fecha': o.date_ordered, 'Cliente': o.customer_name,
        'Estado': o.status, 'Total': o.total_price
    } for o in orders]
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False)
    output.seek(0)
    return send_file(output, download_name="Ventas_Faigoty.xlsx", as_attachment=True)

@admin_bp.route('/export/inventory')
@admin_required
def export_inventory():
    products = Product.query.all()
    data = []
    for p in products:
        data.append({
            'ID': p.id,
            'Nombre': p.name,
            'Categoría': p.category.name if p.category else 'N/A',
            'Precio': p.price,
            'Stock': p.stock,
            'Modelo': p.model_type or 'N/A',
            'Colores': ", ".join([c.name for c in p.colors]),
            'Tallas': ", ".join([s.name for s in p.sizes])
        })
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Inventario')
    output.seek(0)
    return send_file(output, download_name="Inventario_Faigothy_Completo.xlsx", as_attachment=True)

# PEDIDOS PERSONALIZADOS 

@admin_bp.route('/custom-orders')
@admin_required
def custom_orders():
    requests = CustomOrder.query.order_by(CustomOrder.date_requested.desc()).all()
    return render_template('admin/custom_orders.html', requests=requests)

@admin_bp.route('/custom-order/<int:req_id>/status/<string:new_status>')
@admin_required
def update_custom_status(req_id, new_status):
    req = CustomOrder.query.get_or_404(req_id)
    allowed_statuses = ['Pendiente', 'Presupuestado', 'En Proceso', 'Finalizado']
    if new_status in allowed_statuses:
        req.status = new_status
        db.session.commit()
        flash(f'Solicitud #{req.id} actualizada a {new_status}', 'success')
    else:
        flash('Estado no válido.', 'danger')
    return redirect(url_for('admin.custom_orders'))

@admin_bp.route('/custom-order/<int:req_id>/delete', methods=['POST'])
@admin_required
def delete_custom_order(req_id):
    req = CustomOrder.query.get_or_404(req_id)
    if req.reference_image:
        delete_picture(req.reference_image, folder='custom_requests')
    db.session.delete(req)
    db.session.commit()
    flash('Solicitud eliminada.', 'info')
    return redirect(url_for('admin.custom_orders'))

# INICIALIZACIÓN DE TIENDA

@admin_bp.route('/init-attributes')
@admin_required
def init_attributes():
    """Inicializa colores y tallas por defecto si las tablas están vacías"""
    colors = ['Dorado', 'Plateado', 'Rosa', 'Negro', 'Blanco', 'Rojo', 'Azul', 'Verde', 'Morado', 'Lavanda', 'Marron', 'Naranja', 'Amarillo']
    for c_name in colors:
        if not Color.query.filter_by(name=c_name).first():
            db.session.add(Color(name=c_name))
            
    sizes = ['XS', 'S', 'M', 'L', 'XL', 'XXL', '16mm', '17mm', '18mm', '19mm', '20mm', '21mm', '22mm', 'Ajustable', 'Unica']
    for s_name in sizes:
        if not Size.query.filter_by(name=s_name).first():
            db.session.add(Size(name=s_name))
            
    db.session.commit()
    flash('¡Tallas y colores inicializados correctamente!', 'success')
    return redirect(url_for('admin.dashboard'))