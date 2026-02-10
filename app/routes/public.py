from flask import Blueprint, current_app, render_template, request, session, redirect, url_for, flash, abort, jsonify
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
    # Si la imagen tiene transparencia (RGBA) o paleta (P), la convertimos a RGB
    if i.mode in ('RGBA', 'P'):
        i = i.convert('RGB')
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
        
    # Solo traemos las órdenes del usuario actual, ordenadas por fecha descendente
    my_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.date_ordered.desc()).all()
    custom_orders = CustomOrder.query.filter_by(user_id=current_user.id).order_by(CustomOrder.date_requested.desc()).all()
    
    image_file = url_for('static', filename='profile_pics/' + current_user.image_file)
    
    return render_template('public/profile.html', 
                           title='Mi Perfil', 
                           image_file=image_file, 
                           form=form, 
                           orders=my_orders, 
                           custom_orders=custom_orders)

# HOME, CATÁLOGO Y BÚSQUEDA

@public_bp.route('/')
def home():
    search_query = request.args.get('q')
    if search_query:
        session['last_search'] = search_query 
        all_products = Product.query.all()
        clean_search = normalize_text(search_query)
        products = [
            p for p in all_products 
            if clean_search in normalize_text(p.name) or clean_search in normalize_text(p.description)
        ]
        return render_template('public/search_results.html', products=products, query=search_query)

    category_id = request.args.get('category_id')
    if category_id:
        page = request.args.get('page', 1, type=int)
        query = Product.query.filter_by(category_id=category_id)
        
        sort_option = request.args.get('sort', 'newest')
        if sort_option == 'price_asc':
            query = query.order_by(Product.price.asc())       
        elif sort_option == 'price_desc':
            query = query.order_by(Product.price.desc())     
        else:
            query = query.order_by(Product.id.desc())
            
        products_pagination = query.paginate(page=page, per_page=12)
        category = Category.query.get(category_id)
        return render_template('public/category_view.html', 
                               products=products_pagination.items, 
                               pagination=products_pagination, 
                               category=category, 
                               sort_option=sort_option)

    new_arrivals = Product.query.order_by(desc(Product.id)).limit(4).all()
    recommended = []
    last_search = session.get('last_search')
    if last_search:
        all_prods = Product.query.all()
        clean_search = normalize_text(last_search)
        recommended = [p for p in all_prods if clean_search in normalize_text(p.name)][:4]
    
    categories = Category.query.all()
    category_blocks = []
    for cat in categories:
        prods = Product.query.filter_by(category_id=cat.id).limit(4).all()
        if prods:
            category_blocks.append({'category': cat, 'products': prods})

    return render_template('public/home.html', 
                           new_arrivals=new_arrivals, 
                           recommended=recommended, 
                           category_blocks=category_blocks, 
                           last_search=last_search)

# DETALLE PRODUCTO Y RESEÑAS 

@public_bp.route('/product/<int:product_id>', methods=['GET'])
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    
    related_products = Product.query.filter_by(category_id=product.category_id)\
        .filter(Product.id != product.id)\
        .order_by(func.random())\
        .limit(4).all()

    return render_template('public/product_detail.html', product=product, related=related_products)

# Ruta específica para procesar reseñas (POST)
@public_bp.route('/product/<int:product_id>/review', methods=['POST'])
@login_required
def add_review(product_id):
    product = Product.query.get_or_404(product_id)
    rating = request.form.get('rating')
    content = request.form.get('content')
    
    if rating and content:
        review = Review(
            rating=int(rating),
            content=content,
            product=product,
            author=current_user
        )
        db.session.add(review)
        db.session.commit()
        flash('¡Gracias por tu opinión!', 'success')
    else:
        flash('Por favor completa todos los campos.', 'warning')
        
    return redirect(url_for('public.product_detail', product_id=product.id))

# --- FAVORITOS (ACTUALIZADO PARA INVITADOS) ---

@public_bp.route('/wishlist')
def wishlist():
    # Si es usuario registrado, usamos la relación de la BD
    if current_user.is_authenticated:
        products = current_user.wishlist
    else:
        # Si es invitado, buscamos los IDs en la sesión y traemos los productos
        wishlist_ids = session.get('wishlist', [])
        if wishlist_ids:
            products = Product.query.filter(Product.id.in_(wishlist_ids)).all()
        else:
            products = []
            
    return render_template('public/wishlist.html', products=products)

# Esta ruta es la antigua (redirección), la mantenemos por si acaso pero la lógica principal es la de abajo (AJAX)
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

# RUTA AJAX PARA TOGGLE WISHLIST (HÍBRIDA: USUARIOS + INVITADOS)
@public_bp.route('/wishlist/toggle/<int:product_id>', methods=['POST'])
def toggle_wishlist(product_id):
    # Validamos que el producto exista
    product = Product.query.get_or_404(product_id)
    
    if current_user.is_authenticated:
        # --- LÓGICA USUARIO REGISTRADO (BASE DE DATOS) ---
        if product in current_user.wishlist:
            current_user.wishlist.remove(product)
            action = 'removed'
        else:
            current_user.wishlist.append(product)
            action = 'added'
        db.session.commit()
        
    else:
        # --- LÓGICA INVITADO (COOKIES/SESIÓN) ---
        wishlist_ids = session.get('wishlist', [])
        
        if product_id in wishlist_ids:
            wishlist_ids.remove(product_id)
            action = 'removed'
        else:
            wishlist_ids.append(product_id)
            action = 'added'
            
        session['wishlist'] = wishlist_ids
        session.modified = True
    
    return jsonify({'status': 'success', 'action': action})

