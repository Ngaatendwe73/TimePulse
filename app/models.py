from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id            = db.Column(db.Integer, primary_key=True)
    full_name     = db.Column(db.String(100), nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.String(20), default='employee')  # 'employee' or 'manager'
    department    = db.Column(db.String(100), default='General')
    annual_leave_balance = db.Column(db.Float, default=20.0)
    sick_leave_balance   = db.Column(db.Float, default=10.0)
    is_active     = db.Column(db.Boolean, default=True)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    clock_records = db.relationship('ClockRecord', backref='user', lazy=True)
    tasks         = db.relationship('Task', backref='user', lazy=True)
    leave_requests= db.relationship('LeaveRequest', backref='user', lazy=True)
    timesheets    = db.relationship('Timesheet', backref='user', lazy=True)

    def __repr__(self):
        return f'<User {self.full_name}>'


class ClockRecord(db.Model):
    __tablename__ = 'clock_records'
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    clock_in   = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    clock_out  = db.Column(db.DateTime, nullable=True)
    date       = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    hours_worked = db.Column(db.Float, default=0.0)
    notes      = db.Column(db.String(255), default='')

    def __repr__(self):
        return f'<ClockRecord {self.user_id} {self.date}>'


class Task(db.Model):
    __tablename__ = 'tasks'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date        = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    name        = db.Column(db.String(200), nullable=False)
    project     = db.Column(db.String(100), default='General')
    hours       = db.Column(db.Float, default=0.0)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Task {self.name}>'


class LeaveRequest(db.Model):
    __tablename__ = 'leave_requests'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    leave_type  = db.Column(db.String(50), nullable=False)
    start_date  = db.Column(db.Date, nullable=False)
    end_date    = db.Column(db.Date, nullable=False)
    days        = db.Column(db.Float, default=0.0)
    reason      = db.Column(db.Text, default='')
    status      = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    manager_comment = db.Column(db.Text, default='')
    applied_on  = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_on = db.Column(db.DateTime, nullable=True)

    def __repr__(self):
        return f'<LeaveRequest {self.user_id} {self.leave_type}>'


class Timesheet(db.Model):
    __tablename__ = 'timesheets'
    id           = db.Column(db.Integer, primary_key=True)
    user_id      = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    period_start = db.Column(db.Date, nullable=False)
    period_end   = db.Column(db.Date, nullable=False)
    total_hours  = db.Column(db.Float, default=0.0)
    status       = db.Column(db.String(20), default='draft')  # draft, submitted, approved, rejected
    submitted_on = db.Column(db.DateTime, nullable=True)
    reviewed_on  = db.Column(db.DateTime, nullable=True)
    manager_comment = db.Column(db.Text, default='')

    def __repr__(self):
        return f'<Timesheet {self.user_id} {self.period_start}>'