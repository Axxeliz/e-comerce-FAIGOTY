import io
import os
import secrets
from PIL import Image
from flask import Blueprint, render_template, url_for, flash, redirect, request, current_app, abort, send_file
from flask_login import login_required, current_user
from app import db
from app.models import CustomOrder, Product, Order, Category, User, Coupon, StockLog
from app.forms import ProductForm, CouponForm
import pandas as pd
from datetime import datetime, timedelta, date
from sqlalchemy import func
import json

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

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

# FUNCIÓN AUXILIAR PARA IMÁGENES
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

# RUTAS
@admin_bp.route('/')
@admin_required
def dashboard():
    # 1. Datos generales
    products = Product.query.all()
    orders = Order.query.order_by(Order.date_ordered.desc()).all()
    all_categories = Category.query.all()
    
    # 2. CÁLCULO PARA EL GRÁFICO
    dates = []
    sales_values = []
    
    today = date.today()
    
    for i in range(6, -1, -1):
        target_date = today - timedelta(days=i)
        dates.append(target_date.strftime('%d/%m')) 

        # Traemos las órdenes de ese día.
        day_orders = Order.query.filter(func.date(Order.date_ordered) == target_date)\
                                .filter(Order.status != 'Cancelado').all()
        
        # Sumamos usando Python
        daily_total = sum(order.total_price for order in day_orders)
        
        sales_values.append(daily_total)

    return render_template('admin/dashboard.html', 
                           products=products, 
                           orders=orders, 
                           all_categories=all_categories,
                           chart_dates=json.dumps(dates),
                           chart_values=json.dumps(sales_values))

