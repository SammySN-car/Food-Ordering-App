from flask_restful import Resource
from flask import request
from flask_jwt_extended import jwt_required
from backend.utils.db import db
from backend.models.models import MenuItem,OrderItem
from backend.utils.jwt_utils import admin_required
from backend.utils.request_data import json_body,optional_text,text_field
from sqlalchemy import text

CATEGORIES=['starters','main_course','desserts','beverages']
SORTABLE={'name':MenuItem.name,'price':MenuItem.price,'id':MenuItem.id}


def _menu_fields(data):
    """Clean menu-item fields, or (None, error response)."""
    f={k:data.get(k) for k in ('category','price','is_available')}
    f['name']=text_field(data,'name')
    f['description']=optional_text(data,'description')
    f['image_url']=optional_text(data,'image_url')
    if not f['name'] or not f['category'] or f['price'] in (None,''):
        return None,({'message':'require all details'},400)
    if not isinstance(f['category'],str) or f['category'] not in CATEGORIES:
        return None,({'message':'invalid category'},400)
    try:
        f['price']=int(f['price'])
    except (TypeError,ValueError):
        return None,({'message':'price must be a whole number'},400)
    if f['price']<=0:
        return None,({'message':'price must be more than 0'},400)
    return f,None


def _item_dict(item):
    return {k:getattr(item,k) for k in ('id','name','description','category','price','image_url','is_available')}

class AddMenuItem(Resource):
    @jwt_required()
    @admin_required
    def post(self):
        f,error=_menu_fields(json_body())
        if error:
            return error
        item=MenuItem(
            name=f['name'],
            description=f['description'],
            category=f['category'],
            price=f['price'],
            image_url=f['image_url']
        )
        db.session.add(item)
        db.session.commit()

        return {'message':'menu item added successfully'},201

class EditMenuItem(Resource):
    @jwt_required()
    @admin_required
    def put(self,item_id):
        f,error=_menu_fields(json_body())
        if error:
            return error
        item=MenuItem.query.get(item_id)
        if not item:
            return {'message':'item not found'},404

        for k in ('name','description','category','price','image_url'):
            setattr(item,k,f[k])
        if f['is_available'] is not None:
            item.is_available=1 if f['is_available'] else 0

        db.session.commit()
        return {'message':'menu item updated successfully'},200

    @jwt_required()
    @admin_required
    def get(self,item_id):
        item=MenuItem.query.get(item_id)
        if not item:
            return {'message':'item not found'},404
        return {'message':'here are the details','item_details':_item_dict(item)},200

class DeleteMenuItem(Resource):
    @jwt_required()
    @admin_required
    def delete(self,item_id):
        active=text("""
            SELECT COUNT(*) as cnt FROM ORDER_ITEM oi
            JOIN ORDERS o ON oi.order_id=o.id
            WHERE oi.menu_item_id=:mid AND o.status!='delivered'
        """)
        if db.session.execute(active,{'mid':item_id}).scalar()>0:
            return {'message':'Cannot delete because item is in active orders'},409
        obj=MenuItem.query.filter_by(id=item_id).first()
        if not obj:
            return {'message':'item not found'},404
        # Deleting cascades to ORDER_ITEM, which would strip the dish out of past orders and reports.
        if OrderItem.query.filter_by(menu_item_id=item_id).first():
            return {'message':f'{obj.name} is part of past orders, so deleting it would erase it from their '
                               'history. Switch it off instead.'},409
        db.session.delete(obj)
        db.session.commit()
        return {'message':'menu item deleted successfully'},200

class ViewMenu(Resource):
    @jwt_required()
    def get(self):
        args=request.args
        query=MenuItem.query
        category=args.get('category')
        if category:
            if category not in CATEGORIES:
                return {'message':'invalid category'},400
            query=query.filter_by(category=category)
        available=args.get('available')
        if available is not None:
            if available.lower() not in ('1','0','true','false'):
                return {'message':'available must be true or false'},400
            query=query.filter_by(is_available=1 if available.lower() in ('1','true') else 0)
        q=(args.get('q') or '').strip()
        if q:
            pattern=f'%{q}%'
            query=query.filter(MenuItem.name.ilike(pattern)|MenuItem.description.ilike(pattern))
        sort=args.get('sort')
        if sort:
            column=SORTABLE.get(sort.lstrip('-'))
            if column is None:
                return {'message':f"sort must be one of {', '.join(SORTABLE)}, optionally prefixed with -"},400
            query=query.order_by(column.desc() if sort.startswith('-') else column.asc(),MenuItem.id)
        all_items=[_item_dict(i) for i in query.all()]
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
