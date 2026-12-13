import pandas as pd

from algo.official_names import latest_symbol, official_pairs, parse_symbol_changes

LISTED = b"SYMBOL,NAME OF COMPANY, SERIES\nBERGEPAINT,Berger Paints (I) Limited,EQ\nAAA,Twin Limited,EQ\nBBB,Twin Ltd,EQ\n"
SYMBOLS = b"Infotech Enterprises Limited,INFOTECENT,CYIENT,05-JUN-2014\n"
NAMES = b"NCH_SYMBOL,NCH_PREV_NAME,NCH_NEW_NAME,NCH_DT\nCYIENT,Infotech Enterprises Limited,Cyient Limited,07-MAY-2014\n"


def test_exact_names_only_and_ambiguous_names_left_out():
    pairs = dict(official_pairs(LISTED, SYMBOLS, NAMES))
    assert pairs["berger paints"] == "BERGEPAINT" and pairs["infotech enterprises"] == "CYIENT" and pairs["cyient"] == "CYIENT"
    assert "twin" not in pairs


def test_renames_apply_only_after_the_given_date():
    ch = parse_symbol_changes(SYMBOLS)
    assert latest_symbol("INFOTECENT", ch, "2013-04-15") == "CYIENT"
    assert latest_symbol("INFOTECENT", ch, "2015-01-01") == "INFOTECENT"


def test_missing_files_give_no_matches():
    assert official_pairs(None, None, None) == []
