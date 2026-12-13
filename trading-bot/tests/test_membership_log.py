import pandas as pd

from algo.membership_log import (NameResolver, alias_candidates, build_from_log, compare_sets, forward_intervals, members_on,
                                 norm_name, parse_log_sheet)
from algo.universe import index_key_from_filename


def sheet():
    return pd.DataFrame({
        "Index Name": ["Nifty 50"] * 6,
        "Event Date": [pd.Timestamp("2000-01-03"), pd.Timestamp("2000-01-03"), "03-01-2000", "15-06-2005", pd.Timestamp("2005-06-15"), "01-04-2013"],
        "Scrip Name": ["Alpha Ltd.", "Beta India Ltd.", "Gamma & Co. Ltd.", "Alpha Ltd.", "Delta Ltd.", "Epsilon Ltd. (Old)"],
        "Description": ["Inclusion into Index ", "Inclusion into Index ", "Inclusion into Index", "Exclusion from Index ", "Inclusion into Index ", "Inclusion into Index"]})


def test_name_normalisation_and_date_parsing():
    assert norm_name("Larsen & Toubro Ltd.") == norm_name("larsen and toubro limited") == "larsen and toubro"
    assert norm_name("ABB India Ltd.") == norm_name("ABB Ltd.") and norm_name("McDowell & Co. Ltd. (Old)") == "mcdowell and co"
    ev = parse_log_sheet(sheet())
    assert len(ev) == 6 and ev["date"].is_monotonic_increasing and ev.loc[ev.name.str.startswith("Gamma"), "date"].iloc[0] == pd.Timestamp("2000-01-03")
    assert set(ev.action) == {"INCLUDE", "EXCLUDE"}


def test_forward_replay_and_exclusions_before_inclusions():
    iv = forward_intervals(parse_log_sheet(sheet()))
    assert members_on(iv, "2001-01-01") == {"alpha", "beta", "gamma and co"}
    assert members_on(iv, "2006-01-01") == {"beta", "gamma and co", "delta"}
    assert members_on(iv, "1999-01-01") == frozenset()


def test_compare_and_alias_candidates():
    c = compare_sets({"infosys technologies", "tcs"}, {"infosys", "tcs"})
    assert c["common"] == 1 and c["only_a"] == ["infosys technologies"]
    cand = alias_candidates(["infosys technologies"], ["infosys", "wipro"], cutoff=0.6)
    assert cand.iloc[0]["current_name"] == "infosys"
    assert alias_candidates(["zebra"], ["infosys", "wipro"]).empty


def test_resolver_priority_manual_over_current_over_snapshot():
    r = NameResolver()
    r.add([("Alpha Ltd.", "OLD")], "snapshot")
    r.add([("Alpha Ltd.", "ALPHA")], "current")          # current list does NOT override earlier... added later with lower priority
    assert r.resolve("alpha") == "OLD"
    r2 = NameResolver()
    r2.add([("Alpha Ltd.", "MANUAL")], "manual", override=True)
    r2.add([("Alpha Ltd.", "ALPHA")], "current")
    assert r2.resolve("alpha") == "MANUAL"


def test_end_to_end_build_reports_unresolved_and_verifies_against_snapshot():
    s = sheet()
    s.loc[len(s)] = ["Nifty 50", "01-01-2014", "Zeta Ltd.", "Inclusion into Index"]          # a member after 2009 with no known symbol
    current = pd.DataFrame({"Company Name": ["Beta Ltd.", "Gamma & Co. Ltd.", "Delta Ltd.", "Epsilon Ltd."], "Symbol": ["BETA", "GAMMA", "DELTA", "EPS"]})
    snap = pd.DataFrame({"Company Name": ["Beta Ltd.", "Gamma & Co. Ltd.", "Delta Ltd."], "Symbol": ["BETA", "GAMMA", "DELTA"]})
    out = build_from_log("nifty50", s, current, snapshots=[("2013-04-15", snap)], verify_date="2013-03-31")
    m, rep = out["membership"], out["report"]
    assert m.members_on("2006-01-01") == {"BETA", "GAMMA", "DELTA"}
    un = set(out["unresolved"]["name"])
    assert "zeta" in un and "alpha" not in un                           # only member-days since 2009 matter for research
    v = rep["verification"]["2013-04-15"]
    assert v["precision"] == 1.0 and v["recall"] == 1.0                  # replay on 2013-03-31 matches the snapshot exactly
    assert rep["present_vs_current"]["common"] == 4 and m.status_on(pd.Timestamp.today()) == "SNAPSHOT"


def test_aliases_merge_renamed_companies():
    s = sheet()
    s.loc[len(s)] = ["Nifty 50", "01-01-2010", "Alpha Holdings Ltd.", "Inclusion into Index"]
    cur = pd.DataFrame({"Company Name": ["Alpha Holdings Ltd."], "Symbol": ["ALPHA"]})
    plain = build_from_log("nifty50", s, cur)["report"]["present_vs_current"]
    aliased = build_from_log("nifty50", s, cur, aliases={"alpha": "alpha holdings"})["report"]["present_vs_current"]
    assert aliased["common"] >= plain["common"]


def test_month_suffix_filenames_are_recognised():
    assert index_key_from_filename("indices_dataApr2013/cnx500_Apr2013.csv") == "nifty500"
    assert index_key_from_filename("indices_dataApr2013/cnx200_Apr2013.csv") == "nifty200"
    assert index_key_from_filename("cnxnifty_Apr2013.csv") == "nifty50" and index_key_from_filename("NIFTY_500_Mar2019.pdf") == "nifty500"
    assert index_key_from_filename("cnxauto_Apr2013.csv") is None and index_key_from_filename("NIFTY_Midcap_50_Mar2019.pdf") is None


def test_anchored_replay_starts_from_the_snapshot_and_stops_where_the_log_ends():
    s = pd.DataFrame({"Index Name": ["Nifty 50"] * 3, "Event Date": ["01-06-2014", "01-06-2014", "31-07-2020"], "Scrip Name": ["Delta Ltd.", "Beta Ltd.", "Gamma & Co. Ltd."],
                      "Description": ["Inclusion into Index", "Exclusion from Index", "Exclusion from Index"]})
    snap = pd.DataFrame({"Company Name": ["Beta Ltd.", "Gamma & Co. Ltd."], "Symbol": ["BETA", "GAMMA"]})
    cur = pd.DataFrame({"Company Name": ["Delta Ltd."], "Symbol": ["DELTA"]})
    out = build_from_log("nifty50", s, cur, snapshots=[("2013-04-15", snap)], anchor=("2013-04-15", snap))
    m, rep = out["membership"], out["report"]
    assert m.members_on("2013-06-01") == {"BETA", "GAMMA"} and m.members_on("2015-01-01") == {"GAMMA", "DELTA"} and m.members_on("2020-08-01") == frozenset({"DELTA"})
    assert m.members_on("2013-01-01") == frozenset()                       # before the anchor: unknown
    assert rep["anchored"] and rep["valid_until"] == "2020-07-31" and m.valid_until == pd.Timestamp("2020-07-31")
    assert m.mask(pd.bdate_range("2020-07-29", "2020-08-04"), ["DELTA"]).loc["2020-08-03", "DELTA"] == False     # nothing eligible after the log ends
