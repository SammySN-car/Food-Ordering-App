"""API regression tests. Run from the repository root: python -m pytest backend/tests"""
import os
import tempfile

import pytest

os.environ['FOOD_DB_PATH'] = os.path.join(tempfile.mkdtemp(), 'test.db')

from backend.run import app  # noqa: E402  (needs the env var first)
from backend.models.models import MenuItem, Order, OrderItem, OrderStatusEvent, Rating, Users  # noqa: E402
from backend.utils.db import db  # noqa: E402


@pytest.fixture()
def client():
    app.config['TESTING'] = True
    with app.app_context():
        for model in (Rating, OrderStatusEvent, OrderItem, Order, MenuItem):
            model.query.delete()
        Users.query.filter(Users.role == 'user').delete()
        db.session.commit()
    return app.test_client()


def login(client, email, password):
    token = client.post('/login', json={'email_id': email, 'password': password}).get_json()['token']
    return {'Authorization': f'Bearer {token}'}


def customer(client, email):
    res = client.post('/register', json={'full_name': email.split('@')[0], 'email_id': email, 'password': 'pw',
                                         'address': '1 Road', 'pincode': 400001})
    assert res.status_code == 201, res.get_json()
    return login(client, email, 'pw')


@pytest.fixture()
def admin(client):
    return login(client, 'ADMIN@gmail.com', 'admin')


def dish(client, admin, name='Paneer Tikka', price=220):
    assert client.post('/admin/add_lot', headers=admin, json={'name': name, 'category': 'starters', 'price': price}).status_code == 201
    return client.get('/admin/home', headers=admin).get_json()['all_items'][-1]['id']


def test_placing_an_order_works_on_both_routes(client, admin):
    item = dish(client, admin)
    user = customer(client, 'a@example.com')
    body = {'items': [{'menu_item_id': item, 'quantity': 2}], 'delivery_address': '1 Road'}
    old = client.post('/user/book/0', headers=user, json=body)  # used to raise TypeError (500)
    assert old.status_code == 201 and old.get_json()['total_amount'] == 440
    assert client.post('/orders', headers=user, json=body).status_code == 201


def test_quantities_are_validated(client, admin):
    item = dish(client, admin)
    user = customer(client, 'a@example.com')
    for quantity in (0, -3, 'two', 99):
        res = client.post('/orders', headers=user, json={'items': [{'menu_item_id': item, 'quantity': quantity}], 'delivery_address': 'x'})
        assert res.status_code == 400, quantity


def test_status_moves_forward_only(client, admin):
    item = dish(client, admin)
    user = customer(client, 'a@example.com')
    order = client.post('/orders', headers=user, json={'items': [{'menu_item_id': item}], 'delivery_address': 'x'}).get_json()['order_id']
    assert client.put(f'/user/release/{order}', headers=admin, json={'status': 'preparing'}).status_code == 200
    assert client.put(f'/admin/orders/{order}/status', headers=admin, json={'status': 'delivered'}).status_code == 200
    assert client.put(f'/admin/orders/{order}/status', headers=admin, json={'status': 'placed'}).status_code == 409


def test_only_the_customer_can_track_and_rate(client, admin):
    item = dish(client, admin)
    owner = customer(client, 'a@example.com')
    other = customer(client, 'b@example.com')
    order = client.post('/orders', headers=owner, json={'items': [{'menu_item_id': item}], 'delivery_address': 'x'}).get_json()['order_id']
    assert client.get(f'/user/track_order/{order}', headers=other).status_code == 404
    assert client.get(f'/user/track_order/{order}', headers=owner).status_code == 200
    client.put(f'/admin/orders/{order}/status', headers=admin, json={'status': 'delivered'})
    assert client.post('/user/add_rating', headers=other, json={'order_id': order, 'rating': 1}).status_code == 404
    assert client.post('/user/add_rating', headers=owner, json={'order_id': order, 'rating': 9}).status_code == 400
    assert client.post('/user/add_rating', headers=owner, json={'order_id': order, 'rating': 5}).status_code == 201


def test_menu_price_is_validated(client, admin):
    assert client.post('/admin/add_lot', headers=admin, json={'name': 'X', 'category': 'starters', 'price': -5}).status_code == 400
    assert client.post('/admin/add_lot', headers=admin, json={'name': 'X', 'category': 'snacks', 'price': 5}).status_code == 400


def test_csv_export_produces_a_file(client, admin):
    item = dish(client, admin)
    user = customer(client, 'a@example.com')
    client.post('/orders', headers=user, json={'items': [{'menu_item_id': item, 'quantity': 1}], 'delivery_address': 'x'})
    name = client.get('/user/export_csv', headers=user).get_json()['file_name']
    res = client.get(f'/user/export_csv/{name}', headers=user)
    assert res.status_code == 200 and b'Paneer Tikka' in res.data
