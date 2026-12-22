from backend.utils.db import db

class Users(db.Model):
    __tablename__='USERS'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    full_name=db.Column(db.String,nullable=False)
    email_id=db.Column(db.String,unique=True,nullable=False)
    password=db.Column(db.String,nullable=False)
    phone=db.Column(db.String)
    address=db.Column(db.String,nullable=False)
    pincode=db.Column(db.Integer,nullable=False)
    role=db.Column(db.String,db.CheckConstraint("role in ('admin','user')"),nullable=False,default='user')

    orders=db.relationship('Order',backref='user',cascade='all,delete')
    ratings=db.relationship('Rating',backref='user',cascade='all,delete')

class MenuItem(db.Model):
    __tablename__='MENU_ITEM'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    name=db.Column(db.String,nullable=False)
    description=db.Column(db.String)
    category=db.Column(db.String,db.CheckConstraint("category in ('starters','main_course','desserts','beverages')"),
                       nullable=False)
    price=db.Column(db.Integer,nullable=False)
    image_url=db.Column(db.String)
    is_available=db.Column(db.Integer,nullable=False,default=1)

    order_items=db.relationship('OrderItem',backref='menu_item',cascade='all,delete')

class Order(db.Model):
    __tablename__='ORDERS'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    user_id=db.Column(db.Integer,db.ForeignKey('USERS.id',ondelete='CASCADE'),nullable=False)
    total_amount=db.Column(db.Integer,nullable=False)
    status=db.Column(db.String,db.CheckConstraint("status in ('placed','preparing','out_for_delivery','delivered')"),
                     nullable=False,default='placed')
    order_timestamp=db.Column(db.String,nullable=False)
    delivery_timestamp=db.Column(db.String)
    delivery_address=db.Column(db.String,nullable=False)

    order_items=db.relationship('OrderItem',backref='order',cascade='all,delete')
    ratings=db.relationship('Rating',backref='order',cascade='all,delete')
    status_events=db.relationship('OrderStatusEvent',backref='order',cascade='all,delete',order_by='OrderStatusEvent.id')

    __table_args__=(
        db.Index('ix_orders_user_id','user_id'),
        db.Index('ix_orders_status','status'),
    )

class OrderItem(db.Model):
    __tablename__='ORDER_ITEM'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    order_id=db.Column(db.Integer,db.ForeignKey('ORDERS.id',ondelete='CASCADE'),nullable=False)
    menu_item_id=db.Column(db.Integer,db.ForeignKey('MENU_ITEM.id',ondelete='CASCADE'),nullable=False)
    quantity=db.Column(db.Integer,nullable=False,default=1)
    item_price=db.Column(db.Integer,nullable=False)

    __table_args__=(
        db.Index('ix_order_item_order_id','order_id'),
        db.Index('ix_order_item_menu_item_id','menu_item_id'),
    )

class Rating(db.Model):
    __tablename__='RATING'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    order_id=db.Column(db.Integer,db.ForeignKey('ORDERS.id',ondelete='CASCADE'),nullable=False)
    user_id=db.Column(db.Integer,db.ForeignKey('USERS.id',ondelete='CASCADE'),nullable=False)
    rating=db.Column(db.Integer,db.CheckConstraint("rating >= 1 and rating <= 5"),nullable=False)
    review_text=db.Column(db.String)

    __table_args__=(
        db.Index('ix_rating_order_id','order_id'),
        db.Index('ix_rating_user_id','user_id'),
    )

class OrderStatusEvent(db.Model):
    """One row per status an order has been in, so customers can see when each step happened."""
    __tablename__='ORDER_STATUS_EVENT'
    id=db.Column(db.Integer,primary_key=True,autoincrement=True)
    order_id=db.Column(db.Integer,db.ForeignKey('ORDERS.id',ondelete='CASCADE'),nullable=False,index=True)
    status=db.Column(db.String,nullable=False)
    changed_at=db.Column(db.String,nullable=False)
