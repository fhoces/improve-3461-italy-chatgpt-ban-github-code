## Improvement log (2026-12-29)
- Build, route 3 (code from the paper, key data private), Claude Opus 5.5. Search for new materials: none beyond the score's (the named repository still answers "not found").
- Gate for a public rebuild: failed. GH Archive hourly files are about 108 MB each (96 for panel A, 384 for the window), above the 50 MB stop; the user lists need the GitHub GraphQL API with a token.
- Archived copy of the withdrawn repository: README and the header line of the user files read for layout only; no row read or copied.
- Built: user lists and GH Archive hourly files to the user-day panel and Table 1 (Treat x Post with user effects and Post, errors clustered by user), all outcomes, both panels, both groups; event study of equation 1 as a diagnostic. Every open choice a switch in code/settings.py.
- Tests on made-up files: panel equal to the generator's truth cell by cell; regression equal to the DiD of four means; planted effect recovered on a large made-up panel (-0.0195, s.e. 0.0010, against -0.02); five planted errors caught (count for indicator, local day, unbalanced panel, Spain in the control, case-sensitive join). Clean-copy rerun identical.
- Level proposed: 4, mark "our code, never run on the authors' data". Main number not computed (no data).
- Least sure: the rule that kept the sample users (not stated; frozen as "at least one event in the window"); the Events transform; panel B's printed N implies seven days, not the six named.
- Runner-up for the lead: Figure 3 (Tor bridge users) rests on Tor Metrics, public and tiny (a country CSV answers 724 bytes); a route-2 build with generalized synthetic control could reach 5 to 7, if a circumvention result counts as a result about AI.
- Waits for: the second check.

## Second check (2026-12-29)
- Claude Opus 5.5, new agent. Own version from the paper first (mine.txt, clock Tue Dec 29 03:51:21 PST 2026), then run on the made-up files: -0.012169 (s.e. 0.009294), N 5772, 1443 users, the same as the build. Clean-copy rerun: all outputs identical (gzip time stamps aside).
- Frozen choices agree with the paper. Sample rule: truly unstated (page 4 gives only a data window), and listed as not stated. Unlisted clue: panel A implies 4583 affiliated users, panel B and Table A.1 4569 (unaffiliated 3624 in both), so the authors' rule is not one fixed list. Day clock: unstated for Table 1, UTC default fair. The log(1 + n) reading of Table A.1 is right (log(1 + n) is never negative); Events is not the headline.
- Panel B: 31983 = 7 x 4569 against six named days, and the text's weekday names are off by one (5 April is a Wednesday, 11 April a Tuesday). Side number only; left as the build has it.
- Personal data: no value or path of the archived user files in code, tests, generator, outputs or report (overlap by script, counts only: 0 logins, 0 names, 2 companies that are chance syllable strings). Disk paths stay only in inputs/SOURCES.tsv: drop them from the public copy.
- No printed target in code/ or the generator. The internal checks in out/checks.txt are identities on a balanced panel and cannot fail; the real tests are in test/.
- Planted by me: affiliation from the wrong field, window end exclusive, France as treated: caught. A panel-A post day shifted by one in settings.py and unclustered errors: NOT caught (the truth read its days from settings.py; no test of the s.e.). Fixed in test/test_build.py only: days typed from the paper, and an independent s.e. from users' post-minus-pre changes. Both now caught. Main number did not move.
- Level 4 with the mark "our code, never run on the authors' data": agreed. The step behind the headline is described; the user lists and the sample rule are private.
