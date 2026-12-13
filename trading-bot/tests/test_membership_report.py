from run_build_membership import verification_lines

V = {"a": 200, "b": 200, "common": 200, "precision": 1.0, "recall": 1.0, "jaccard": 1.0}


def test_anchor_snapshot_is_not_counted_as_verification():
    rep = {"anchored": True, "anchor_date": "2013-04-15", "verification": {"2013-04-15": V}}
    assert "NOT VERIFIED" in verification_lines(rep)[0]
    rep["verification"]["2019-03-15"] = V
    lines = verification_lines(rep)
    assert len(lines) == 1 and "2019-03-15" in lines[0]
