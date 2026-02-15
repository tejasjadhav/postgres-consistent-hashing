from dataclasses import dataclass
from typing import Optional, Tuple
import psycopg2
import psycopg2.extras
from datetime import datetime
import argparse
from flask import Flask, request, jsonify
import uuid

psycopg2.extras.register_uuid()

argument_parser = argparse.ArgumentParser()
argument_parser.add_argument('--dbhost', type=str, default='localhost')
argument_parser.add_argument('--dbport', type=int, required=True)
argument_parser.add_argument('--port', type=int, required=True)

args = argument_parser.parse_args()

conn = psycopg2.connect(
    database='postgres',
    user='postgres',
    password='postgres',
    host=args.dbhost,
    port=args.dbport,
)

def run_migrations(conn):
    with conn.cursor() as cursor:
        with open('migrations.sql', 'r') as f:
            cursor.execute(f.read())
            conn.commit()


@dataclass
class User(object):
    id: Optional[int]
    uid: uuid.UUID
    first_name: str
    last_name: str
    location: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


def create_user(conn, user: User) -> Optional[User]:
    with conn.cursor() as cursor:
        created_at = datetime.now()
        updated_at = datetime.now()

        cursor.execute(
            'INSERT INTO users (uid, first_name, last_name, location, created_at, updated_at) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id',
            (user.uid, user.first_name, user.last_name, user.location, created_at, updated_at)
        )
        conn.commit()

        row = cursor.fetchone()

        if not row:
            return None

        return User(
            id=row[0],
            uid=user.uid,
            first_name=user.first_name,
            last_name=user.last_name,
            location=user.location,
            created_at=created_at,
            updated_at=updated_at,
        )


def update_user(conn, user: User) -> Optional[User]:
    with conn.cursor() as cursor:
        updated_at = datetime.now()

        cursor.execute(
            'UPDATE users SET first_name = %s, last_name = %s, location = %s, updated_at = %s WHERE uid = %s',
            (user.first_name, user.last_name, user.location, updated_at, user.uid)
        )
        conn.commit()

        return User(
            id=user.id,
            uid=user.uid,
            first_name=user.first_name,
            last_name=user.last_name,
            location=user.location,
            created_at=user.created_at,
            updated_at=updated_at,
        )


def delete_user(conn, user: User):
    with conn.cursor() as cursor:
        cursor.execute(
            'DELETE FROM users WHERE uid = %s',
            (user.uid,)
        )
        conn.commit()

def get_user(conn, uid: uuid.UUID) -> Optional[User]:
    with conn.cursor() as cursor:
        cursor.execute(
            'SELECT id, uid, first_name, last_name, location, created_at, updated_at FROM users WHERE uid = %s',
            (uid,)
        )
        row = cursor.fetchone()

        if not row:
            return None

        return User(
            id=row[0],
            uid=row[1],
            first_name=row[2],
            last_name=row[3],
            location=row[4],
            created_at=row[5],
            updated_at=row[6],
        )

def get_users(conn) -> list[User]:
    with conn.cursor() as cursor:
        cursor.execute(
            'SELECT id, uid, first_name, last_name, location, created_at, updated_at FROM users'
        )
        rows = cursor.fetchall()
        return [
            User(
                id=row[0],
                uid=row[1],
                first_name=row[2],
                last_name=row[3],
                location=row[4],
                created_at=row[5],
                updated_at=row[6],
            )
            for row in rows
        ]


app = Flask(__name__)

@app.route('/users', methods=['GET'])
def get_users_route():
    return jsonify([user.__dict__ for user in get_users(conn)])

@app.route('/users/<string:user_id>', methods=['GET'])
def get_user_route(user_id: str):
    uid = uuid.UUID(user_id)
    user = get_user(conn, uid)

    if not user:
        return 'User not found', 404
    return jsonify(user.__dict__)

@app.route('/users', methods=['POST'])
def create_user_route():
    user = User(
        id=None,
        uid=uuid.UUID(request.json['uid']),
        first_name=request.json['first_name'],
        last_name=request.json['last_name'],
        location=request.json['location'],
    )
    created_user = create_user(conn, user)
    return jsonify(created_user.__dict__)

@app.route('/users/<string:user_id>', methods=['PUT'])
def update_user_route(user_id: str):
    uid = uuid.UUID(user_id)
    user = get_user(conn, uid)
    if not user:
        return 'User not found', 404

    user.first_name = request.json['first_name']
    user.last_name = request.json['last_name']
    user.location = request.json['location']

    updated_user = update_user(conn, user)

    return jsonify(updated_user.__dict__)

@app.route('/users/<string:user_id>', methods=['DELETE'])
def delete_user_route(user_id: str):
    uid = uuid.UUID(user_id)
    user = get_user(conn, uid)
    if not user:
        return 'User not found', 404

    delete_user(conn, user)
    return jsonify(user.__dict__)

if __name__ == '__main__':
    run_migrations(conn)
    app.run(host='localhost', port=args.port, debug=True)
