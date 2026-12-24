"""Create the first production admin interactively; never seed demo credentials."""
import getpass
import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import Role, User, user_roles
from app.security import hash_password


email = input("Admin email: ").strip().lower()
full_name = input("Admin full name: ").strip()
password = getpass.getpass("Admin password: ")
confirmation = getpass.getpass("Confirm admin password: ")

if not email or not full_name or not password:
    raise SystemExit("Email, full name and password are required.")
if password != confirmation:
    raise SystemExit("Passwords do not match.")
if len(password) < 12:
    raise SystemExit("Production admin password must be at least 12 characters.")

with Session(engine) as db:
    if db.scalar(select(User).where(User.email == email)):
        raise SystemExit("This email already exists.")
    admin_role = db.scalar(select(Role).where(Role.code == "admin"))
    if not admin_role:
        admin_role = Role(code="admin", name="Admin")
        db.add(admin_role)
        db.flush()
    admin = User(email=email, full_name=full_name, password_hash=hash_password(password), is_active=True)
    admin.roles = [admin_role]
    db.add(admin)
    db.commit()
    print("Production admin created.")
