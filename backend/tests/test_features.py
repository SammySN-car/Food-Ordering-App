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


def test_order_history_can_be_paged_and_filtered(client, admin):
    item = dish(client, admin)
    user = customer(client, 'a@example.com')
    orders = [place(client, user, item) for _ in range(5)]
    client.put(f'/admin/orders/{orders[0]}/status', headers=admin, json={'status': 'delivered'})

    everything = client.get('/user/home', headers=user).get_json()
    assert len(everything['all_orders']) == 5 and 'page' not in everything  # unchanged without ?page

    first = client.get('/user/home?page=1&per_page=2', headers=user).get_json()
    assert [o['id'] for o in first['all_orders']] == orders[:-3:-1]
    assert (first['total'], first['pages']) == (5, 3)
    assert len(client.get('/user/home?page=3&per_page=2', headers=user).get_json()['all_orders']) == 1

    delivered = client.get('/user/home?status=delivered', headers=user).get_json()['all_orders']
    assert [o['id'] for o in delivered] == [orders[0]]
    assert len(client.get('/user/home?status=placed,preparing', headers=admin).get_json()['all_orders']) == 4


def test_bad_paging_and_status_filters_are_rejected(client):
    user = customer(client, 'a@example.com')
    for query in ('page=0', 'page=x', 'per_page=500', 'status=lost'):
        assert client.get(f'/user/home?{query}', headers=user).status_code == 400, query
