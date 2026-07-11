from flask_restful import Resource
from flask import request
from flask_jwt_extended import jwt_required,get_jwt_identity
from backend.utils.db import db
from backend.models.models import Order,OrderItem,MenuItem,Users
from backend.utils.jwt_utils import admin_required
import datetime

class PlaceOrder(Resource):
    @jwt_required()
    def post(self):
        user_id=get_jwt_identity()
        data=request.get_json()
        items=data.get('items')
        delivery_address=data.get('delivery_address')

        if not items or not delivery_address:
            return {'message':'require items and delivery_address'},400

        total_amount=0
        for item in items:
            menu_item=MenuItem.query.get(item['menu_item_id'])
            if not menu_item:
                return {'message':f'item {item["menu_item_id"]} not found'},404
            if not menu_item.is_available:
                return {'message':f'{menu_item.name} is not available'},409
            total_amount+=menu_item.price*item['quantity']

        order_timestamp=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        order=Order(
            user_id=int(user_id),
            total_amount=total_amount,
            order_timestamp=order_timestamp,
            delivery_address=delivery_address
        )
        db.session.add(order)
        db.session.flush()

        for item in items:
            menu_item=MenuItem.query.get(item['menu_item_id'])
            order_item=OrderItem(
                order_id=order.id,
                menu_item_id=item['menu_item_id'],
                quantity=item['quantity'],
                item_price=menu_item.price
            )
            db.session.add(order_item)

        db.session.commit()

        return {'message':'order placed successfully','order_id':order.id},201

class UpdateOrderStatus(Resource):
    @jwt_required()
    @admin_required
    def put(self,order_id):
        data=request.get_json()
        status=data.get('status')

        if status not in ['placed','preparing','out_for_delivery','delivered']:
            return {'message':'invalid status'},400

        order=Order.query.get(order_id)
        if not order:
            return {'message':'order not found'},404

        order.status=status
        if status=='delivered':
            order.delivery_timestamp=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        db.session.commit()
        return {'message':'order status updated successfully'},200

class ViewOrders(Resource):
    @jwt_required()
    def get(self):
        user_id=get_jwt_identity()
        user=Users.query.get(int(user_id))

        if user.role=='admin':
            orders=Order.query.all()
        else:
            orders=Order.query.filter_by(user_id=int(user_id)).all()

        all_orders=[]
        for o in orders:
            items=OrderItem.query.filter_by(order_id=o.id).all()
            order_items=[]
            for oi in items:
                menu_item=MenuItem.query.get(oi.menu_item_id)
                order_items.append({
                    'menu_item_name':menu_item.name if menu_item else 'Unknown',
                    'quantity':oi.quantity,'item_price':oi.item_price
                })
            all_orders.append({
                'id':o.id,'user_id':o.user_id,'total_amount':o.total_amount,
                'status':o.status,'order_timestamp':o.order_timestamp,
                'delivery_timestamp':o.delivery_timestamp,'delivery_address':o.delivery_address,
                'items':order_items
            })

        return {'message':'here are the details','all_orders':all_orders},200

class TrackOrder(Resource):
    @jwt_required()
    def get(self,order_id):
        order=Order.query.get(order_id)
        if not order:
            return {'message':'order not found'},404
        return {'message':'here is the status','order_id':order.id,'status':order.status},200