# CARRITO Y CUPONES

@public_bp.route('/cart')
def view_cart():
    cart_session = session.get('cart', {}) 
    cart_items = []
    total_price = 0
    
    for key, quantity in cart_session.items():
        try:
            # Intentamos dividir la key por si tiene color y talla
            parts = key.split('-')
            p_id = int(parts[0])
            color = parts[1] if len(parts) > 1 else 'N/A'
            size = parts[2] if len(parts) > 2 else 'N/A'
            
            product = Product.query.get(p_id)
            if product:
                subtotal = product.price * quantity
                total_price += subtotal
                cart_items.append({
                    'product': product, 'quantity': quantity, 'subtotal': subtotal,
                    'key': key, 
                    'color': color if color != 'N/A' else None,
                    'size': size if size != 'N/A' else None
                })
        except:
            # Fallback por si la key es antigua (solo ID)
            product = Product.query.get(int(key))
            if product:
                subtotal = product.price * quantity
                total_price += subtotal
                cart_items.append({'product': product, 'quantity': quantity, 'subtotal': subtotal, 'key': key})

    discount_amount = 0
    if 'coupon_discount' in session:
        discount_amount = total_price * (session['coupon_discount'] / 100)
    final_total = total_price - discount_amount
            
    return render_template('public/cart.html', cart_items=cart_items, total=total_price, discount=round(discount_amount, 2), final_total=round(final_total, 2))

# --- RUTA DE AÑADIR AL CARRITO (MODIFICADA PARA 'COMPRAR AHORA') ---
@public_bp.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    quantity = int(request.form.get('quantity', 1))
    color = request.form.get('color', 'N/A')
    size = request.form.get('size', 'N/A')
    
    # NUEVO: Capturar si el usuario quiere ir directo al checkout
    next_step = request.form.get('next')

    if 'cart' not in session:
        session['cart'] = {}
    
    cart = session['cart']
    # Creamos una llave única para esta combinación
    cart_key = f"{product_id}-{color}-{size}"
    
    current_in_cart = cart.get(cart_key, 0)
    
    if (current_in_cart + quantity) > product.stock:
        flash(f'No hay suficiente stock. Quedan {product.stock}.', 'warning')
        return redirect(request.referrer or url_for('public.product_detail', product_id=product_id))

    cart[cart_key] = current_in_cart + quantity
    session.modified = True
    flash(f'Agregado: {product.name}', 'success')
    
    # NUEVO: Si viene del botón "Comprar", vamos al checkout
    if next_step == 'checkout':
        return redirect(url_for('public.checkout'))
        
    return redirect(request.referrer or url_for('public.home'))

@public_bp.route('/cart/delete/<path:cart_key>', methods=['POST'])
@login_required
def delete_from_cart(cart_key):
    cart = session.get('cart', {})
    if cart_key in cart:
        cart.pop(cart_key)
        session['cart'] = cart 
        session.modified = True 
        flash('Producto eliminado.', 'success')
    else:
        flash('El producto no se encontró en el carrito.', 'warning')
        
    return redirect(url_for('public.view_cart'))

@public_bp.route('/apply_coupon', methods=['POST'])
def apply_coupon():
    code = request.form.get('code')
    if not code:
        flash('Por favor ingresa un código.', 'warning')
        return redirect(url_for('public.view_cart'))
    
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

# --- CHECKOUT Y ORDEN ---

