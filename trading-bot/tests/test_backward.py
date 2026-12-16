import pandas as pd

from algo.membership_log import backward_intervals, forward_intervals, members_on


def _events(rows):
    return pd.DataFrame(rows, columns=["date", "norm", "action"]).assign(date=lambda d: pd.to_datetime(d["date"]))


def test_backward_undoes_inclusions_and_exclusions_and_matches_forward():
    ev = _events([("2008-01-01", "a", "EXCLUDE"), ("2008-01-01", "c", "INCLUDE"), ("2010-01-01", "b", "EXCLUDE"), ("2010-01-01", "d", "INCLUDE")])
    anchor = frozenset({"c", "d"})                                   # state on 2013-04-15
    back = backward_intervals(ev, anchor, "2013-04-15", "2006-01-01")
    assert members_on(back, "2012-01-01") == {"c", "d"} and members_on(back, "2009-01-01") == {"b", "c"}
    assert members_on(back, "2007-01-01") == {"a", "b"}
    fwd = forward_intervals(ev, frozenset({"a", "b"}), "2006-01-01")  # replaying forward from the earliest state gives the anchor again
    assert members_on(fwd, "2013-04-15") == anchor
