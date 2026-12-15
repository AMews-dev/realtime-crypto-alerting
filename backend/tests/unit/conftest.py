import pytest
from unittest.mock import MagicMock, Mock

from sqlalchemy.orm.path_registry import TokenRegistry

from repositories.user_repository import UserRepository
from services.auth_service import AuthService
from repositories.refresh_token_repository import RefreshTokenRepository

class FakeUser:
    def __init__(self):
        self.id = 1
        self.email = "test@example.com"
        self.hashedPassword = "hashed-password"
        self.isAdmin = False


@pytest.fixture
def fake_user():
    return FakeUser()


@pytest.fixture
def mock_user_repo() -> MagicMock:
    return MagicMock(spec=UserRepository)

@pytest.fixture
def mock_refresh_token_repo() -> MagicMock:
    return MagicMock(spec=RefreshTokenRepository)


@pytest.fixture
def mock_hash_pw():
    return Mock(return_value="new-hashed-password")


@pytest.fixture
def mock_verify_pw():
    return Mock(return_value=True)


@pytest.fixture
def mock_create_access_token():
    return Mock(return_value="access-token")


@pytest.fixture
def mock_create_refresh_token():
    return Mock(return_value="refresh-token")


@pytest.fixture
def mock_decode_jwt():
    return Mock()


@pytest.fixture
def auth_service(
    mock_user_repo,
    mock_refresh_token_repo,
    mock_hash_pw,
    mock_verify_pw,
    mock_create_access_token,
    mock_create_refresh_token,
    mock_decode_jwt,
):
    return AuthService(
        user_repo=mock_user_repo,
        refresh_repo=mock_refresh_token_repo,
        hash_pw_fn=mock_hash_pw,
        verify_pw_fn=mock_verify_pw,
        create_access_token_fn=mock_create_access_token,
        create_refresh_token_fn=mock_create_refresh_token,
        decode_jwt_fn=mock_decode_jwt,
    )