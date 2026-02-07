from flask import Blueprint, current_app, render_template, request, session, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from app.models import CustomOrder, Product, Order, OrderItem, Review, Coupon, StockLog, Category 
from app import db, mail
from app.forms import UpdateAccountForm, ReviewForm
from PIL import Image
import secrets
import os
import unicodedata
from sqlalchemy.sql.expression import func
from flask_mail import Message
from sqlalchemy import desc
from werkzeug.utils import secure_filename

public_bp = Blueprint('public', __name__)

# UTILS
def normalize_text(text):
    if not text:
        return ""
    return ''.join(c for c in unicodedata.normalize('NFD', text)
                   if unicodedata.category(c) != 'Mn').lower()

def save_profile_picture(form_picture):
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(current_app.root_path, 'static/profile_pics', picture_fn)

    output_size = (150, 150)
    i = Image.open(form_picture)
    i.thumbnail(output_size)
    i.save(picture_path)
    return picture_fn

# RUTAS DE USUARIO 
@public_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = UpdateAccountForm()
    
    if form.validate_on_submit():
        if form.picture.data:
            picture_file = save_profile_picture(form.picture.data)
            current_user.image_file = picture_file
        
        current_user.name = form.name.data
        current_user.phone = form.phone.data
        current_user.email = form.email.data
        
        db.session.commit()
        flash('¡Tu cuenta ha sido actualizada!', 'success')
        return redirect(url_for('public.profile'))
    
    elif request.method == 'GET':
        form.name.data = current_user.name
        form.phone.data = current_user.phone
        form.email.data = current_user.email 
        
    my_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.date_ordered.desc()).all()
    image_file = url_for('static', filename='profile_pics/' + current_user.image_file)
    
    return render_template('public/profile.html', title='Mi Perfil', image_file=image_file, form=form, orders=my_orders)

# HOME, CATÁLOGO Y BÚSQUEDA (MODIFICADO)

@public_bp.route('/')
def home():
    # 1. SI ES UNA BÚSQUEDA ESPECÍFICA (Barra de búsqueda)
    search_query = request.args.get('q')
    if search_query:
        session['last_search'] = search_query # Guardamos para recomendaciones futuras
        
        # Lógica de búsqueda
        all_products = Product.query.all()
        clean_search = normalize_text(search_query)
        products = [
            p for p in all_products 
            if clean_search in normalize_text(p.name) or clean_search in normalize_text(p.description)
        ]
        # Renderizamos plantilla de resultados
        return render_template('public/search_results.html', products=products, query=search_query)

    # 2. SI ES UNA VISTA DE CATEGORÍA (Botón "Ver más")
    category_id = request.args.get('category_id')
    if category_id:
        page = request.args.get('page', 1, type=int)
        per_page = 12 # Paginación para vistas de categoría
        
        query = Product.query.filter_by(category_id=category_id)
        
        # Ordenamiento opcional dentro de la categoría
        sort_option = request.args.get('sort', 'newest')
        if sort_option == 'price_asc':
            query = query.order_by(Product.price.asc())       
        elif sort_option == 'price_desc':
            query = query.order_by(Product.price.desc())     
        else:
            query = query.order_by(Product.id.desc())
            
        products_pagination = query.paginate(page=page, per_page=per_page)
        category = Category.query.get(category_id)
        
        return render_template('public/category_view.html', 
                               products=products_pagination.items, 
                               pagination=products_pagination,
                               category=category,
                               sort_option=sort_option)

    # 3. VISTA HOME PRINCIPAL
    
    # A. Novedades (Últimos 4 agregados)
    new_arrivals = Product.query.order_by(desc(Product.id)).limit(4).all()
    
    # B. Recomendados (Basado en historial de sesión)
    recommended = []
    last_search = session.get('last_search')
    if last_search:
        all_prods = Product.query.all()
        clean_search = normalize_text(last_search)
        # Buscamos coincidencias y limitamos a 4
        recommended = [p for p in all_prods if clean_search in normalize_text(p.name)][:4]
    
    # C. Bloques por Categoría (4 productos por cada una)
    categories = Category.query.all()
    category_blocks = []
    
    for cat in categories:
        prods = Product.query.filter_by(category_id=cat.id).limit(4).all()
        if prods: # Solo mostramos categorías que tengan productos
            category_blocks.append({
                'category': cat,
                'products': prods
            })

    return render_template('public/home.html', 
                           new_arrivals=new_arrivals, 
                           recommended=recommended, 
                           category_blocks=category_blocks,
                           last_search=last_search)

