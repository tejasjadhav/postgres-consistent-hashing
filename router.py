from flask import Flask, request, jsonify
import requests
import random
import uuid

HOSTS = (
    'localhost:3001',
    'localhost:3002',
)


def determine_host(key) -> str:
    return HOSTS[hash(key) % len(HOSTS)]


def make_api_call(host, method, path, data=None):
    url = f'http://{host}{path}'

    if method == 'GET':
        return requests.get(url)
    elif method == 'POST':
        return requests.post(url, json=data)
    elif method == 'PUT':
        return requests.put(url, json=data)
    elif method == 'DELETE':
        return requests.delete(url)
    else:
        raise Exception(f'Unsupported method: {method}')


app = Flask(__name__)

@app.route('/users/<int:user_id>', methods=['GET'])
def get_user_route(user_id: int):
    host = determine_host(user_id)

    response = make_api_call(host, 'GET', f'/users/{user_id}')
    return jsonify(response.json()), response.status_code

@app.route('/users', methods=['POST'])
def create_user_route():
    uid = str(uuid.uuid4())
    host = determine_host(uid)

    request.json['uid'] = uid

    response = make_api_call(host, 'POST', '/users', request.json)
    return jsonify(response.json()), response.status_code

@app.route('/users/<int:user_id>', methods=['PUT'])
def update_user_route(user_id: int):
    host = determine_host(user_id)

    response = make_api_call(host, 'PUT', f'/users/{user_id}', request.json)
    return jsonify(response.json()), response.status_code

@app.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user_route(user_id: int):
    host = determine_host(user_id)

    response = make_api_call(host, 'DELETE', f'/users/{user_id}')
    return jsonify(response.json()), response.status_code

if __name__ == '__main__':
    app.run(host='localhost', port=3000, debug=True)
