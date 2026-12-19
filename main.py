import io
import time
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from flask_login import login_required, current_user
from flask import Blueprint, request, send_file, jsonify

# try:
#     from .models import Workout
#     from . import db
# except ImportError:
#     from models import Workout
#     from __init__ import db

from __init__ import get_azure_db_connection

capacity = 10
generation_rate = 2
consume_rate = 1
last_refill = time.time()

main = Blueprint("main", __name__)

def check_rate_limit() -> bool:
    global capacity, generation_rate, consume_rate, last_refill
    
    if not capacity == 10:
        time_elapsed = time.time() - last_refill
        capacity += int(generation_rate * time_elapsed)
        capacity = min(capacity, 10)
        last_refill = time.time()

    if not capacity < 1:
        capacity -= 1
        return True
    
    return False

def parse_workout_count(value):
    if isinstance(value, bool):
        raise ValueError("Count must be a non-negative integer")
    try:
        count = int(value)
    except (TypeError, ValueError):
        raise ValueError("Count must be a non-negative integer") from None
    if count < 0 or (isinstance(value, float) and not value.is_integer()):
        raise ValueError("Count must be a non-negative integer")
    return count

@main.route('/')
def home():
    return redirect("http://172.198.52.54:7010")

@main.route('/api/profile')
def profile():
    if not current_user.is_authenticated:
        return jsonify({"message": "Not authenticated"}), 401

    return jsonify({"user": {"id": current_user.id, "name": current_user.name, "email": current_user.email}}), 200

@main.route('/api/workouts', methods=['GET', 'POST'])
@login_required
def workouts():
    conn = get_azure_db_connection()
    cursor = conn.cursor()
    
    if request.method == 'GET':
        print(f"current_user from /api/workouts: {current_user.id, current_user.name, current_user.email}")
        page = request.args.get('page', 1, type=int)
        if page < 1:
            return jsonify({"message": "Page must be a positive integer"}), 400
        
        per_page = 10
        offset = (page-1)*per_page

        total = cursor.execute(
            "SELECT COUNT(*) FROM Workout WHERE user_id = ?",
            (current_user.id,),
        ).fetchone()[0]
        workouts = cursor.execute("SELECT * FROM Workout WHERE user_id = ? ORDER BY date_posted ASC, id ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY", (current_user.id, offset, per_page)).fetchall()
        print(f"\nworkouts: {workouts}")

        # workouts = Workout.query.filter_by(author=current_user).order_by(
        #     Workout.date_posted.desc(), Workout.id.desc()
        # ).paginate(page=page, per_page=10, error_out=False)
        
        return jsonify({
            "workouts": [
                {
                    "id": workout[0],
                    "count": workout[1],
                    "comment": workout[2],
                    "date_posted": workout[3],
                }
                for workout in workouts
            ],
            "page": page,
            "pages": (total + per_page - 1) // per_page,
            "total": total,
        }), 200

    data = request.get_json(silent=True)
    print(f"\ndata from add_workout: {data}")

    if data is None:
        data = request.form
    if not hasattr(data, 'get'):
        return jsonify({"message": "A workout object is required"}), 400

    try:
        count = parse_workout_count(data.get('count'))
        print(f"\ncount: {count}")
    except ValueError as error:
        return jsonify({"message": str(error)}), 400

    comment = data.get('comment', '')
    print(f"comment: {comment}")
    if not isinstance(comment, str):
        return jsonify({"message": "Comment must be text"}), 400

    if not check_rate_limit():
        return jsonify({"message": "Request blocked due to rate limit"}), 403

    new_workout = cursor.execute("INSERT INTO Workout (user_id, count, comment) OUTPUT INSERTED.id, INSERTED.user_id, INSERTED.count, INSERTED.comment VALUES (?, ?, ?)", (current_user.id, count, comment)).fetchone()
    print(f"\nnew_workout after inserted: {new_workout}")
    conn.commit()
    # workout = Workout(author=current_user, count=count, comment=comment)
    # db.session.add(workout)
    # db.session.commit()

    return jsonify({
        "message": "Workout created successfully",
        "workout": {
            "id": new_workout[0],
            "count": new_workout[2],
            "comment": new_workout[3]
        },
    }), 201

@main.route('/api/plotGraph', methods=['GET'])
@login_required
def plot_graph():
    conn = get_azure_db_connection()
    cursor = conn.cursor()

    workouts = cursor.execute(
        "SELECT [count], date_posted FROM Workout WHERE user_id = ? ORDER BY date_posted ASC, id ASC",
        (current_user.id,),
    ).fetchall()

    if not workouts:
        return jsonify({"message": "No workouts available to plot"}), 404

    fig, ax = plt.subplots()
    ax.plot(
        [workout[1] for workout in workouts],
        [workout[0] for workout in workouts],
        marker='o',
    )
    ax.set_xlabel('Date of Workout', labelpad=20)
    ax.set_ylabel('Workout Count', labelpad=20)
    fig.autofmt_xdate()

    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)

    return send_file(buf, mimetype='image/png', as_attachment=False, download_name='workout_plot.png')

@main.route('/api/workouts/<int:workout_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
def workout_detail(workout_id):
    conn = get_azure_db_connection()
    cursor = conn.cursor()
    workout = cursor.execute(
        "SELECT id, [count], comment, date_posted FROM Workout WHERE id = ? AND user_id = ?",
        (workout_id, current_user.id),
    ).fetchone()

    if workout is None:
        return jsonify({"message": "Workout not found"}), 404

    if request.method == 'GET':
        return jsonify({"workout": {"id": workout[0], "count": workout[1], "comment": workout[2], "date_posted": workout[3].isoformat()}}), 200

    if request.method == 'PUT':
        data = request.get_json(silent=True) or request.form
        if not hasattr(data, 'get'):
            return jsonify({"message": "A workout object is required"}), 400
        count = data.get('count')
        comment = data.get('comment')

        if count is not None:
            try:
                count = parse_workout_count(count)
            except ValueError as error:
                return jsonify({"message": str(error)}), 400
        else:
            count = workout[1]
        if comment is not None:
            if not isinstance(comment, str):
                return jsonify({"message": "Comment must be text"}), 400
        else:
            comment = workout[2]

        cursor.execute(
            "UPDATE Workout SET [count] = ?, comment = ? WHERE id = ? AND user_id = ?",
            (count, comment, workout_id, current_user.id),
        )
        conn.commit()
        return jsonify({
            "message": "Workout updated successfully",
            "workout": {
                "id": workout[0],
                "count": count,
                "comment": comment,
                "date_posted": workout[3].isoformat(),
            },
        }), 200

    cursor.execute(
        "DELETE FROM Workout WHERE id = ? AND user_id = ?",
        (workout_id, current_user.id),
    )
    conn.commit()
    return jsonify({"message": "Workout deleted successfully"}), 200


@main.route('/api/deleteUser', methods=['DELETE'])
@login_required
def delete_user():
    conn = get_azure_db_connection()
    cursor = conn.cursor()

    try:
        user_id = cursor.execute("SELECT id FROM [User] where id = ?", (current_user.id)).fetchone()
        print(f"\nuser_id: {user_id}")
        if not user_id:
            return jsonify({"message":"User not found"}), 404
        
        cursor.execute("DELETE FROM [User] WHERE id = ?", (user_id))
        conn.commit()
        print(f"User Account deleted successfully: ({current_user.id}, {current_user.name})")
        return jsonify({"message":"User Account deleted successfully"}), 200
    
    except Exception as e:
        print(f"Error occurred while deleting user: {e}")
        return jsonify({"message":f"Failed to delete User: {current_user.name}"}), 500