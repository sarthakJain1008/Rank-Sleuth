from sqlalchemy.orm import declarative_base

# Single shared Base that all ORM models will inherit from.
# This lets SQLAlchemy discover every table for migrations and create_all().
Base = declarative_base()
