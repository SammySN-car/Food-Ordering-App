"""Regression tests for crashes and data-loss bugs. Run from the repository root: python -m pytest backend/tests"""
import pytest

from backend.tests.test_api import admin, client, customer, dish  # noqa: F401  (fixtures)

BAD_BODIES = [
    ['a', 'list'],
    'just a string',
    {'full_name': 7, 'email_id': ['x'], 'password': 123, 'address': {}, 'pincode': 1},
]


@pytest.mark.parametrize('body', BAD_BODIES)
def test_odd_json_bodies_are_rejected_not_crashed(client, admin, body):
    # Each of these used to raise AttributeError/TypeError inside the view and return a 500.
    user = customer(client, 'a@example.com')
    for path, headers in [('/register', None), ('/login', None), ('/admin/add_lot', admin),
                          ('/orders', user), ('/user/add_rating', user)]:
        res = client.post(path, headers=headers, json=body)
        assert res.status_code == 400, (path, body, res.status_code)


def test_non_json_body_is_a_400(client):
    res = client.post('/register', data='full_name=x', content_type='application/x-www-form-urlencoded')
    assert res.status_code == 400


def test_non_string_name_and_address_fields(client, admin):
    assert client.post('/admin/add_lot', headers=admin,
                       json={'name': 5, 'category': 'starters', 'price': 10}).status_code == 400
    assert client.post('/admin/add_lot', headers=admin,
                       json={'name': 'X', 'category': ['starters'], 'price': 10}).status_code == 400
    user = customer(client, 'a@example.com')
    item = dish(client, admin)
    res = client.post('/orders', headers=user, json={'items': [{'menu_item_id': item}], 'delivery_address': 42})
    assert res.status_code == 400
    assert client.post('/user/add_rating', headers=user, json={'order_id': 'abc', 'rating': 3}).status_code == 400


def test_status_update_with_odd_body(client, admin):
    user = customer(client, 'a@example.com')
    item = dish(client, admin)
    order = client.post('/orders', headers=user,
                        json={'items': [{'menu_item_id': item}], 'delivery_address': 'x'}).get_json()['order_id']
    for body in (['preparing'], {'status': ['preparing']}):
        assert client.put(f'/admin/orders/{order}/status', headers=admin, json=body).status_code == 400
