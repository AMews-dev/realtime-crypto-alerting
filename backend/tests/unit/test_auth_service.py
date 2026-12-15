from types import SimpleNamespace

import pytest
from services.auth_service import (
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidTokenError,
)


def test_register_user_success(
    auth_service,
    fake_user,
    mock_user_repo,
    mock_refresh_token_repo,
    mock_hash_pw,
    mock_create_access_token,
    mock_create_refresh_token,
):
    mock_user_repo.get_by_email.return_value = None
    mock_user_repo.create.return_value = fake_user
    mock_user_repo.get_by_email.return_value = None
    mock_user_repo.create.return_value = fake_user

    # Act: Zu testende Methode aufrufen
    result_user, access_token, refresh_token = auth_service.register_user(
        email="test@example.com",
        password="password123",
    )

    # Assert: Ergebnisse überprüfen
    assert result_user == fake_user
    assert access_token == "access-token"
    assert refresh_token == "refresh-token"

    mock_user_repo.get_by_email.assert_called_once_with("test@example.com")
    mock_hash_pw.assert_called_once_with("password123")
    mock_user_repo.create.assert_called_once_with("test@example.com", "new-hashed-password")
    mock_create_access_token.assert_called_once_with(
        {"sub": "1"},
        expires_delta=timedelta(minutes=15),
    )
    mock_create_refresh_token.assert_called_once()
    mock_refresh_token_repo.create.assert_called_once()
    mock_refresh_token_repo.commit.assert_called_once()


def test_login_user_success(
        auth_service,
        fake_user,
        mock_user_repo,
        mock_verify_pw,
        mock_create_access_token,
        mock_create_refresh_token,
):
    # Arrange
    mock_user_repo.get_by_email.return_value = fake_user
    mock_verify_pw.return_value = True

    # Act
    result_user, access_token, refresh_token = auth_service.login_user(
        email="test@example.com",
        password="Secret123!",
    )

    # Assert
    assert result_user == fake_user
    assert access_token == "access-token"
    assert refresh_token == "refresh-token"

    mock_user_repo.get_by_email.assert_called_once_with(
        "test@example.com"
    )

    mock_verify_pw.assert_called_once_with(
        "Secret123!",
        fake_user.hashedPassword,
    )

    mock_create_access_token.assert_called_once()
    mock_create_refresh_token.assert_called_once()


def test_register_user_email_already_exists(auth_service, fake_user, mock_user_repo, mock_hash_pw,
                                            mock_create_access_token):
    existing_user = fake_user

    # Arrange
    mock_user_repo.get_by_email.return_value = existing_user

    # Act + Assert
    with pytest.raises(EmailAlreadyExistsError):
        auth_service.register_user(
            email="test@example.com",
            password="Secret123!",
        )

    # Weitere Assertions
    mock_hash_pw.assert_not_called()
    mock_user_repo.create.assert_not_called()
    mock_create_access_token.assert_not_called()


def test_login_user_wrong_pw(
        auth_service,
        fake_user,
        mock_user_repo,
        mock_verify_pw,
        mock_create_access_token,
        mock_create_refresh_token,
):
    mock_user_repo.get_by_email.return_value = fake_user
    mock_verify_pw.return_value = False

    with pytest.raises(InvalidCredentialsError):
        auth_service.login_user(
            email="test@example.com",
            password="WrongPassword",
        )

    mock_verify_pw.assert_called_once_with(
        "WrongPassword",
        "hashed-password",
    )
    mock_create_access_token.assert_not_called()
    mock_create_refresh_token.assert_not_called()


def test_refresh_access_token_invalid_jwt(
        auth_service,
        mock_decode_jwt,
        mock_create_access_token,
):
    # Arrange
    mock_decode_jwt.side_effect = Exception("Invalid JWT")

    # Act + Assert
    with pytest.raises(InvalidTokenError):
        auth_service.refresh_access_token("invalid-token")

    mock_create_access_token.assert_not_called()


def test_login_user_email_not_found(
        auth_service,
        mock_user_repo,
        mock_verify_pw,
        mock_create_access_token,
        mock_create_refresh_token,
):
    mock_user_repo.get_by_email.return_value = None

    with pytest.raises(InvalidCredentialsError):
        auth_service.login_user(
            email="unknown@example.com",
            password="Secret123!",
        )

    mock_verify_pw.assert_not_called()
    mock_create_access_token.assert_not_called()
    mock_create_refresh_token.assert_not_called()


from datetime import timedelta, datetime, timezone


def test_refresh_access_token_success(
    auth_service,
    fake_user,
    mock_user_repo,
    mock_refresh_token_repo,
    mock_decode_jwt,
    mock_create_access_token,
    mock_create_refresh_token,
):
    mock_decode_jwt.return_value = {
        "sub": "1",
        "jti": "test-jti",
        "family_id": "test-family",
        "type": "refresh",
    }
    mock_refresh_token_repo.get_by_jti_for_update.return_value = SimpleNamespace(
        jti="test-jti",
        family_id="test-family",
        user_id=1,
        revoked=False,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    mock_user_repo.get_by_id.return_value = fake_user

    new_access_token, new_refresh_token = auth_service.refresh_access_token("valid-refresh-token")

    assert new_access_token == "access-token"
    assert new_refresh_token == "refresh-token"
    mock_refresh_token_repo.get_by_jti_for_update.assert_called_once_with("test-jti")
    mock_user_repo.get_by_id.assert_called_once_with(1)
    mock_create_access_token.assert_called_once_with(
        {"sub": "1"},
        expires_delta=timedelta(minutes=15),
    )
    mock_create_refresh_token.assert_called_once()
    mock_refresh_token_repo.commit.assert_called_once()


def test_refresh_access_token_wrong_type(
        auth_service,
        mock_decode_jwt,
        mock_create_access_token,
):
    mock_decode_jwt.return_value = {
        "sub": "1",
        "isAdmin": False,
        "type": "access",
    }

    with pytest.raises(InvalidTokenError):
        auth_service.refresh_access_token("access-token")

    mock_create_access_token.assert_not_called()


def test_refresh_access_token_missing_token(
        auth_service,
        mock_decode_jwt,
):
    with pytest.raises(InvalidTokenError):
        auth_service.refresh_access_token("")

    mock_decode_jwt.assert_not_called()
