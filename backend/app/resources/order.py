from flask_restful import Resource
from flask import request
from flask_jwt_extended import jwt_required,get_jwt_identity
from backend.utils.db import db
from backend.models.models import Order,OrderItem,MenuItem,Users,Rating,OrderStatusEvent
from backend.utils.jwt_utils import admin_required,user_required
from backend.utils.pagination import page_args,paginate
from backend.utils.request_data import json_body,text_field
from sqlalchemy.orm import joinedload,selectinload
import datetime

STATUSES=['placed','preparing','out_for_delivery','delivered']
MAX_QUANTITY=20


def _now():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


class PlaceOrder(Resource):
    @jwt_required()
    @user_required
    def post(self,lot_id=None):
        # lot_id comes from the old /user/book/<id> route and is ignored.
        user_id=get_jwt_identity()
        data=json_body()
        items=data.get('items')
        delivery_address=text_field(data,'delivery_address')

        if not isinstance(items,list) or not items or not delivery_address:
            return {'message':'require items and delivery_address'},400

        quantities={}
        for item in items:
            try:
                item_id=int(item['menu_item_id'])
                quantity=int(item.get('quantity',1))
            except (KeyError,TypeError,ValueError):
                return {'message':'each item needs a menu_item_id and a whole-number quantity'},400
            if quantity<1:
                return {'message':'quantities must be at least 1'},400
            quantities[item_id]=quantities.get(item_id,0)+quantity
        if any(q>MAX_QUANTITY for q in quantities.values()):
            return {'message':f'at most {MAX_QUANTITY} of one dish per order'},400

        total_amount=0
        menu={}
        for item_id,quantity in quantities.items():
            menu_item=MenuItem.query.get(item_id)
            if not menu_item:
                return {'message':f'item {item_id} not found'},404
            if not menu_item.is_available:
                return {'message':f'{menu_item.name} is not available'},409
            menu[item_id]=menu_item
            total_amount+=menu_item.price*quantity

        order=Order(
            user_id=int(user_id),
            total_amount=total_amount,
            order_timestamp=_now(),
            delivery_address=delivery_address
        )
        db.session.add(order)
        db.session.flush()
        db.session.add(OrderStatusEvent(order_id=order.id,status='placed',changed_at=order.order_timestamp))
        for item_id,quantity in quantities.items():
            db.session.add(OrderItem(order_id=order.id,menu_item_id=item_id,quantity=quantity,item_price=menu[item_id].price))
        db.session.commit()

        return {'message':'order placed successfully','order_id':order.id,'total_amount':total_amount},201

class UpdateOrderStatus(Resource):
    @jwt_required()
    @admin_required
    def put(self,order_id):
        status=json_body().get('status')

        if not isinstance(status,str) or status not in STATUSES:
            return {'message':'invalid status'},400

        order=Order.query.get(order_id)
        if not order:
            return {'message':'order not found'},404
        # Orders only move forward: a delivered order cannot go back to the kitchen.
        if STATUSES.index(status)<STATUSES.index(order.status):
            return {'message':f'order is already {order.status.replace("_"," ")}'},409

        if status!=order.status:
            now=_now()
            order.status=status
            db.session.add(OrderStatusEvent(order_id=order.id,status=status,changed_at=now))
            if status=='delivered':
                order.delivery_timestamp=now

        db.session.commit()
        return {'message':'order status updated successfully'},200

class ViewOrders(Resource):
    @jwt_required()
    def get(self):
        user_id=get_jwt_identity()
        user=Users.query.get(int(user_id))
        if user is None:
            return {'message':'account not found, please log in again'},401

        query=Order.query if user.role=='admin' else Order.query.filter_by(user_id=int(user_id))
        # Load items, dishes and customers up front: one query per relationship, not per order.
        query=query.options(
            selectinload(Order.order_items).joinedload(OrderItem.menu_item),
            joinedload(Order.user),
        )
        status=request.args.get('status')
        if status:
            wanted=status.split(',')
            if any(w not in STATUSES for w in wanted):
                return {'message':'invalid status'},400
            query=query.filter(Order.status.in_(wanted))
        query=query.order_by(Order.id.desc())

        page,per_page,error=page_args(request.args)
        if error:
            return error
        meta={}
        if page:
            orders,meta=paginate(query,page,per_page)
        else:
            orders=query.all()
        ids=[o.id for o in orders]
        rated={r.order_id:r.rating for r in Rating.query.filter(Rating.order_id.in_(ids))}

        all_orders=[]
        for o in orders:
            order_items=[{
                'menu_item_name':oi.menu_item.name if oi.menu_item else 'Unknown',
                'category':oi.menu_item.category if oi.menu_item else '',
                'quantity':oi.quantity,'item_price':oi.item_price
            } for oi in o.order_items]
            all_orders.append({
                'id':o.id,'user_id':o.user_id,'total_amount':o.total_amount,
                'status':o.status,'order_timestamp':o.order_timestamp,
                'delivery_timestamp':o.delivery_timestamp,'delivery_address':o.delivery_address,
                'items':order_items,
                'customer_name':o.user.full_name if o.user else '',
                'rating':rated.get(o.id)
            })

        return {'message':'here are the details','all_orders':all_orders,**meta},200

class TrackOrder(Resource):
    @jwt_required()
    def get(self,order_id):
        order=Order.query.get(order_id)
        caller=Users.query.get(int(get_jwt_identity()))
        # Customers can only track their own orders.
        if not order or not caller or (caller.role!='admin' and caller.id!=order.user_id):
            return {'message':'order not found'},404
        history=[{'status':e.status,'changed_at':e.changed_at} for e in order.status_events]
        return {'message':'here is the status','order_id':order.id,'status':order.status,'history':history},200
