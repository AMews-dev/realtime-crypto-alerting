import pytest
from utils.symbols import normalize_pair


@pytest.mark.parametrize(
    "raw_symbol, expected",
    [
        ("BTC/USDT", "BTC/USDT"),
        ("btc/usdt", "BTC/USDT"),
        ("  eth/usdt  ", "ETH/USDT"),
        (" btc / usdt ", "BTC/USDT"),
        ("sol-usdt", "SOL/USDT"),
        ("ada_eur", "ADA/EUR"),
        ("xrp", "XRP/USDT"),
    ],
)
def test_normalize_pair_valid_inputs(raw_symbol, expected):
    assert normalize_pair(raw_symbol) == expected


def test_normalize_pair_custom_default_quote():
    assert normalize_pair("btc", default_quote="eur") == "BTC/EUR"


@pytest.mark.parametrize(
    "invalid_symbol",
    [
        "",
        "   ",
        "BTC//USDT",
        "/USDT",
        "BTC/",
        "BTC/USDT/EUR",
        "A/USDT",          # zu kurz (< 2 Zeichen)
        "BTC-USD-EUR",     # wird zu BTC/USD/EUR -> len(parts) != 2
        "BTC$USDT",        # unerlaubtes Zeichen
    ],
)
def test_normalize_pair_invalid_inputs_raise_value_error(invalid_symbol):
    with pytest.raises(ValueError):
        normalize_pair(invalid_symbol)


def test_normalize_pair_none_raises_attribute_error():
    with pytest.raises(AttributeError):
        normalize_pair(None)  # type: ignore[arg-type]