@admin_bp.route('/product/new', methods=['GET', 'POST'])
@admin_required
def new_product():
    form = ProductForm()
    # Obtenemos todas las categorías y creamos pares (id, nombre)
    form.category.choices = [(c.id, c.name) for c in Category.query.all()]

    if form.validate_on_submit():
        image_file = 'default.jpg' # Imagen por defecto si no suben nada
        if form.image.data:
            image_file = save_picture(form.image.data)
            
        product = Product(
            name=form.name.data,
            price=form.price.data,
            stock=form.stock.data,
            description=form.description.data,
            image_file=image_file,
            category_id=form.category.data 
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
    
    form.category.choices = [(c.id, c.name) for c in Category.query.all()]
    
    # 1. GUARDAMOS EL STOCK ANTES DEL CAMBIO
    old_stock = product.stock 
    
    if form.validate_on_submit():
        product.name = form.name.data
        product.price = form.price.data
        product.stock = form.stock.data 
        product.description = form.description.data
        product.category_id = form.category.data 
        
        if form.image.data:
            picture_file = save_picture(form.image.data)
            product.image_file = picture_file
        
        # 2. DETECTAR CAMBIO DE STOCK Y GUARDAR LOG
        if product.stock != old_stock:
            diff = product.stock - old_stock 
            log = StockLog(
                product=product,
                change=diff,
                reason="Ajuste Manual Admin"
            )
            db.session.add(log)

        db.session.commit()
        flash('Producto actualizado.', 'success')
        return redirect(url_for('admin.dashboard'))
    
    elif request.method == 'GET':
        form.name.data = product.name
        form.price.data = product.price
        form.stock.data = product.stock
        form.description.data = product.description
        form.category.data = product.category_id
        
    # Pasa 'product' a la plantilla para mostrar los logs
    return render_template('admin/product_form.html', 
                           title='Editar Producto', 
                           form=form, 
                           legend='Editar Producto', 
                           product=product)
@admin_bp.route('/product/<int:product_id>/delete', methods=['POST'])
@admin_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    # Nota: Aquí sería ideal borrar también la imagen asociada del disco usando os.remove()
    db.session.delete(product)
    db.session.commit()
    flash('Producto eliminado.', 'success')
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/create_category', methods=['POST'])
@admin_required
def create_category():
    name = request.form.get('name')
    if name:
        existing = Category.query.filter_by(name=name).first()
        if not existing:
            cat = Category(name=name)
            db.session.add(cat)
            db.session.commit()
            flash(f'Categoría "{name}" creada.', 'success')
        else:
            flash('Esa categoría ya existe.', 'warning')
    return redirect(url_for('admin.dashboard'))

# GESTIÓN DE PEDIDOS
@admin_bp.route('/orders')
@login_required
def view_orders():
    if not current_user.is_admin:
        flash('Acceso denegado.', 'danger')
        return redirect(url_for('public.home'))
    
    # Traemos todos los pedidos ordenados por fecha (más nuevo primero)
    orders = Order.query.order_by(Order.date_ordered.desc()).all()
    return render_template('admin/orders.html', orders=orders)

# Ruta para actualizar el estado de una orden
@admin_bp.route('/order/<int:order_id>/status/<string:new_status>')
@login_required
def update_order_status(order_id, new_status):
    if not current_user.is_admin:
        abort(403)
        
    order = Order.query.get_or_404(order_id)
    
    # Validamos que el estado sea uno de los permitidos
    allowed_status = ['Pendiente', 'Enviado', 'Entregado', 'Cancelado']
    
    if new_status in allowed_status:
        order.status = new_status
        db.session.commit()
        flash(f'Pedido #{order.id} actualizado a: {new_status}', 'success')
    else:
        flash('Estado no válido.', 'danger')
        
    return redirect(url_for('admin.view_orders'))

# GESTIÓN DE CUPONES

@admin_bp.route('/coupons', methods=['GET', 'POST'])
@admin_required
def manage_coupons():
    form = CouponForm()
    # Crear nuevo cupón
    if form.validate_on_submit():
        # Convertimos a mayúsculas para evitar problemas (hola vs HOLA)
        code = form.code.data.upper() 
        existing = Coupon.query.filter_by(code=code).first()
        
        if existing:
            flash(f'El cupón {code} ya existe.', 'warning')
        else:
            coupon = Coupon(code=code, discount=form.discount.data)
            db.session.add(coupon)
            db.session.commit()
            flash(f'Cupón {code} creado con {form.discount.data}% de descuento.', 'success')
        return redirect(url_for('admin.manage_coupons'))

    coupons = Coupon.query.all()
    return render_template('admin/coupons.html', form=form, coupons=coupons)

@admin_bp.route('/coupon/delete/<int:coupon_id>')
@admin_required
def delete_coupon(coupon_id):
    coupon = Coupon.query.get_or_404(coupon_id)
    db.session.delete(coupon)
    db.session.commit()
    flash('Cupón eliminado.', 'success')
    return redirect(url_for('admin.manage_coupons'))

@admin_bp.route('/export/orders')
@admin_required
def export_orders():
    # 1. Obtener todas las órdenes
    orders = Order.query.order_by(Order.date_ordered.desc()).all()
    # 2. Convertir los datos a una lista de diccionarios
    data = []
    for order in orders:
        # Calculamos el subtotal real (Total + Descuento)
        discount = order.discount_amount or 0
        total = order.total_price
        
        data.append({
            'ID Orden': order.id,
            'Fecha': order.date_ordered.strftime('%Y-%m-%d %H:%M'),
            'Cliente': order.user.name,
            'Email': order.user.email,
            'Estado': order.status,
            'Cupón Usado': order.coupon_code or 'N/A',
            'Descuento ($)': discount,
            'Total Cobrado ($)': total,
            'Items': len(order.items) # Cantidad de productos distintos
        })
    
    # 3. Crear un DataFrame de Pandas (Es como una tabla en memoria)
    df = pd.DataFrame(data)
    # 4. Guardar en un archivo en memoria (Buffer) para no llenar el disco duro
    output = io.BytesIO()
    # Escribimos el Excel usando el motor 'openpyxl'
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Ventas')
        
    output.seek(0) 
    
    # 5. Enviar el archivo al navegador
    return send_file(output, 
                     download_name="Reporte_Ventas_Faigoty.xlsx", 
                     as_attachment=True, 
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# RUTA PARA VER SOLICITUDES PERSONALIZADAS
@admin_bp.route('/custom-orders')
@login_required
def custom_orders():
    if not current_user.is_admin:
        abort(403)
    
    # Traemos todas las solicitudes personalizadas
    requests = CustomOrder.query.order_by(CustomOrder.date_requested.desc()).all()
    return render_template('admin/custom_orders.html', requests=requests)