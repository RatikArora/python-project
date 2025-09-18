# reset_db.py
from app.database import engine
from app.models import Base

print("🗑️  Dropping all tables...")
Base.metadata.drop_all(bind=engine)

print("🏗️  Creating all tables...")
Base.metadata.create_all(bind=engine)

print("✅ Database reset complete!")

# Check what tables were created
from sqlalchemy import inspect
inspector = inspect(engine)
tables = inspector.get_table_names()
print(f"📋 Tables created: {tables}")

# Check user table columns
if 'users' in tables:
    columns = inspector.get_columns('users')
    print("\n👤 User table columns:")
    for column in columns:
        print(f"  - {column['name']}: {column['type']}")