# DETALLE PRODUCTO 
@public_bp.route('/product/<int:product_id>', methods=['GET', 'POST'])
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    form = ReviewForm()

    if form.validate_on_submit():
        if not current_user.is_authenticated:
            flash('Debes iniciar sesión para opinar.', 'warning')
            return redirect(url_for('auth.login'))

        review = Review(
            rating=int(form.rating.data),
            content=form.content.data,
            product=product,
            author=current_user
        )
        db.session.add(review)
        db.session.commit()
        flash('¡Gracias por tu opinión!', 'success')
        return redirect(url_for('public.product_detail', product_id=product.id))

    related_products = Product.query.filter_by(category_id=product.category_id)\
        .filter(Product.id != product.id)\
        .order_by(func.random())\
        .limit(4).all()

    return render_template('public/product_detail.html', product=product, form=form, related=related_products)

# FAVORITOS 

@public_bp.route('/wishlist')
@login_required
def wishlist():
    return render_template('public/wishlist.html')

@public_bp.route('/favorite/<int:product_id>')
@login_required
def toggle_favorite(product_id):
    product = Product.query.get_or_404(product_id)
    
    if product in current_user.favorites:
        current_user.favorites.remove(product)
        flash(f'Quitaste "{product.name}" de favoritos.', 'info')
    else:
        current_user.favorites.append(product)
        flash(f'Agregaste "{product.name}" a tus favoritos ❤️', 'success')
        
    db.session.commit()
    return redirect(request.referrer or url_for('public.home'))

# CARRITO Y CUPONES 

@public_bp.route('/apply_coupon', methods=['POST'])
def apply_coupon():
    code = request.form.get('code')
    if not code:
        flash('Por favor ingresa un código.', 'warning')
        return redirect(url_for('public.view_cart'))
    
    # Buscamos el cupón
    coupon = Coupon.query.filter_by(code=code.upper()).first()
    
    if coupon and coupon.active:
        session['coupon_code'] = coupon.code
        session['coupon_discount'] = coupon.discount
        flash(f'¡Cupón {coupon.code} aplicado! ({coupon.discount}%)', 'success')
    else:
        session.pop('coupon_code', None)
        session.pop('coupon_discount', None)
        flash('Cupón inválido o expirado.', 'danger')
        
    return redirect(url_for('public.view_cart'))

@public_bp.route('/cart')
def view_cart():
    cart_session = session.get('cart', {}) 
    cart_items = []
    total_price = 0
    
    for product_id, quantity in cart_session.items():
        product = Product.query.get(product_id)
        if product:
            subtotal = product.price * quantity
            total_price += subtotal
            cart_items.append({
                'product': product, 
                'quantity': quantity, 
                'subtotal': subtotal
            })
            
    # Cálculo de Descuento
    discount_amount = 0
    if 'coupon_discount' in session:
        discount_percent = session['coupon_discount']
        discount_amount = total_price * (discount_percent / 100)
    
    final_total = total_price - discount_amount
            
    return render_template('public/cart.html', 
                           cart_items=cart_items, 
                           total=total_price,
                           discount=round(discount_amount, 2),
                           final_total=round(final_total, 2))

