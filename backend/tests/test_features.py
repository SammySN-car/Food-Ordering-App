"""Tests for the newer API features. Run from the repository root: python -m pytest backend/tests"""
from sqlalchemy import text

from backend.run import app
from backend.tests.test_api import admin, client, customer, dish  # noqa: F401  (fixtures)
from backend.utils.db import db


def test_hot_lookup_columns_are_indexed():
    with app.app_context():
        names = {r[0] for r in db.session.execute(text("SELECT name FROM sqlite_master WHERE type='index'"))}
    assert {'ix_orders_user_id', 'ix_orders_status', 'ix_order_item_order_id', 'ix_rating_order_id'} <= names


def place(client, user, item, quantity=1):
    res = client.post('/orders', headers=user, json={'items': [{'menu_item_id': item, 'quantity': quantity}], 'delivery_address': 'x'})
    assert res.status_code == 201, res.get_json()
    return res.get_json()['order_id']


def test_tracking_shows_when_each_status_was_reached(client, admin):
    user = customer(client, 'a@example.com')
    order = place(client, user, dish(client, admin))
    client.put(f'/admin/orders/{order}/status', headers=admin, json={'status': 'preparing'})
    client.put(f'/admin/orders/{order}/status', headers=admin, json={'status': 'preparing'})  # repeat is not a new step
    client.put(f'/admin/orders/{order}/status', headers=admin, json={'status': 'delivered'})
    body = client.get(f'/user/track_order/{order}', headers=user).get_json()
    assert body['status'] == 'delivered'
    assert [h['status'] for h in body['history']] == ['placed', 'preparing', 'delivered']
    assert all(h['changed_at'] for h in body['history'])
