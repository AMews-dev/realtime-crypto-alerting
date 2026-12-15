
from types import SimpleNamespace

import pytest

from botpackage.alarm_evaluator import evaluate_alarm_condition
from models.price_alarm_model import AlarmType, AlarmDirection, PriceAlarm


def make_alarm(
    alarm_type,
    direction,
    target_price=None,
    reference_price=None,
    target_percentage=None,
    timeframe_minutes=None,
    coin_symbol="BTC",
):
    return PriceAlarm(
        alarm_type=alarm_type,
        direction=direction,
        target_price=target_price,
        reference_price=reference_price,
        target_percentage=target_percentage,
        timeframe_minutes=timeframe_minutes,
        coin_symbol=coin_symbol,
    )


@pytest.mark.parametrize(
    "price, expected",
    [
        (101, True),
        (100, True),
        (99, False),
    ],
)
def test_absolute_price_above(price, expected):
    alarm = make_alarm(
        AlarmType.ABSOLUTE_PRICE,
        AlarmDirection.ABOVE,
        target_price=100,
    )

    assert evaluate_alarm_condition(alarm, price) is expected


@pytest.mark.parametrize(
    "price, expected",
    [
        (99, True),
        (100, True),
        (101, False),
    ],
)
def test_absolute_price_below(price, expected):
    alarm = make_alarm(
        AlarmType.ABSOLUTE_PRICE,
        AlarmDirection.BELOW,
        target_price=100,
    )

    assert evaluate_alarm_condition(alarm, price) is expected


def test_dynamic_percentage_above():
    alarm = make_alarm(
        AlarmType.DYNAMIC_PERCENTAGE,
        AlarmDirection.ABOVE,
        reference_price=100,
        target_percentage=5,
    )

    assert evaluate_alarm_condition(alarm, 105) is True
    assert evaluate_alarm_condition(alarm, 104) is False


def test_dynamic_percentage_below():
    alarm = make_alarm(
        AlarmType.DYNAMIC_PERCENTAGE,
        AlarmDirection.BELOW,
        reference_price=100,
        target_percentage=5,
    )

    assert evaluate_alarm_condition(alarm, 95) is True
    assert evaluate_alarm_condition(alarm, 96) is False


def test_dynamic_percentage_both():
    alarm = make_alarm(
        AlarmType.DYNAMIC_PERCENTAGE,
        AlarmDirection.BOTH,
        reference_price=100,
        target_percentage=5,
    )

    assert evaluate_alarm_condition(alarm, 106) is True
    assert evaluate_alarm_condition(alarm, 94) is True
    assert evaluate_alarm_condition(alarm, 103) is False


def test_timeframe_percentage_above():
    alarm = make_alarm(
        AlarmType.TIMEFRAME_PERCENTAGE,
        AlarmDirection.ABOVE,
        target_percentage=5,
        timeframe_minutes=10,
    )

    def historical_price(symbol, minutes):
        assert symbol == "BTC"
        assert minutes == 10
        return 100

    assert evaluate_alarm_condition(
        alarm,
        105,
        historical_price,
    ) is True


def test_timeframe_percentage_below():
    alarm = make_alarm(
        AlarmType.TIMEFRAME_PERCENTAGE,
        AlarmDirection.BELOW,
        target_percentage=5,
        timeframe_minutes=10,
    )

    assert evaluate_alarm_condition(
        alarm,
        95,
        lambda symbol, minutes: 100,
    ) is True


def test_timeframe_without_historical_price():
    alarm = make_alarm(
        AlarmType.TIMEFRAME_PERCENTAGE,
        AlarmDirection.ABOVE,
        target_percentage=5,
        timeframe_minutes=10,
    )

    assert evaluate_alarm_condition(
        alarm,
        110,
        lambda symbol, minutes: None,
    ) is False


def test_missing_target_percentage():
    alarm = make_alarm(
        AlarmType.TIMEFRAME_PERCENTAGE,
        AlarmDirection.ABOVE,
        timeframe_minutes=10,
    )

    assert evaluate_alarm_condition(alarm, 110) is False
