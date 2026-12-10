# DeclarativeBase is the modern (SQLAlchemy 2.0) parent class for our models.
from sqlalchemy.orm import DeclarativeBase


# Base is the parent of every table class we write (Car, and later Reservation).
# SQLAlchemy remembers every class that inherits from Base, and that list is
# what lets Base.metadata.create_all() know which tables to create.
class Base(DeclarativeBase):
    # Nothing needs to be inside; the class body just has to exist.
    pass
