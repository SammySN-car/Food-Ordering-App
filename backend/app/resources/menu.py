from flask_restful import Resource
from flask import request
from flask_jwt_extended import jwt_required
from backend.utils.db import db
from backend.models.models import MenuItem,OrderItem
from backend.utils.jwt_utils import admin_required
from sqlalchemy import text

CATEGORIES=['starters','main_course','desserts','beverages']


def _menu_fields(data):
    """Clean menu-item fields, or (None, error response)."""
    f={k:data.get(k) for k in ('name','description','category','price','image_url','is_available')}
    f['name']=(f['name'] or '').strip()
    if not f['name'] or not f['category'] or f['price'] in (None,''):
        return None,({'message':'require all details'},400)
    if f['category'] not in CATEGORIES:
        return None,({'message':'invalid category'},400)
    try:
        f['price']=int(f['price'])
    except (TypeError,ValueError):
        return None,({'message':'price must be a whole number'},400)
    if f['price']<=0:
        return None,({'message':'price must be more than 0'},400)
    return f,None

class AddMenuItem(Resource):
    @jwt_required()
    @admin_required
    def post(self):
        f,error=_menu_fields(request.get_json() or {})
        if error:
            return error
        name,description,category,price,image_url=(f[k] for k in ('name','description','category','price','image_url'))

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
        f,error=_menu_fields(request.get_json() or {})
        if error:
            return error
        name,description,category,price,image_url,is_available=(f[k] for k in ('name','description','category','price','image_url','is_available'))

        item=MenuItem.query.get(item_id)
        if not item:
            return {'message':'item not found'},404

        item.name=name
        item.description=description
        item.category=category
        item.price=price
        item.image_url=image_url
        if is_available is not None:
            item.is_available=1 if is_available else 0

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
