from flask import Blueprint, redirect, request, url_for
from flask_login import login_required, current_user
from app import db
from app.models import Notification

notif_bp = Blueprint('notif', __name__)

@notif_bp.route('/read/<int:notif_id>')
@login_required
def read(notif_id):
    notif = Notification.query.get_or_404(notif_id)
    if notif.user_id == current_user.id:
        notif.is_read = True
        db.session.commit()
    return redirect(notif.link or url_for('auth.login'))

@notif_bp.route('/mark-all-read')
@login_required
def mark_all_read():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    return redirect(request.referrer or '/')