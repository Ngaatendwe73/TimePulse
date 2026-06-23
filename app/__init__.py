from flask import Flask
from flask_login import LoginManager
from .models import db, User
from config import Config

login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from .auth import auth as auth_blueprint
    from .employee import employee as employee_blueprint
    from .manager import manager as manager_blueprint
    from .export import export as export_blueprint

    app.register_blueprint(auth_blueprint)
    app.register_blueprint(employee_blueprint)
    app.register_blueprint(manager_blueprint)
    app.register_blueprint(export_blueprint)

    with app.app_context():
        db.create_all()
        create_default_users(app)

    return app


def create_default_users(app):
    """Create default manager and employee accounts on first run."""
    from werkzeug.security import generate_password_hash

    if User.query.count() == 0:
        manager = User(
            full_name='Admin Manager',
            email='manager@timepulse.com',
            password_hash=generate_password_hash('manager123'),
            role='manager',
            department='Management'
        )
        employee = User(
            full_name='John Employee',
            email='employee@timepulse.com',
            password_hash=generate_password_hash('employee123'),
            role='employee',
            department='General'
        )
        db.session.add(manager)
        db.session.add(employee)
        db.session.commit()
        print('Default users created.')