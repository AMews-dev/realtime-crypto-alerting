import pytest
from repositories.bot_repository import BotRepository
from exceptions.bot_exceptions import BotNotFoundError, BotRunningError, BotAlreadyExistsError


def test_create_bot_normalizes_symbol_and_sets_stopped(db_session):
    repo = BotRepository(db_session)

    created = repo.create_bot("btc")

    assert created is not None
    assert created.symbol == "BTC/USDT"
    assert created.is_running is False


def test_create_duplicate_bot_raises_value_error(db_session):
    repo = BotRepository(db_session)
    repo.create_bot("ETH/USDT")

    with pytest.raises(BotAlreadyExistsError):
        repo.create_bot("ETH")


def test_set_running_updates_status(db_session):
    repo = BotRepository(db_session)
    created = repo.create_bot("SOL/USDT")

    updated = repo.set_running(created.id, True)
    fetched = repo.get_by_id(created.id)

    assert updated is True
    assert fetched is not None
    assert fetched.is_running is True


def test_delete_bot(db_session):
    repo = BotRepository(db_session)
    created = repo.create_bot("BTC/USDT")

    deleted = repo.delete_bot("BTC/USDT")

    assert deleted is not None
    assert deleted.id == created.id
    assert deleted.symbol == "BTC/USDT"
    assert repo.get_by_symbol("BTC/USDT") is None


def test_delete_bot_not_found(db_session):
    repo = BotRepository(db_session)
    with pytest.raises(BotNotFoundError):
        repo.delete_bot("UNKNOWN/USDT")


def test_delete_running_bot(db_session):
    repo = BotRepository(db_session)
    created = repo.create_bot("SOL/USDT")

    repo.set_running(created.id, True)

    with pytest.raises(BotRunningError):
        repo.delete_bot("SOL/USDT")

    still_active = repo.get_by_id(created.id)
    assert still_active is not None
    assert still_active.is_running is True


def test_get_by_id_and_symbol_return_none_when_missing(db_session):
    repo = BotRepository(db_session)

    assert repo.get_by_id(999999) is None
    assert repo.get_by_symbol("NONEXISTENT/USDT") is None


def test_get_all_and_get_active_filter_running_bots(db_session):
    repo = BotRepository(db_session)
    assert repo.get_all() == []
    assert repo.get_active() == []

    btc = repo.create_bot("BTC/USDT")
    eth = repo.create_bot("ETH/USDT")
    repo.set_running(btc.id, True)

    all_bots = repo.get_all()
    active_bots = repo.get_active()

    assert len(all_bots) == 2
    assert {b.symbol for b in all_bots} == {"BTC/USDT", "ETH/USDT"}
    assert [b.id for b in active_bots] == [btc.id]
    assert eth.id not in [b.id for b in active_bots]
