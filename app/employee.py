from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date
from .models import db, ClockRecord, Task, LeaveRequest, Timesheet

employee = Blueprint('employee', __name__)


@employee.route('/dashboard')
@login_required
def dashboard():
    today = date.today()

    # Get today's clock record
    clock_record = ClockRecord.query.filter_by(
        user_id=current_user.id, date=today
    ).first()

    # Calculate today's hours
    today_hours = 0.0
    if clock_record and clock_record.clock_out:
        today_hours = clock_record.hours_worked
    elif clock_record and clock_record.clock_in:
        diff = datetime.utcnow() - clock_record.clock_in
        today_hours = round(diff.total_seconds() / 3600, 2)

    # Get this week's records
    from datetime import timedelta
    week_start = today - timedelta(days=today.weekday())
    week_records = ClockRecord.query.filter(
        ClockRecord.user_id == current_user.id,
        ClockRecord.date >= week_start
    ).all()
    week_hours = sum(r.hours_worked for r in week_records)

    # Pending leave requests
    pending_leaves = LeaveRequest.query.filter_by(
        user_id=current_user.id, status='pending'
    ).count()

    return render_template('dashboard.html',
        clock_record=clock_record,
        today_hours=round(today_hours, 2),
        week_hours=round(week_hours, 2),
        pending_leaves=pending_leaves,
        today=today
    )


@employee.route('/clock-in', methods=['POST'])
@login_required
def clock_in():
    today = date.today()
    existing = ClockRecord.query.filter_by(
        user_id=current_user.id, date=today
    ).first()

    if existing and existing.clock_in:
        flash('You have already clocked in today.', 'warning')
        return redirect(url_for('employee.dashboard'))

    record = ClockRecord(
        user_id=current_user.id,
        clock_in=datetime.utcnow(),
        date=today
    )
    db.session.add(record)
    db.session.commit()
    flash('Clocked in successfully!', 'success')
    return redirect(url_for('employee.dashboard'))


@employee.route('/clock-out', methods=['POST'])
@login_required
def clock_out():
    today = date.today()
    record = ClockRecord.query.filter_by(
        user_id=current_user.id, date=today
    ).first()

    if not record or not record.clock_in:
        flash('You have not clocked in today.', 'warning')
        return redirect(url_for('employee.dashboard'))

    if record.clock_out:
        flash('You have already clocked out today.', 'warning')
        return redirect(url_for('employee.dashboard'))

    record.clock_out = datetime.utcnow()
    diff = record.clock_out - record.clock_in
    record.hours_worked = round(diff.total_seconds() / 3600, 2)
    db.session.commit()
    flash(f'Clocked out successfully! Hours worked: {record.hours_worked}', 'success')
    return redirect(url_for('employee.dashboard'))


@employee.route('/timesheet')
@login_required
def timesheet():
    from datetime import timedelta
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end   = week_start + timedelta(days=6)

    records = ClockRecord.query.filter(
        ClockRecord.user_id == current_user.id,
        ClockRecord.date >= week_start,
        ClockRecord.date <= week_end
    ).order_by(ClockRecord.date).all()

    submitted = Timesheet.query.filter(
        Timesheet.user_id == current_user.id,
        Timesheet.period_start == week_start
    ).first()

    return render_template('timesheet.html',
        records=records,
        week_start=week_start,
        week_end=week_end,
        submitted=submitted
    )


@employee.route('/timesheet/submit', methods=['POST'])
@login_required
def submit_timesheet():
    from datetime import timedelta
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end   = week_start + timedelta(days=6)

    existing = Timesheet.query.filter_by(
        user_id=current_user.id,
        period_start=week_start
    ).first()

    if existing:
        flash('Timesheet for this week already submitted.', 'warning')
        return redirect(url_for('employee.timesheet'))

    records = ClockRecord.query.filter(
        ClockRecord.user_id == current_user.id,
        ClockRecord.date >= week_start,
        ClockRecord.date <= week_end
    ).all()

    total_hours = sum(r.hours_worked for r in records)

    ts = Timesheet(
        user_id=current_user.id,
        period_start=week_start,
        period_end=week_end,
        total_hours=round(total_hours, 2),
        status='submitted',
        submitted_on=datetime.utcnow()
    )
    db.session.add(ts)
    db.session.commit()
    flash('Timesheet submitted for manager approval!', 'success')
    return redirect(url_for('employee.timesheet'))


@employee.route('/tasks', methods=['GET', 'POST'])
@login_required
def tasks():
    today = date.today()

    if request.method == 'POST':
        task_names    = request.form.getlist('task_name')
        task_projects = request.form.getlist('task_project')
        task_hours    = request.form.getlist('task_hours')

        # Delete today's existing tasks and re-save
        Task.query.filter_by(user_id=current_user.id, date=today).delete()

        for name, project, hours in zip(task_names, task_projects, task_hours):
            if name.strip():
                task = Task(
                    user_id=current_user.id,
                    date=today,
                    name=name.strip(),
                    project=project.strip(),
                    hours=float(hours) if hours else 0.0
                )
                db.session.add(task)

        db.session.commit()
        flash('Tasks saved successfully!', 'success')
        return redirect(url_for('employee.tasks'))

    today_tasks = Task.query.filter_by(
        user_id=current_user.id, date=today
    ).all()

    return render_template('tasks.html', tasks=today_tasks, today=today)


@employee.route('/leave', methods=['GET', 'POST'])
@login_required
def leave():
    if request.method == 'POST':
        leave_type = request.form.get('leave_type')
        start_date = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date()
        end_date   = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()
        reason     = request.form.get('reason', '')

        if end_date < start_date:
            flash('End date cannot be before start date.', 'danger')
            return redirect(url_for('employee.leave'))

        from datetime import timedelta
        days = (end_date - start_date).days + 1

        leave_req = LeaveRequest(
            user_id=current_user.id,
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            days=days,
            reason=reason
        )
        db.session.add(leave_req)
        db.session.commit()
        flash('Leave request submitted successfully!', 'success')
        return redirect(url_for('employee.leave'))

    leave_history = LeaveRequest.query.filter_by(
        user_id=current_user.id
    ).order_by(LeaveRequest.applied_on.desc()).all()

    return render_template('leave.html',
        leave_history=leave_history,
        annual_balance=current_user.annual_leave_balance,
        sick_balance=current_user.sick_leave_balance
    )