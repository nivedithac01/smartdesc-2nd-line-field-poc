"""Tests for ad_manager.py"""
import pytest
from ad_manager import ADManager, ADUser


@pytest.fixture
def ad():
    return ADManager(domain="smartdesc.local")


class TestCreateUser:
    def test_create_user_returns_aduser(self, ad):
        user = ad.create_user("jdoe", "John Doe", "IT Support")
        assert isinstance(user, ADUser)

    def test_create_user_username_stored(self, ad):
        ad.create_user("jdoe", "John Doe", "IT Support")
        user = ad.get_user("jdoe")
        assert user.username == "jdoe"

    def test_create_user_default_email_uses_domain(self, ad):
        user = ad.create_user("jdoe", "John Doe", "IT Support")
        assert user.email == "jdoe@smartdesc.local"

    def test_create_user_custom_email(self, ad):
        user = ad.create_user("jdoe", "John Doe", "IT Support", email="jdoe@custom.com")
        assert user.email == "jdoe@custom.com"

    def test_create_duplicate_raises(self, ad):
        ad.create_user("jdoe", "John Doe", "IT Support")
        with pytest.raises(ValueError):
            ad.create_user("jdoe", "Jane Doe", "HR")

    def test_new_user_enabled_by_default(self, ad):
        user = ad.create_user("jdoe", "John Doe", "IT Support")
        assert user.enabled is True


class TestDisableEnable:
    def test_disable_user(self, ad):
        ad.create_user("jdoe", "John Doe", "IT Support")
        user = ad.disable_user("jdoe")
        assert user.enabled is False

    def test_enable_user(self, ad):
        ad.create_user("jdoe", "John Doe", "IT Support")
        ad.disable_user("jdoe")
        user = ad.enable_user("jdoe")
        assert user.enabled is True

    def test_disable_nonexistent_raises(self, ad):
        with pytest.raises(KeyError):
            ad.disable_user("nobody")


class TestGroupManagement:
    def test_add_to_group(self, ad):
        ad.create_user("jdoe", "John Doe", "IT Support")
        ad.add_to_group("jdoe", "VPN_Users")
        user = ad.get_user("jdoe")
        assert "VPN_Users" in user.groups

    def test_remove_from_group(self, ad):
        ad.create_user("jdoe", "John Doe", "IT Support")
        ad.add_to_group("jdoe", "VPN_Users")
        ad.remove_from_group("jdoe", "VPN_Users")
        user = ad.get_user("jdoe")
        assert "VPN_Users" not in user.groups

    def test_add_same_group_twice_is_idempotent(self, ad):
        ad.create_user("jdoe", "John Doe", "IT Support")
        ad.add_to_group("jdoe", "VPN_Users")
        ad.add_to_group("jdoe", "VPN_Users")
        user = ad.get_user("jdoe")
        assert user.groups.count("VPN_Users") == 1


class TestAuditLog:
    def test_audit_log_records_create(self, ad):
        ad.create_user("jdoe", "John Doe", "IT Support")
        log = ad.get_audit_log()
        actions = [entry["action"] for entry in log]
        assert "CREATE_USER" in actions

    def test_audit_log_records_disable(self, ad):
        ad.create_user("jdoe", "John Doe", "IT Support")
        ad.disable_user("jdoe")
        log = ad.get_audit_log()
        actions = [entry["action"] for entry in log]
        assert "DISABLE_USER" in actions


class TestResetPassword:
    def test_reset_returns_new_password_string(self, ad):
        ad.create_user("jdoe", "John Doe", "IT Support")
        new_pw = ad.reset_password("jdoe")
        assert isinstance(new_pw, str)
        assert len(new_pw) >= 12

    def test_reset_with_custom_password(self, ad):
        ad.create_user("jdoe", "John Doe", "IT Support")
        pw = ad.reset_password("jdoe", new_password="CustomPass1!")
        assert pw == "CustomPass1!"