@public_bp.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    quantity = int(request.form.get('quantity', 1))

    if 'cart' not in session:
        session['cart'] = {}
    
    cart = session['cart']
    p_id_str = str(product_id)
    
    current_in_cart = cart.get(p_id_str, 0)
    total_desired = current_in_cart + quantity

    if total_desired > product.stock:
        available_space = product.stock - current_in_cart
        if available_space > 0:
            flash(f'Solo quedan {available_space} disponibles.', 'warning')
        else:
            flash(f'¡Ya tienes todo el stock en tu carrito!', 'danger')
        return redirect(request.referrer or url_for('public.product_detail', product_id=product_id))

    if p_id_str in cart:
        cart[p_id_str] += quantity
    else:
        cart[p_id_str] = quantity
    
    session.modified = True
    flash(f'Agregado: {product.name} ({quantity} un.)', 'success')
    return redirect(request.referrer or url_for('public.home'))

@public_bp.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    cart = session.get('cart', {})
    p_id_str = str(product_id)
    
    if p_id_str in cart:
        cart.pop(p_id_str)
        session.modified = True
        flash('Producto eliminado del carrito.', 'info')
        
    return redirect(url_for('public.view_cart'))

# CHECKOUT COMPLETO (STOCK LOGS + EMAIL)
@public_bp.route('/checkout', methods=['GET', 'POST'])
def checkout():
    cart_session = session.get('cart', {})
    if not cart_session:
        flash('Tu carrito está vacío.', 'warning')
        return redirect(url_for('public.home'))

    # 1. PREPARAR DATOS PARA EL RESUMEN (Tanto para GET como para POST)
    cart_products = []
    total_raw = 0
    for p_id, q in cart_session.items():
        p = Product.query.get(p_id)
        if p:
            subtotal = p.price * q
            total_raw += subtotal
            cart_products.append({'product': p, 'qty': q, 'subtotal': subtotal})

    # Calcular Descuento
    discount = 0
    if 'coupon_discount' in session:
        discount = round(total_raw * (session['coupon_discount'] / 100), 2)
    
    final_total = round(total_raw - discount, 2)

    # 2. PROCESAR LA COMPRA (POST)
    if request.method == 'POST':
        # Capturamos datos del formulario
        name = request.form.get('customer_name')
        email = request.form.get('customer_email')
        phone = request.form.get('customer_phone')
        notes = request.form.get('shipping_notes')
        payment = request.form.get('payment_method')
        
        # Datos del Mapa
        lat = request.form.get('latitude')
        lng = request.form.get('longitude')
        address = request.form.get('shipping_address', 'Marcado en el mapa')

        try:
            # Creamos la Orden
            new_order = Order(
                customer_name=name,
                customer_email=email,
                customer_phone=phone,
                shipping_address=address,
                shipping_notes=notes,
                latitude=float(lat) if lat else None,
                longitude=float(lng) if lng else None,
                payment_method=payment,
                discount_amount=discount,
                coupon_code=session.get('coupon_code'),
                status='Pendiente'
            )

            # Si el usuario está logueado, vinculamos la orden a su cuenta
            if current_user.is_authenticated:
                new_order.user_id = current_user.id

            db.session.add(new_order)
            db.session.commit() # Guardamos para tener el ID de la orden

            # Procesar cada producto del carrito
            for item in cart_products:
                p = item['product']
                qty = item['qty']

                if p.stock < qty:
                    raise Exception(f"Lo sentimos, no hay stock suficiente de {p.name}")

                # Restar Stock
                p.stock -= qty
                
                # Crear Log de Movimiento
                log = StockLog(product=p, change=-qty, reason=f"Venta Orden #{new_order.id}")
                db.session.add(log)

                # Crear el Item de la Orden
                order_item = OrderItem(
                    order_id=new_order.id,
                    product_id=p.id,
                    quantity=qty,
                    price_at_purchase=p.price
                )
                db.session.add(order_item)

            db.session.commit()

            # ENVÍO DE EMAIL (Confirmación)
            try:
                msg = Message(f'Pedido Faigothy #{new_order.id} Recibido',
                              sender=current_app.config['MAIL_USERNAME'],
                              recipients=[email])
                
                msg.body = f"¡Hola {name}!\n\nHemos recibido tu pedido con éxito.\n"
                msg.body += f"Total a pagar: ${final_total}\nMétodo: {payment}\n"
                
                if payment == 'Transferencia SIPAP Bancaria':
                    msg.body += "\nDatos para el pago:\nBanco: Itaú\nCta: 12345678\nTitular: Faigothy"
                
                mail.send(msg)
            except Exception as e:
                print(f"Error enviando correo: {e}")

            # Limpiar carrito y cupones
            session.pop('cart', None)
            session.pop('coupon_code', None)
            session.pop('coupon_discount', None)

            flash('¡Pedido realizado con éxito! Revisa tu correo.', 'success')
            return redirect(url_for('public.order_success', order_id=new_order.id))

        except Exception as e:
            db.session.rollback()
            flash(f'Error al procesar el pedido: {str(e)}', 'danger')
            return redirect(url_for('public.checkout'))

    # 3. MOSTRAR EL FORMULARIO (GET)
    return render_template('public/checkout.html', 
                           cart_products=cart_products, 
                           final_total=final_total, 
                           discount=discount)

