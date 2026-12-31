import pandas as pd
import pytest

from ml.training.data import SCHEMAS, V, clean, engineer


def test_card():
    row = dict(Time=3600, Amount=10, Class=1, **dict.fromkeys(V, 1))
    df, stats = clean("card", pd.DataFrame([row, row, {**row, "V1": None}]))
    assert stats["duplicates"] == stats["rejected_missing"] == 1
    assert abs(df.hour_sin[0] - engineer(3600, 10)["hour_sin"]) < 1e-8
    with pytest.raises(ValueError):
        clean("card", pd.DataFrame([{**row, "Amount": -1}]))
    with pytest.raises(ValueError):
        clean("card", pd.DataFrame([{"Time": 0}]))


@pytest.mark.parametrize("name", ["paysim1", "ieee"])
def test_adapters(name):
    frame = pd.DataFrame(
        [[1, 1, 0, "1", "1", "1", 1, 1][: len(SCHEMAS[name])]], columns=SCHEMAS[name]
    )
    out, _ = clean(name, frame)
    assert out.Time[0] == (3600 if name == "paysim1" else 1)
