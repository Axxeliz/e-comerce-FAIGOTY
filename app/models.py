from datetime import datetime
from flask_login import UserMixin
from . import db

# Tabla intermedia para Favoritos (Muchos a Muchos)
favorites = db.Table('favorites',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True)
)

# 1. MODELO DE CATEGORÍA
class Category(db.Model):
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    
    products = db.relationship('Product', backref='category', lazy=True)

    def __repr__(self):
        return f'<Category {self.name}>'

# 2. MODELO DE USUARIO
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    image_file = db.Column(db.String(20), nullable=False, default='default_profile.jpg')
    is_admin = db.Column(db.Boolean, default=False)
    favorites = db.relationship('Product', secondary=favorites, lazy='subquery',
                                backref=db.backref('favorited_by', lazy=True))

# 3. MODELO DE PRODUCTO
class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Float, nullable=False)
    image_file = db.Column(db.String(100), nullable=False, default='default.jpg')
    stock = db.Column(db.Integer, default=0, nullable=False)
    
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    
    reviews = db.relationship('Review', backref='product', lazy=True, cascade="all, delete-orphan")

    @property
    def is_available(self):
        return self.stock > 0

# 4. MODELO DE ORDEN
class Order(db.Model):
    __tablename__ = 'orders' 
    id = db.Column(db.Integer, primary_key=True)
    date_ordered = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    status = db.Column(db.String(20), nullable=False, default='Pendiente')
    
    # CORRECCIÓN: 'users.id' (plural) en lugar de 'user.id'
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # RELACIÓN PRINCIPAL: Esto crea order.user Y TAMBIÉN user.orders
    user = db.relationship('User', backref=db.backref('orders', lazy=True))
    
    items = db.relationship('OrderItem', backref='order', lazy=True)

    @property
    def total_price(self):
        return sum(item.subtotal for item in self.items)

# 5. ÍTEM DE ORDEN
class OrderItem(db.Model):
    __tablename__ = 'order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    quantity = db.Column(db.Integer, nullable=False)
    price_at_purchase = db.Column(db.Float, nullable=False)
    
    # Ahora sí funcionará porque Order tiene __tablename__='orders'
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    
    product = db.relationship('Product')

    @property
    def subtotal(self):
        return self.quantity * self.price_at_purchase

# 6. MODELO DE RESEÑA
class Review(db.Model):
    __tablename__ = 'reviews' 
    
    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)
    content = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)

    author = db.relationship('User', backref=db.backref('reviews', lazy=True))