# PÁGINA DE ÉXITO POST-COMPRA (CON SUBIDA DE COMPROBANTE)
@public_bp.route('/order-success/<int:order_id>')
def order_success(order_id):
    order = Order.query.get_or_404(order_id)
    # Seguridad: Solo permitimos ver esta página si es el dueño o si acaba de comprar
    # (Por ahora la dejamos abierta para pruebas, pero luego podemos securizarla)
    return render_template('public/order_success.html', order=order)

@public_bp.route('/upload-receipt/<int:order_id>', methods=['POST'])
def upload_receipt(order_id):
    order = Order.query.get_or_404(order_id)
    
    if 'receipt' not in request.files:
        flash('No se seleccionó ningún archivo', 'danger')
        return redirect(url_for('public.order_success', order_id=order.id))
    
    file = request.files['receipt']
    if file.filename == '':
        flash('No se seleccionó ningún archivo', 'danger')
        return redirect(url_for('public.order_success', order_id=order.id))

    if file:
        # Generamos un nombre seguro: comprobante_orden_5.jpg
        filename = f"comprobante_orden_{order.id}_{secrets.token_hex(4)}.jpg"
        file_path = os.path.join(current_app.root_path, 'static/receipts', filename)
        
        # Guardar archivo
        file.save(file_path)
        
        # Actualizar la base de datos
        order.payment_receipt = filename
        db.session.commit()
        
        flash('¡Comprobante subido con éxito! Verificaremos tu pago a la brevedad.', 'success')
        return redirect(url_for('public.order_success', order_id=order.id))
    
    # En caso de que falle el flujo del archivo
    return redirect(url_for('public.order_success', order_id=order.id))

# RUTA DE PEDIDO PERSONALIZADO (CORREGIDA INDENTACIÓN)
@public_bp.route('/pedido-personalizado', methods=['GET', 'POST'])
def custom_order():
    if request.method == 'POST':
        # 1. Datos del Cliente
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
    
        # 2. Materiales (Booleano: si el check está marcado llega como 'on')
        acero = True if request.form.get('material_stainless_steel') == 'on' else False
        piedras = True if request.form.get('has_natural_stones') == 'on' else False
        perlas = True if request.form.get('has_pearls') == 'on' else False
    
        details = request.form.get('details')
    
        # 3. Manejo de la Imagen de Referencia
        filename = None
        if 'reference_image' in request.files:
            file = request.files['reference_image']
            if file.filename != '':
                filename = f"custom_{secrets.token_hex(4)}_{secure_filename(file.filename)}"
                file_path = os.path.join(current_app.root_path, 'static/custom_requests', filename)
                file.save(file_path)

        try:
            new_custom = CustomOrder(
                customer_name=name,
                customer_email=email,
                customer_phone=phone,
                material_stainless_steel=acero,
                has_natural_stones=piedras,
                has_pearls=perlas,
                details=details,
                reference_image=filename
            )
            db.session.add(new_custom)
            db.session.commit()
            
            flash('¡Tu solicitud de diseño ha sido enviada! Te contactaremos con un presupuesto pronto.', 'success')
            return redirect(url_for('public.home'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al enviar la solicitud: {str(e)}', 'danger')

    return render_template('public/custom_order.html')