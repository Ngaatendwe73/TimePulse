from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import datetime, date
from .models import db, User, ClockRecord, LeaveRequest, Timesheet

manager = Blueprint('manager', __name__)


def manager_required(f):
    """Decorator to restrict access to managers only."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'manager':
            flash('Access denied. Managers only.', 'danger')
            return redirect(url_for('employee.dashboard'))
        return f(*args, **kwargs)
    return decorated


@manager.route('/manager/dashboard')
@login_required
@manager_required
def dashboard():
    today = date.today()

    # Team clock-in status
    employees = User.query.filter_by(role='employee').all()
    team_status = []
    for emp in employees:
        record = ClockRecord.query.filter_by(
            user_id=emp.id, date=today
        ).first()
        team_status.append({
            'user': emp,
            'clocked_in': record and record.clock_in and not record.clock_out,
            'today_hours': record.hours_worked if record and record.clock_out else 0.0
        })

    # Pending counts
    pending_timesheets = Timesheet.query.filter_by(status='submitted').count()
    pending_leaves     = LeaveRequest.query.filter_by(status='pending').count()

    return render_template('manager.html',
        team_status=team_status,
        pending_timesheets=pending_timesheets,
        pending_leaves=pending_leaves,
        active_tab='team'
    )


@manager.route('/manager/timesheets')
@login_required
@manager_required
def timesheets():
    pending = Timesheet.query.filter_by(status='submitted').order_by(
        Timesheet.submitted_on.desc()
    ).all()
    return render_template('manager.html',
        pending_timesheets_list=pending,
        pending_timesheets=len(pending),
        pending_leaves=LeaveRequest.query.filter_by(status='pending').count(),
        active_tab='timesheets'
    )


@manager.route('/manager/timesheet/<int:ts_id>/approve', methods=['POST'])
@login_required
@manager_required
def approve_timesheet(ts_id):
    ts = Timesheet.query.get_or_404(ts_id)
    ts.status      = 'approved'
    ts.reviewed_on = datetime.utcnow()
    ts.manager_comment = request.form.get('comment', '')
    db.session.commit()
    flash(f'Timesheet approved for {ts.user.full_name}.', 'success')
    return redirect(url_for('manager.timesheets'))


@manager.route('/manager/timesheet/<int:ts_id>/reject', methods=['POST'])
@login_required
@manager_required
def reject_timesheet(ts_id):
    ts = Timesheet.query.get_or_404(ts_id)
    ts.status      = 'rejected'
    ts.reviewed_on = datetime.utcnow()
    ts.manager_comment = request.form.get('comment', '')
    db.session.commit()
    flash(f'Timesheet rejected for {ts.user.full_name}.', 'warning')
    return redirect(url_for('manager.timesheets'))


@manager.route('/manager/leaves')
@login_required
@manager_required
def leaves():
    pending = LeaveRequest.query.filter_by(status='pending').order_by(
        LeaveRequest.applied_on.desc()
    ).all()
    return render_template('manager.html',
        pending_leaves_list=pending,
        pending_timesheets=Timesheet.query.filter_by(status='submitted').count(),
        pending_leaves=len(pending),
        active_tab='leaves'
    )


@manager.route('/manager/leave/<int:leave_id>/approve', methods=['POST'])
@login_required
@manager_required
def approve_leave(leave_id):
    leave = LeaveRequest.query.get_or_404(leave_id)
    leave.status      = 'approved'
    leave.reviewed_on = datetime.utcnow()
    leave.manager_comment = request.form.get('comment', '')

    # Deduct from balance
    user = leave.user
    if leave.leave_type == 'Annual leave':
        user.annual_leave_balance = max(0, user.annual_leave_balance - leave.days)
    elif leave.leave_type == 'Sick leave':
        user.sick_leave_balance = max(0, user.sick_leave_balance - leave.days)

    db.session.commit()
    flash(f'Leave approved for {leave.user.full_name}.', 'success')
    return redirect(url_for('manager.leaves'))


@manager.route('/manager/leave/<int:leave_id>/reject', methods=['POST'])
@login_required
@manager_required
def reject_leave(leave_id):
    leave = LeaveRequest.query.get_or_404(leave_id)
    leave.status      = 'rejected'
    leave.reviewed_on = datetime.utcnow()
    leave.manager_comment = request.form.get('comment', '')
    db.session.commit()
    flash(f'Leave rejected for {leave.user.full_name}.', 'warning')
    return redirect(url_for('manager.leaves'))


@manager.route('/manager/employees')
@login_required
@manager_required
def employees():
    all_employees = User.query.filter_by(role='employee').all()
    return render_template('manager.html',
        all_employees=all_employees,
        pending_timesheets=Timesheet.query.filter_by(status='submitted').count(),
        pending_leaves=LeaveRequest.query.filter_by(status='pending').count(),
        active_tab='employees'
    )