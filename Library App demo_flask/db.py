from models import User, db
from app import app

with app.app_context():
    db.session.execute('DROP TABLE IF EXISTS user')
    db.session.commit()
    print("User table dropped successfully.")