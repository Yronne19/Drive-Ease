# We import every model here on purpose.
# main.py does "import app.models" before calling create_all(), and that import
# is what makes SQLAlchemy aware of the Car table.
from app.models.car import Car
# The customer table. It is imported before Reservation because a reservation
# points at both tables.
from app.models.user import User
# The booking table, which links a car to a customer.
from app.models.reservation import Reservation

# __all__ says which names this package makes public.
# It also tells linters that "Car" is used (so they do not delete the import).
__all__ = ["Car", "Reservation", "User"]
