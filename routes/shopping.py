"""Shopping list routes for shared household items."""

from datetime import datetime
from typing import Any

from flask import Blueprint, jsonify, request
from sqlalchemy import func

from db import get_db_session
from models import ShoppingItem


shopping_bp = Blueprint('shopping', __name__, url_prefix='/api/shopping')


def serialize_shopping_item(item: ShoppingItem) -> dict[str, Any]:
    """Serialize shopping item for frontend consumption."""
    return {
        'id': item.id,
        'title': item.title,
        'done': bool(item.is_completed),
        'position': item.position,
        'created_at': item.created_at.isoformat(),
        'updated_at': item.updated_at.isoformat(),
    }


@shopping_bp.route('', methods=['GET'])
def get_shopping_items():
    """Return all shopping items shared by the household."""
    with get_db_session() as db:
        items = (
            db.query(ShoppingItem)
            .order_by(ShoppingItem.position.asc(), ShoppingItem.created_at.desc())
            .all()
        )
        return jsonify({'items': [serialize_shopping_item(item) for item in items]}), 200


@shopping_bp.route('', methods=['POST'])
def create_shopping_item():
    """Create a new shopping item at the top of the list."""
    data = request.get_json() or {}
    title = (data.get('title') or '').strip()

    if not title:
        return jsonify({'error': 'Title is required'}), 400

    with get_db_session() as db:
        min_position = db.query(func.min(ShoppingItem.position)).scalar()
        next_position = (min_position - 1) if min_position is not None else 1

        item = ShoppingItem(
            title=title[:255],
            position=next_position,
            is_completed=False,
        )

        db.add(item)
        db.flush()
        db.refresh(item)

        return jsonify({'item': serialize_shopping_item(item)}), 201


@shopping_bp.route('/<item_id>/complete', methods=['POST'])
def complete_shopping_item(item_id: str):
    """Toggle shopping item completion state."""
    data = request.get_json() or {}
    done = bool(data.get('done', True))

    with get_db_session() as db:
        item = db.query(ShoppingItem).filter(ShoppingItem.id == item_id).first()
        if not item:
            return jsonify({'error': 'Shopping item not found'}), 404

        item.is_completed = done
        item.updated_at = datetime.utcnow()
        db.add(item)
        db.flush()
        db.refresh(item)

        return jsonify({'item': serialize_shopping_item(item)}), 200


@shopping_bp.route('/<item_id>', methods=['DELETE'])
def delete_shopping_item(item_id: str):
    """Delete one shopping item."""
    with get_db_session() as db:
        item = db.query(ShoppingItem).filter(ShoppingItem.id == item_id).first()
        if not item:
            return jsonify({'error': 'Shopping item not found'}), 404

        db.delete(item)
        return jsonify({'success': True}), 200


@shopping_bp.route('', methods=['DELETE'])
def clear_shopping_items():
    """Remove all shopping items."""
    with get_db_session() as db:
        db.query(ShoppingItem).delete(synchronize_session=False)
        return jsonify({'success': True}), 200