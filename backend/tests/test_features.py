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


def test_menu_can_be_filtered_searched_and_sorted(client, admin):
    dish(client, admin, 'Paneer Tikka', 220)
    dish(client, admin, 'Masala Chai', 40)
    soup = dish(client, admin, 'Tomato Soup', 120)
    client.put(f'/admin/toggle_availability/{soup}', headers=admin)
    client.post('/admin/add_lot', headers=admin, json={'name': 'Kulfi', 'category': 'desserts', 'price': 90, 'description': 'saffron'})
    user = customer(client, 'a@example.com')

    def names(query):
        res = client.get(f'/admin/home?{query}', headers=user)
        assert res.status_code == 200, res.get_json()
        return [i['name'] for i in res.get_json()['all_items']]

    assert len(names('')) == 4
    assert names('category=desserts') == ['Kulfi']
    assert 'Tomato Soup' not in names('available=true') and names('available=0') == ['Tomato Soup']
    assert names('q=chai') == ['Masala Chai'] and names('q=SAFFRON') == ['Kulfi']
    assert names('sort=price') == ['Masala Chai', 'Kulfi', 'Tomato Soup', 'Paneer Tikka']
    assert names('sort=-price&category=starters&available=1') == ['Paneer Tikka', 'Masala Chai']


def test_bad_menu_filters_are_rejected(client, admin):
    for query in ('category=snacks', 'available=maybe', 'sort=calories'):
        assert client.get(f'/admin/home?{query}', headers=admin).status_code == 400, query


def test_admin_sees_registered_users_with_their_totals(client, admin):
    item = dish(client, admin, price=100)
    alice = customer(client, 'alice@example.com')
    customer(client, 'bob@example.com')
    delivered = place(client, alice, item, 2)
    place(client, alice, item)
    client.put(f'/admin/orders/{delivered}/status', headers=admin, json={'status': 'delivered'})

    res = client.get('/admin/users', headers=admin)
    assert res.status_code == 200
    users = {u['email_id']: u for u in res.get_json()['users']}
    assert set(users) == {'alice@example.com', 'bob@example.com'}  # the admin is not listed
    assert (users['alice@example.com']['order_count'], users['alice@example.com']['total_spent']) == (2, 200)
    assert (users['bob@example.com']['order_count'], users['bob@example.com']['total_spent']) == (0, 0)
    assert all('password' not in u for u in users.values())

    found = client.get('/admin/users?q=BOB', headers=admin).get_json()['users']
    assert [u['email_id'] for u in found] == ['bob@example.com']
    paged = client.get('/admin/users?page=2&per_page=1', headers=admin).get_json()
    assert paged['total'] == 2 and [u['email_id'] for u in paged['users']] == ['bob@example.com']


def test_only_the_admin_can_list_users(client):
    user = customer(client, 'a@example.com')
    assert client.get('/admin/users', headers=user).status_code == 403
    assert client.get('/admin/users').status_code == 401


def test_registration_validates_email_and_pincode(client):
    base = {'full_name': 'A', 'password': 'pw', 'address': '1 Road', 'pincode': 400001}
    assert client.post('/register', json={**base, 'email_id': 'not-an-email'}).status_code == 400
    assert client.post('/register', json={**base, 'email_id': 'a@example.com', 'pincode': 'abc'}).status_code == 400
    assert client.post('/register', data='null', content_type='application/json').status_code == 400
    assert client.post('/register', json={**base, 'email_id': 'a@example.com'}).status_code == 201
    assert client.post('/register', json={**base, 'email_id': 'A@Example.com'}).status_code == 409


def test_login_ignores_email_case(client):
    customer(client, 'case@example.com')
    assert client.post('/login', json={'email_id': 'CASE@example.com', 'password': 'pw'}).status_code == 200
    assert client.post('/login', json={'email_id': 'admin@gmail.com', 'password': 'admin'}).status_code == 200


def test_repeated_failed_logins_are_throttled(client):
    customer(client, 'locked@example.com')
    wrong = {'email_id': 'locked@example.com', 'password': 'nope'}
    for _ in range(5):
        assert client.post('/login', json=wrong).status_code == 401
    blocked = client.post('/login', json={'email_id': 'locked@example.com', 'password': 'pw'})
    assert blocked.status_code == 429 and int(blocked.headers['Retry-After']) > 0
    assert client.post('/login', json={'email_id': 'other@example.com', 'password': 'x'}).status_code == 401  # others unaffected


def test_health_needs_no_login(client):
    res = client.get('/health')
    assert res.status_code == 200 and res.get_json() == {'status': 'ok', 'database': 'ok'}
