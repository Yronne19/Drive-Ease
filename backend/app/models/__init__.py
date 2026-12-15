# We import every model here on purpose.
# main.py does "import app.models" before calling create_all(), and that import
# is what makes SQLAlchemy aware of every table.
from app.models.addon import Addon
from app.models.branch import Branch
from app.models.car import Car
from app.models.maintenance import MaintenanceRecord
from app.models.payment import Payment
from app.models.reservation import Reservation
from app.models.user import User

__all__ = ["Addon", "Branch", "Car", "MaintenanceRecord", "Payment", "Reservation", "User"]
