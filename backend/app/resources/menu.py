from flask_restful import Resource
from flask import request
from flask_jwt_extended import jwt_required
from backend.utils.db import db
from backend.models.models import MenuItem,OrderItem
from backend.utils.jwt_utils import admin_required
from sqlalchemy import text

class AddMenuItem(Resource):
    @jwt_required()
    @admin_required
    def post(self):
        data=request.get_json()
        name=data.get('name')
        description=data.get('description')
        category=data.get('category')
        price=data.get('price')
        image_url=data.get('image_url')

        if not all([name,category,price]):
            return {'message':'require all details'},400

        if category not in ['starters','main_course','desserts','beverages']:
            return {'message':'invalid category'},400

        item=MenuItem(
            name=name,
            description=description,
            category=category,
            price=price,
            image_url=image_url
        )
        db.session.add(item)
        db.session.commit()

        return {'message':'menu item added successfully'},201

class EditMenuItem(Resource):
    @jwt_required()
    @admin_required
    def put(self,item_id):
        data=request.get_json()
        name=data.get('name')
        description=data.get('description')
        category=data.get('category')
        price=data.get('price')
        image_url=data.get('image_url')
        is_available=data.get('is_available')

        if not all([name,category,price]):
            return {'message':'require all details'},400

        item=MenuItem.query.get(item_id)
        if not item:
            return {'message':'item not found'},404

        item.name=name
        item.description=description
        item.category=category
        item.price=price
        item.image_url=image_url
        if is_available is not None:
            item.is_available=is_available

        db.session.commit()
        return {'message':'menu item updated successfully'},200

    @jwt_required()
    @admin_required
    def get(self,item_id):
        item=MenuItem.query.get(item_id)
        if not item:
            return {'message':'item not found'},404
        item_details={'id':item.id,'name':item.name,'description':item.description,'category':item.category,'price':item.price,'image_url':item.image_url,'is_available':item.is_available}
        return {'message':'here are the details','item_details':item_details},200

class DeleteMenuItem(Resource):
    @jwt_required()
    @admin_required
    def delete(self,item_id):
        active=text("""
            SELECT COUNT(*) as cnt FROM ORDER_ITEM oi
            JOIN ORDERS o ON oi.order_id=o.id
            WHERE oi.menu_item_id=:mid AND o.status!='delivered'
        """)
        result=db.session.execute(active,{'mid':item_id})
        count=dict(result.fetchone()._mapping)['cnt']
        if count>0:
            return {'message':'Cannot delete because item is in active orders'},409
        obj=MenuItem.query.filter_by(id=item_id).first()
        if not obj:
            return {'message':'item not found'},404
        db.session.delete(obj)
        db.session.commit()
        return {'message':'menu item deleted successfully'},200

class ViewMenu(Resource):
    @jwt_required()
    def get(self):
        items=MenuItem.query.all()
        all_items=[]
        for i in items:
            all_items.append({
                'id':i.id,'name':i.name,'description':i.description,'category':i.category,
                'price':i.price,'image_url':i.image_url,'is_available':i.is_available
            })
        return {'message':'here are the details','all_items':all_items},200

class ToggleAvailability(Resource):
    @jwt_required()
    @admin_required
    def put(self,item_id):
        item=MenuItem.query.get(item_id)
        if not item:
            return {'message':'item not found'},404
        item.is_available=0 if item.is_available else 1
        db.session.commit()
        return {'message':'availability toggled successfully'},200
