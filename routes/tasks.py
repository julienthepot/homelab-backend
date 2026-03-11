"""Task routes for shared household task management."""

from datetime import date, datetime
from typing import Any

from flask import Blueprint, jsonify, request
from sqlalchemy import func

from db import get_db_session
from models import Task


tasks_bp = Blueprint('tasks', __name__, url_prefix='/api/tasks')

VALID_PRIORITIES = {'low', 'medium', 'high', 'urgent'}
VALID_RECURRENCES = {'none', 'daily', 'weekly', 'monthly'}


def parse_datetime(value: str | None) -> datetime | None:
    """Parse ISO datetime input into a Python datetime object."""
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo:
            return parsed.astimezone().replace(tzinfo=None)
        return parsed
    except ValueError as error:
        raise ValueError('Invalid datetime format, expected ISO-8601') from error


def months_between(start: date, end: date) -> int:
    """Return whole month difference between two dates."""
    return (end.year - start.year) * 12 + (end.month - start.month)


def is_periodic_due_on(task: Task, target_day: date) -> bool:
    """Compute whether a periodic task is due for the target date."""
    if task.recurrence_type == 'none':
        return True

    anchor = task.recurrence_anchor_date
    if not anchor:
        if task.due_at:
            anchor = task.due_at.date()
        else:
            anchor = task.created_at.date()

    if target_day < anchor:
        return False

    interval = max(1, task.recurrence_interval)

    if task.recurrence_type == 'daily':
        return (target_day - anchor).days % interval == 0

    if task.recurrence_type == 'weekly':
        if target_day.weekday() != anchor.weekday():
            return False
        return ((target_day - anchor).days // 7) % interval == 0

    if task.recurrence_type == 'monthly':
        if target_day.day != anchor.day:
            return False
        return months_between(anchor, target_day) % interval == 0

    return False


def is_done_today(task: Task, today: date) -> bool:
    """Return completion status for display and toggling."""
    if task.recurrence_type == 'none':
        return bool(task.is_completed)

    if not is_periodic_due_on(task, today):
        return False

    if not task.last_completed_at:
        return False

    return task.last_completed_at.date() == today


def serialize_task(task: Task) -> dict[str, Any]:
    """Serialize task for frontend consumption."""
    today = date.today()
    return {
        'id': task.id,
        'title': task.title,
        'priority': task.priority,
        'due_at': task.due_at.isoformat() if task.due_at else None,
        'position': task.position,
        'category': task.category,
        'recurrence_type': task.recurrence_type,
        'recurrence_interval': task.recurrence_interval,
        'done': is_done_today(task, today),
        'is_due_today': is_periodic_due_on(task, today),
        'is_periodic': task.recurrence_type != 'none',
        'last_completed_at': task.last_completed_at.isoformat() if task.last_completed_at else None,
        'created_at': task.created_at.isoformat(),
        'updated_at': task.updated_at.isoformat(),
    }


def normalize_payload(data: dict[str, Any], partial: bool = False) -> dict[str, Any]:
    """Validate and normalize incoming task payload."""
    normalized: dict[str, Any] = {}

    if not partial or 'title' in data:
        title = (data.get('title') or '').strip()
        if not title:
            raise ValueError('Title is required')
        normalized['title'] = title

    if 'priority' in data or not partial:
        priority = (data.get('priority') or 'medium').strip().lower()
        if priority not in VALID_PRIORITIES:
            raise ValueError('Invalid priority')
        normalized['priority'] = priority

    if 'due_at' in data or not partial:
        normalized['due_at'] = parse_datetime(data.get('due_at'))

    if 'category' in data or not partial:
        category = data.get('category')
        if category is not None:
            category = category.strip()[:64]
        normalized['category'] = category or None

    if 'recurrence_type' in data or not partial:
        recurrence_type = (data.get('recurrence_type') or 'none').strip().lower()
        if recurrence_type not in VALID_RECURRENCES:
            raise ValueError('Invalid recurrence_type')
        normalized['recurrence_type'] = recurrence_type

    if 'recurrence_interval' in data or not partial:
        interval_raw = data.get('recurrence_interval', 1)
        try:
            interval = int(interval_raw)
        except (TypeError, ValueError) as error:
            raise ValueError('recurrence_interval must be an integer') from error
        if interval < 1:
            raise ValueError('recurrence_interval must be >= 1')
        normalized['recurrence_interval'] = interval

    return normalized


@tasks_bp.route('', methods=['GET'])
def get_tasks():
    """Return all active tasks shared by the household."""
    with get_db_session() as db:
        tasks = (
            db.query(Task)
            .filter(Task.is_active.is_(True))
            .order_by(Task.position.asc(), Task.created_at.desc())
            .all()
        )
        return jsonify({'tasks': [serialize_task(task) for task in tasks]}), 200


@tasks_bp.route('/categories', methods=['GET'])
def get_categories():
    """Return known categories based on existing tasks."""
    with get_db_session() as db:
        rows = (
            db.query(Task.category)
            .filter(Task.is_active.is_(True), Task.category.is_not(None), Task.category != '')
            .group_by(Task.category)
            .order_by(func.lower(Task.category))
            .all()
        )
        return jsonify({'categories': [row[0] for row in rows]}), 200


@tasks_bp.route('', methods=['POST'])
def create_task():
    """Create a new shared task."""
    data = request.get_json() or {}

    try:
        payload = normalize_payload(data, partial=False)
    except ValueError as error:
        return jsonify({'error': str(error)}), 400

    with get_db_session() as db:
        max_position = db.query(func.max(Task.position)).filter(Task.is_active.is_(True)).scalar()
        next_position = (max_position or 0) + 1

        task = Task(
            title=payload['title'],
            priority=payload['priority'],
            due_at=payload['due_at'],
            position=next_position,
            category=payload['category'],
            recurrence_type=payload['recurrence_type'],
            recurrence_interval=payload['recurrence_interval'],
            recurrence_anchor_date=(payload['due_at'].date() if payload['due_at'] else date.today()),
            is_completed=False,
            is_active=True,
        )

        db.add(task)
        db.flush()
        db.refresh(task)

        return jsonify({'task': serialize_task(task)}), 201


@tasks_bp.route('/<task_id>', methods=['PATCH'])
def update_task(task_id: str):
    """Update editable task fields."""
    data = request.get_json() or {}

    try:
        payload = normalize_payload(data, partial=True)
    except ValueError as error:
        return jsonify({'error': str(error)}), 400

    with get_db_session() as db:
        task = db.query(Task).filter(Task.id == task_id, Task.is_active.is_(True)).first()
        if not task:
            return jsonify({'error': 'Task not found'}), 404

        for key, value in payload.items():
            setattr(task, key, value)

        if payload.get('recurrence_type') and payload['recurrence_type'] != 'none':
            task.is_completed = False
            if 'due_at' in payload and payload['due_at']:
                task.recurrence_anchor_date = payload['due_at'].date()
            elif not task.recurrence_anchor_date:
                task.recurrence_anchor_date = date.today()
        elif payload.get('recurrence_type') == 'none' and task.recurrence_anchor_date is None:
            task.recurrence_anchor_date = date.today()

        task.updated_at = datetime.utcnow()
        db.add(task)
        db.flush()
        db.refresh(task)

        return jsonify({'task': serialize_task(task)}), 200


@tasks_bp.route('/<task_id>/complete', methods=['POST'])
def complete_task(task_id: str):
    """Complete or uncomplete a task."""
    data = request.get_json() or {}
    done = bool(data.get('done', True))

    with get_db_session() as db:
        task = db.query(Task).filter(Task.id == task_id, Task.is_active.is_(True)).first()
        if not task:
            return jsonify({'error': 'Task not found'}), 404

        now = datetime.utcnow()
        if task.recurrence_type == 'none':
            task.is_completed = done
            task.last_completed_at = now if done else None
        else:
            task.is_completed = False
            task.last_completed_at = now if done else None

        task.updated_at = now
        db.add(task)
        db.flush()
        db.refresh(task)

        return jsonify({'task': serialize_task(task)}), 200


@tasks_bp.route('/reorder', methods=['PATCH'])
def reorder_tasks():
    """Update tasks ordering in a single request."""
    data = request.get_json() or {}
    ids = data.get('ids')

    if not isinstance(ids, list) or not ids:
        return jsonify({'error': 'ids must be a non-empty list'}), 400

    with get_db_session() as db:
        tasks = db.query(Task).filter(Task.id.in_(ids), Task.is_active.is_(True)).all()
        task_map = {task.id: task for task in tasks}

        missing = [task_id for task_id in ids if task_id not in task_map]
        if missing:
            return jsonify({'error': 'Some tasks were not found', 'missing': missing}), 400

        for index, task_id in enumerate(ids, start=1):
            task = task_map[task_id]
            task.position = index
            task.updated_at = datetime.utcnow()
            db.add(task)

        updated = (
            db.query(Task)
            .filter(Task.is_active.is_(True))
            .order_by(Task.position.asc(), Task.created_at.desc())
            .all()
        )
        return jsonify({'tasks': [serialize_task(task) for task in updated]}), 200


@tasks_bp.route('/<task_id>', methods=['DELETE'])
def delete_task(task_id: str):
    """Delete a task permanently."""
    with get_db_session() as db:
        task = db.query(Task).filter(Task.id == task_id, Task.is_active.is_(True)).first()
        if not task:
            return jsonify({'error': 'Task not found'}), 404

        db.delete(task)
        return jsonify({'success': True}), 200


@tasks_bp.route('', methods=['DELETE'])
def clear_tasks():
    """Remove all shared tasks."""
    with get_db_session() as db:
        db.query(Task).delete(synchronize_session=False)
        return jsonify({'success': True}), 200
