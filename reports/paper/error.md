# Paper run failed 2026-12-21
```
$BAGMANE.NS: possibly delisted; no timezone found
$BAGMANE.NS: possibly delisted; no timezone found
Traceback (most recent call last):
  File "/home/runner/work/Automated-video-creation-/Automated-video-creation-/trading-bot/run_paper.py", line 174, in <module>
    sys.exit(main())
             ^^^^^^
  File "/home/runner/work/Automated-video-creation-/Automated-video-creation-/trading-bot/run_paper.py", line 163, in main
    rows.append(run_one(r, strat, panel, frames, members, src, sectors, out if k == 0 else out / "shadow" / r["strategy"], fstart, bool(a.rehearsal_from), a.warmup_from, k > 0))
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/runner/work/Automated-video-creation-/Automated-video-creation-/trading-bot/run_paper.py", line 109, in run_one
    idx_eq = idx / idx.iloc[0] * eq.iloc[0]
                   ~~~~~~~~^^^
  File "/opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/pandas/core/indexing.py", line 1342, in __getitem__
    return self._getitem_axis(maybe_callable, axis=axis)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/pandas/core/indexing.py", line 2432, in _getitem_axis
    self._validate_integer(key, axis)
  File "/opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/pandas/core/indexing.py", line 2365, in _validate_integer
    raise IndexError("single positional indexer is out-of-bounds")
IndexError: single positional indexer is out-of-bounds
```
