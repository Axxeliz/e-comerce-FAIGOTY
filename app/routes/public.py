from flask import Blueprint, current_app, render_template, request, session, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from app.models import Product, Order, OrderItem, Review, Coupon, StockLog
from app import db, mail
from app.forms import UpdateAccountForm, ReviewForm
from PIL import Image
import secrets
import os
import unicodedata
from sqlalchemy.sql.expression import func
from flask_mail import Message 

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

# HOME, CATÁLOGO Y BÚSQUEDA

@public_bp.route('/')
def home():
    query = Product.query
    
    # 1. Filtro por Categoría
    category_id = request.args.get('category_id')
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    # 2. Búsqueda (Texto)
    search_query = request.args.get('q')
    if search_query:
        # Si hay búsqueda, priorizamos la relevancia sobre el ordenamiento SQL
        all_products = query.all()
        clean_search = normalize_text(search_query)
        products = [
            p for p in all_products 
            if clean_search in normalize_text(p.name) or clean_search in normalize_text(p.description)
        ]
        return render_template('public/home.html', products=products, pagination=None, sort_option=None)
    
    # 3. ORDENAMIENTO 
    sort_option = request.args.get('sort', 'newest') # Por defecto: 'newest'
    
    if sort_option == 'price_asc':
        query = query.order_by(Product.price.asc())       
    elif sort_option == 'price_desc':
        query = query.order_by(Product.price.desc())     
    else:
        query = query.order_by(Product.id.desc())         

    # 4. Paginación
    page = request.args.get('page', 1, type=int)
    per_page = 6 
    products_pagination = query.paginate(page=page, per_page=per_page)
    
    return render_template('public/home.html', 
                           products=products_pagination.items, 
                           pagination=products_pagination,
                           sort_option=sort_option) 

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
@login_required
def checkout():
    cart_session = session.get('cart', {})
    
    if not cart_session:
        flash('Tu carrito está vacío.', 'warning')
        return redirect(url_for('public.home'))
        
    if request.method == 'GET':
        return render_template('public/checkout.html')

    # Calcular total bruto para aplicar el descuento
    total_raw = 0
    for p_id, q in cart_session.items():
        p = Product.query.get(p_id)
        if p: total_raw += p.price * q

    discount_amount = 0
    if 'coupon_discount' in session:
        discount_amount = total_raw * (session['coupon_discount'] / 100)

    order = Order(
        user_id=current_user.id,
        discount_amount=discount_amount,
        coupon_code=session.get('coupon_code') 
    )
    db.session.add(order)
    db.session.commit()
    
    try:
        # Procesar items y stock
        for p_id, quantity in cart_session.items():
            product = Product.query.get(p_id)
            
            if product.stock < quantity:
                raise Exception(f"Stock insuficiente para {product.name}")
            
            # 1. Resta el stock
            product.stock -= quantity
            
            # 2. GUARDA EL LOG DE MOVIMIENTO
            log = StockLog(
                product=product,
                change=-quantity, 
                reason=f"Venta Orden #{order.id}"
            )
            db.session.add(log)
            
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=quantity,
                price_at_purchase=product.price
            )
            db.session.add(order_item)
            
        db.session.commit() # Guardamos items y logs en DB

        # ENVÍO DE CORREO
        try:
            msg = Message(f'Pedido Confirmado - #{order.id}',
                          sender=os.getenv('MAIL_USERNAME'),
                          recipients=[current_user.email])
            
            msg.body = f"""Hola {current_user.name},
            
¡Gracias por tu compra en FAIGOTY! 
Hemos recibido tu pedido correctamente.

ID de Orden: #{order.id}
Total: ${order.total_price}

Pronto recibirás noticias sobre el envío.

Atentamente,
El equipo de FAIGOTY
"""
            mail.send(msg)
        except Exception as e:
            print(f"Error enviando correo: {e}")
        
        # Limpieza final
        session.pop('cart', None)
        session.pop('coupon_code', None)
        session.pop('coupon_discount', None)
        
        flash('¡Compra exitosa! Te hemos enviado un correo de confirmación.', 'success')
        return redirect(url_for('public.home'))
        
    except Exception as e:
        db.session.rollback()
        flash(str(e), 'danger')
        return redirect(url_for('public.view_cart'))