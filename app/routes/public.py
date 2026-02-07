from flask import Blueprint, render_template, request, session, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from app.models import Product, Order, OrderItem
from app import db

public_bp = Blueprint('public', __name__)

# CATÁLOGO Y HOME (CON FILTRO DE CATEGORÍAS)
@public_bp.route('/')
def home():
    # 1. Verificamos si hay un parámetro 'category_id' en la URL
    category_id = request.args.get('category_id')
    
    if category_id:
        # 2. Si hay ID, filtramos solo esos productos
        products = Product.query.filter_by(category_id=category_id).all()
    else:
        # 3. Si no hay ID, traemos todos
        products = Product.query.all()
        
    return render_template('public/home.html', products=products)

@public_bp.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('public/product_detail.html', product=product)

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
    # Convertimos a string porque JSON usa claves string
    p_id_str = str(product_id)
    
    current_in_cart = cart.get(p_id_str, 0)
    total_desired = current_in_cart + quantity

    # Validación de Stock
    if total_desired > product.stock:
        available_space = product.stock - current_in_cart
        if available_space > 0:
            flash(f'Solo quedan {available_space} disponibles (tienes {current_in_cart} en carrito).', 'warning')
        else:
            flash(f'¡Ya tienes todo el stock ({product.stock}) en tu carrito!', 'danger')
        
        # Volvemos a donde estaba el usuario
        return redirect(request.referrer or url_for('public.product_detail', product_id=product_id))

    # Agregar al carrito
    if p_id_str in cart:
        cart[p_id_str] += quantity
    else:
        cart[p_id_str] = quantity
    
    session.modified = True
    flash(f'Agregado: {product.name} ({quantity} un.)', 'success')
    
    # MEJORA: Volver a la misma página (para seguir comprando)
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

    # PROCESAR COMPRA (POST)
    order = Order(user_id=current_user.id)
    db.session.add(order)
    db.session.commit()
    
    try:
        for p_id, quantity in cart_session.items():
            product = Product.query.get(p_id)
            
            # Verificación final de stock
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