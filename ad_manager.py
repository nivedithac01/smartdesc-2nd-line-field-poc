"""
ad_manager.py
-------------
Active Directory user management simulation for MSP field engineers.
Simulates AD operations: create/disable/enable users, reset passwords,
manage group membership. Uses an in-memory store for demo purposes.
"""

import hashlib
import secrets
import string
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class ADUser:
    """Represents an Active Directory user account."""
    username: str
    display_name: str
    department: str
    email: str
    enabled: bool = True
    groups: List[str] = field(default_factory=list)
    password_hash: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_modified: str = field(default_factory=lambda: datetime.now().isoformat())


class ADManager:
    """
    Simulated Active Directory manager.
    In production this would interface with python-ldap or winrm/PowerShell.
    """

    def __init__(self, domain: str = "smartdesc.local"):
        self.domain = domain
        self._users: Dict[str, ADUser] = {}
        self._audit_log: List[dict] = []

    # --- User Operations ---

    def create_user(
        self,
        username: str,
        display_name: str,
        department: str,
        email: Optional[str] = None,
        groups: Optional[List[str]] = None,
    ) -> ADUser:
        """Create a new AD user account."""
        if username in self._users:
            raise ValueError(f"User '{username}' already exists in AD.")
        if email is None:
            email = f"{username}@{self.domain}"
        user = ADUser(
            username=username,
            display_name=display_name,
            department=department,
            email=email,
            groups=groups or [],
        )
        self._users[username] = user
        self._log_action("CREATE_USER", username, f"Created user {display_name} in {department}")
        return user

    def disable_user(self, username: str) -> ADUser:
        """Disable an AD user account (e.g., offboarding)."""
        user = self._get_user(username)
        user.enabled = False
        user.last_modified = datetime.now().isoformat()
        self._log_action("DISABLE_USER", username, "Account disabled")
        return user

    def enable_user(self, username: str) -> ADUser:
        """Re-enable a previously disabled AD user account."""
        user = self._get_user(username)
        user.enabled = True
        user.last_modified = datetime.now().isoformat()
        self._log_action("ENABLE_USER", username, "Account enabled")
        return user

    def reset_password(self, username: str, new_password: Optional[str] = None) -> str:
        """Reset a user's password. Returns the new password."""
        user = self._get_user(username)
        if new_password is None:
            new_password = self._generate_password()
        user.password_hash = hashlib.sha256(new_password.encode()).hexdigest()
        user.last_modified = datetime.now().isoformat()
        self._log_action("RESET_PASSWORD", username, "Password reset")
        return new_password

    # --- Group Operations ---

    def add_to_group(self, username: str, group: str) -> None:
        """Add a user to an AD security/distribution group."""
        user = self._get_user(username)
        if group not in user.groups:
            user.groups.append(group)
            user.last_modified = datetime.now().isoformat()
            self._log_action("ADD_TO_GROUP", username, f"Added to group: {group}")

    def remove_from_group(self, username: str, group: str) -> None:
        """Remove a user from an AD group."""
        user = self._get_user(username)
        if group in user.groups:
            user.groups.remove(group)
            user.last_modified = datetime.now().isoformat()
            self._log_action("REMOVE_FROM_GROUP", username, f"Removed from group: {group}")

    # --- Query Operations ---

    def get_user(self, username: str) -> ADUser:
        """Retrieve a user by username."""
        return self._get_user(username)

    def list_users(self, department: Optional[str] = None, enabled_only: bool = False) -> List[ADUser]:
        """List all users, optionally filtered by department or enabled status."""
        users = list(self._users.values())
        if department:
            users = [u for u in users if u.department.lower() == department.lower()]
        if enabled_only:
            users = [u for u in users if u.enabled]
        return users

    def get_audit_log(self) -> List[dict]:
        """Return the full audit log of AD actions."""
        return list(self._audit_log)

    # --- Private Helpers ---

    def _get_user(self, username: str) -> ADUser:
        if username not in self._users:
            raise KeyError(f"User '{username}' not found in AD.")
        return self._users[username]

    def _generate_password(self, length: int = 16) -> str:
        """Generate a secure random password meeting complexity requirements."""
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
        while True:
            pwd = "".join(secrets.choice(alphabet) for _ in range(length))
            # Ensure complexity: upper, lower, digit, special
            if (
                any(c.isupper() for c in pwd)
                and any(c.islower() for c in pwd)
                and any(c.isdigit() for c in pwd)
                and any(c in "!@#$%^&*" for c in pwd)
            ):
                return pwd

    def _log_action(self, action: str, username: str, detail: str) -> None:
        self._audit_log.append({
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "username": username,
            "detail": detail,
        })
