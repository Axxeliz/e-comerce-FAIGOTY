from flask import Blueprint, render_template, request, session, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from app.models import Product, Order, OrderItem
from app import db

public_bp = Blueprint('public', __name__)

# CATÁLOGO Y DETALLE

@public_bp.route('/')
def home():
    # Mostramos todos los productos. 
    # Podrías filtrar aquí con .filter_by(is_available=True) si quisieras ocultar los agotados.
    products = Product.query.all()
    return render_template('public/home.html', products=products)

@public_bp.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('public/product_detail.html', product=product)

# LÓGICA DEL CARRITO (Usando Session)
# No guardamos el carrito en la DB hasta que compra, usamos la sesión temporal.

@public_bp.route('/cart')
def view_cart():
    # La sesión guarda { "id_producto": cantidad }
    cart_session = session.get('cart', {}) 
    
    # Recuperamos los objetos producto reales de la DB para mostrar nombre, precio, foto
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
    
    # 1. Obtenemos cuánto quiere agregar el usuario ahora
    quantity = int(request.form.get('quantity', 1))

    # 2. Obtenemos cuánto tiene YA en el carrito (si no tiene nada, es 0)
    # Importante: La sesión guarda strings como claves, por eso str(product_id)
    if 'cart' not in session:
        session['cart'] = {}
    
    cart = session['cart']
    current_in_cart = cart.get(str(product_id), 0)

    # 3. Calculamos el total deseado
    total_desired = current_in_cart + quantity

    # 4. VALIDACIÓN FUERTE: ¿El total supera el stock real?
    if total_desired > product.stock:
        # Calculamos cuánto espacio libre queda realmente
        available_space = product.stock - current_in_cart
        
        if available_space > 0:
            flash(f'No puedes agregar {quantity} más. Solo te quedan {available_space} disponibles para llevar (ya tienes {current_in_cart} en el carrito).', 'warning')
        else:
            flash(f'¡Ya tienes todo el stock de este producto en tu carrito ({product.stock} unidades)!', 'danger')
            
        return redirect(url_for('public.product_detail', product_id=product_id))

    # 5. Si pasa la validación, agregamos al carrito
    if str(product_id) in cart:
        cart[str(product_id)] += quantity
    else:
        cart[str(product_id)] = quantity
    
    session.modified = True
    
    flash(f'{quantity} unidades agregadas. Tienes {cart[str(product_id)]} en total en el carrito.', 'success')
    return redirect(url_for('public.home'))

@public_bp.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    cart = session.get('cart', {})
    
    # str(product_id) porque JSON en sesión a veces convierte claves a string
    if str(product_id) in cart:
        cart.pop(str(product_id))
        session.modified = True
        flash('Producto eliminado.', 'info')
        
    return redirect(url_for('public.view_cart'))

# CHECKOUT

@public_bp.route('/checkout', methods=['GET', 'POST'])
@login_required # Obligatorio estar logueado para comprar
def checkout():
    cart_session = session.get('cart', {})
    
    if not cart_session:
        flash('Tu carrito está vacío.', 'warning')
        return redirect(url_for('public.home'))
        
    # Si es GET, mostramos resumen antes de confirmar
    if request.method == 'GET':
        # (Aquí repetiríamos la lógica de view_cart para mostrar el total final)
        # Por simplicidad, renderizamos el mismo template con un botón de "Confirmar Compra"
        return render_template('public/checkout.html')

    # Si es POST, PROCESAMOS LA COMPRA
    
    # 1. Crear la Orden
    order = Order(user_id=current_user.id)
    db.session.add(order)
    db.session.commit() # Commit parcial para obtener order.id
    
    try:
        # 2. Procesar cada item
        for p_id, quantity in cart_session.items():
            product = Product.query.get(p_id)
            
            # Re-verificamos stock en el último segundo (por si alguien compró mientras veías el carrito)
            if product.stock < quantity:
                raise Exception(f"Stock insuficiente para {product.name}")
            
            # Restamos stock
            product.stock -= quantity
            
            # Creamos el item de orden (Congelando el precio)
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=quantity,
                price_at_purchase=product.price
            )
            db.session.add(order_item)
            
        # 3. Confirmar todo
        db.session.commit()
        
        # 4. Limpiar carrito
        session.pop('cart', None)
        
        flash('¡Compra realizada con éxito! Gracias por tu pedido.', 'success')
        return redirect(url_for('public.home')) # Idealmente a una vista de "Mis Órdenes"
        
    except Exception as e:
        db.session.rollback() # Si algo falla, deshacemos la orden creada
        flash(str(e), 'danger')
        return redirect(url_for('public.view_cart'))