@public_bp.route('/checkout', methods=['GET', 'POST'])
def checkout():
    cart_session = session.get('cart', {})
    if not cart_session:
        flash('Tu carrito está vacío.', 'warning')
        return redirect(url_for('public.home'))

    cart_products = []
    total_raw = 0
    
    # Reconstruimos los items del carrito para mostrarlos en el resumen
    for key, qty in cart_session.items():
        try:
            parts = key.split('-')
            p_id = int(parts[0])
            color = parts[1] if len(parts) > 1 else 'N/A'
            size = parts[2] if len(parts) > 2 else 'N/A'
            
            p = Product.query.get(p_id)
            if p:
                subtotal = p.price * qty
                total_raw += subtotal
                cart_products.append({
                    'product': p, 'qty': qty, 'subtotal': subtotal,
                    'color': color if color != 'N/A' else None,
                    'size': size if size != 'N/A' else None
                })
        except:
             continue 

    discount = round(total_raw * (session.get('coupon_discount', 0) / 100), 2)
    final_total = round(total_raw - discount, 2)

    if request.method == 'POST':
        try:
            new_order = Order(
                customer_name=request.form.get('customer_name'),
                customer_email=request.form.get('customer_email'),
                customer_phone=request.form.get('customer_phone'),
                shipping_address=request.form.get('shipping_address', 'Marcado en el mapa'),
                shipping_notes=request.form.get('shipping_notes'),
                latitude=float(request.form.get('latitude')) if request.form.get('latitude') else None,
                longitude=float(request.form.get('longitude')) if request.form.get('longitude') else None,
                payment_method=request.form.get('payment_method'),
                discount_amount=discount,
                coupon_code=session.get('coupon_code'),
                user_id=current_user.id if current_user.is_authenticated else None,
                status='Pendiente'
            )
            db.session.add(new_order)
            db.session.commit()

            for item in cart_products:
                p = item['product']
                if p.stock < item['qty']:
                    raise Exception(f"Stock insuficiente de {p.name}")
                p.stock -= item['qty']
                db.session.add(StockLog(product=p, change=-item['qty'], reason=f"Venta #{new_order.id}"))
                db.session.add(OrderItem(
                    order_id=new_order.id, product_id=p.id, quantity=item['qty'], 
                    price_at_purchase=p.price, selected_color=item.get('color'), selected_size=item.get('size')
                ))

            db.session.commit()
            
            # Email al Cliente
            try:
                msg = Message(f'Pedido Faigothy #{new_order.id} Recibido',
                              sender=current_app.config['MAIL_USERNAME'],
                              recipients=[new_order.customer_email])
                msg.body = f"¡Hola {new_order.customer_name}!\n\nHemos recibido tu pedido con éxito.\nTotal: Gs. {final_total:,.0f}\n"
                mail.send(msg)
            except Exception as e:
                print(f"Error de email: {e}")

            session.pop('cart', None); session.pop('coupon_code', None); session.pop('coupon_discount', None)
            flash('¡Pedido realizado con éxito!', 'success')
            return redirect(url_for('public.order_success', order_id=new_order.id))

        except Exception as e:
            db.session.rollback()
            flash(f'Error al procesar el pedido: {str(e)}', 'danger')
            return redirect(url_for('public.checkout'))

    return render_template('public/checkout.html', cart_products=cart_products, final_total=final_total, discount=discount)

@public_bp.route('/order-success/<int:order_id>')
def order_success(order_id):
    order = Order.query.get_or_404(order_id)
    return render_template('public/order_success.html', order=order)

@public_bp.route('/upload-receipt/<int:order_id>', methods=['POST'])
def upload_receipt(order_id):
    order = Order.query.get_or_404(order_id)
    file = request.files.get('receipt')
    if file and file.filename != '':
        filename = f"receipt_{order.id}_{secrets.token_hex(4)}.jpg"
        file_path = os.path.join(current_app.root_path, 'static/receipts', filename)
        file.save(file_path)
        order.payment_receipt = filename
        db.session.commit()
        flash('¡Comprobante subido!', 'success')
    return redirect(url_for('public.order_success', order_id=order.id))

# --- PEDIDO PERSONALIZADO ---

@public_bp.route('/pedido-personalizado', methods=['GET', 'POST'])
def custom_order():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        acero = True if request.form.get('material_stainless_steel') == 'on' else False
        piedras = True if request.form.get('has_natural_stones') == 'on' else False
        perlas = True if request.form.get('has_pearls') == 'on' else False
        details = request.form.get('details')
        
        filename = None
        if 'reference_image' in request.files:
            file = request.files['reference_image']
            if file.filename != '':
                filename = f"custom_{secrets.token_hex(4)}_{secure_filename(file.filename)}"
                file_path = os.path.join(current_app.root_path, 'static/custom_requests', filename)
                file.save(file_path)

        try:
            new_custom = CustomOrder(
                user_id=current_user.id if current_user.is_authenticated else None,
                customer_name=name, customer_email=email, customer_phone=phone,
                material_stainless_steel=acero, has_natural_stones=piedras, 
                has_pearls=perlas, details=details, reference_image=filename
            )
            db.session.add(new_custom)
            db.session.commit()
            
            try:
                msg_admin = Message('✨ Nueva Solicitud de Diseño - Faigothy',
                                    sender=current_app.config['MAIL_USERNAME'],
                                    recipients=[current_app.config['MAIL_USERNAME']])
                msg_admin.body = f"¡Hola! Has recibido una nueva solicitud de diseño.\n\n" \
                                 f"Cliente: {name}\n" \
                                 f"WhatsApp: {phone}\n" \
                                 f"Descripción: {details}\n\n" \
                                 f"Gestiona el pedido aquí: {url_for('admin.custom_orders', _external=True)}"
                mail.send(msg_admin)
            except Exception as e:
                print(f"Error de notificación admin: {e}")
            
            flash('¡Tu solicitud de diseño ha sido enviada! Te contactaremos pronto.', 'success')
            return redirect(url_for('public.home'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al enviar la solicitud: {str(e)}', 'danger')

    return render_template('public/custom_order.html')

@public_bp.route('/my-order/<int:order_id>')
@login_required
def order_detail_user(order_id):
    order = Order.query.filter_by(id=order_id, user_id=current_user.id).first_or_404()
    return render_template('public/order_detail_user.html', order=order)