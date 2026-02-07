from flask import Blueprint, current_app, render_template, request, session, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from app.models import Product, Order, OrderItem, Review 
from app import db
from app.forms import UpdateAccountForm, ReviewForm
from PIL import Image
import secrets
import os
import unicodedata
from sqlalchemy.sql.expression import func

public_bp = Blueprint('public', __name__)

# FUNCIÓN AUXILIAR PARA QUITAR ACENTOS 
def normalize_text(text):
    if not text:
        return ""
    return ''.join(c for c in unicodedata.normalize('NFD', text)
                   if unicodedata.category(c) != 'Mn').lower()

# PERFIL DE USUARIO Y FOTO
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


# CATÁLOGO, HOME Y BUSCADOR
@public_bp.route('/')
def home():
    query = Product.query
    
    # 1. Filtro por Categoría
    category_id = request.args.get('category_id')
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    # 2. Filtro por Búsqueda
    search_query = request.args.get('q')
    if search_query:
        # Si busca, traemos todo y filtramos en Python (para ignorar acentos)
        # No paginamos resultados de búsqueda para mantenerlo simple
        all_products = query.all()
        clean_search = normalize_text(search_query)
        products = [
            p for p in all_products 
            if clean_search in normalize_text(p.name) or clean_search in normalize_text(p.description)
        ]
        # Enviamos pagination=None porque no estamos paginando la búsqueda
        return render_template('public/home.html', products=products, pagination=None)
    
    # 3. Paginación
    # Obtenemos el número de página de la URL (por defecto es la 1)
    page = request.args.get('page', 1, type=int)
    per_page = 6 # Número de productos por página (¡Cámbialo a 2 o 3 para probar si tienes pocos productos!)
    
    products_pagination = query.paginate(page=page, per_page=per_page)
    
    return render_template('public/home.html', 
                           products=products_pagination.items, 
                           pagination=products_pagination)

# DETALLE DE PRODUCTO CON RESEÑAS
@public_bp.route('/product/<int:product_id>', methods=['GET', 'POST'])
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    form = ReviewForm()

    # Lógica de Reseñas (POST)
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

    # LÓGICA DE PRODUCTOS RELACIONADOS
    related_products = Product.query.filter_by(category_id=product.category_id)\
        .filter(Product.id != product.id)\
        .order_by(func.random())\
        .limit(4).all()

    # Pasamos 'related_products' a la plantilla
    return render_template('public/product_detail.html', product=product, form=form, related=related_products)

# FAVORITOS (WISHLIST)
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

# LÓGICA DEL CARRITO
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
            
    return render_template('public/cart.html', cart_items=cart_items, total=total_price)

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

# CHECKOUT (COMPRA)
@public_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart_session = session.get('cart', {})
    
    if not cart_session:
        flash('Tu carrito está vacío.', 'warning')
        return redirect(url_for('public.home'))
        
    if request.method == 'GET':
        return render_template('public/checkout.html')

    order = Order(user_id=current_user.id)
    db.session.add(order)
    db.session.commit()
    
    try:
        for p_id, quantity in cart_session.items():
            product = Product.query.get(p_id)
            
            if product.stock < quantity:
                raise Exception(f"Stock insuficiente para {product.name}")
            
            product.stock -= quantity
            
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=quantity,
                price_at_purchase=product.price
            )
            db.session.add(order_item)
            
        db.session.commit()
        session.pop('cart', None)
        flash('¡Compra exitosa! Gracias por tu pedido.', 'success')
        return redirect(url_for('public.home'))
        
    except Exception as e:
        db.session.rollback()
        flash(str(e), 'danger')
        return redirect(url_for('public.view_cart'))