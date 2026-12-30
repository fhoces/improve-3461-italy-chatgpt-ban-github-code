# Improvement report: Italy's ChatGPT ban and the output of GitHub developers

| | |
|---|---|
| Study | The Unintended Consequences of Censoring Digital Technology - Evidence from Italy's ChatGPT Ban |
| Authors | David H. Kreitmeir and Paul A. Raschky, 2023 |
| Version used | arXiv 2304.09339, version 1 (18 April 2023), https://arxiv.org/abs/2304.09339v1 |
| Census score before | 2 of 6: method described in detail; no code or data published |
| Census score after | 3 of 6: code written from the paper, from the user lists and the hourly GitHub event files to Table 1, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 29 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 4.61 dollars at API list prices: 2.40 for the searches, the code and its checks and 2.21 for the second check and this repository |

## 1. Summary
The authors published no code and no data for the estimate behind their headline: the output of Italian developers fell by around 50 percent in the first two business days after the ban (Table 1, panel A, column 2: -0.012 against a mean of 0.024). This improvement adds code, written from the paper, that goes from user lists with locations and the public hourly GitHub event files to the difference-in-differences of Table 1, with every choice the paper leaves open as a named switch. It was tested on made-up files only, so it shows how the number is made, not that it is right.

## 2. What the authors published
- The paper names one repository for the scripts that collected the GitHub user information. It answers "not found" and is no longer listed by the lab or the authors. A third-party archive keeps a copy. By the census project's ruling, an archived copy of a withdrawn repository does not count as published, so it was not used. Only its README and the header line of its user files were read, to give the made-up files the same layout. No row was read or copied.
- No code for the event counts, the panel or the estimates was published.
- Places searched at scoring (22 and 23 December 2026): the arXiv page, both authors' pages, the lab's GitHub account, Crossref, Zenodo, DataCite, GitHub, Hugging Face and web searches: no package. OSF, openICPSR and Harvard Dataverse could not be searched (server errors or refusals).
- A later version (arXiv 2403.01964) is a different paper with other data and results. It was not used.

## 3. What was improved
- `code/`: one command runs the chain. It reads one user list per country (Italy treated, Austria and France control), keeps the events of listed users from the GH Archive hourly files of 27 March to 11 April 2023, counts events by user and day, keeps the sample users, builds the balanced user-day panel and estimates Table 1 (all four outcomes, users with and without affiliation, panels A and B) with user fixed effects, a Post dummy and errors clustered by user. It also runs the event study of equation 1 as a diagnostic.
- `code/settings.py`: every open choice is one switch with its place in the paper.
- `test/`: a generator of made-up files in the layout of the real ones, with the truth the tests compare with, and the tests.

## 4. How it was checked
All checks ran on made-up files (about 6,200 made-up users, 182,000 made-up events in 384 hourly files).
- The built user-day panel equals the generator's own truth cell by cell (Release, Output, PushPull, all events) and in its users and rows: passed.
- The regression coefficient equals the difference in differences of the four group means, for every panel and group: passed.
- On a large made-up panel with a known effect of -0.02, the estimate is -0.0195 (standard error 0.0010): within 3 standard errors, passed.
- Five planted errors were each caught: Release counted instead of an indicator; the day taken from local time instead of UTC; users without events dropped (unbalanced panel); Spain added to the control; a case-sensitive join of logins.
- No printed number of the paper appears in the code or in the generator.
- A second run from a clean copy gave the same output files.
- Second check (29 December 2026), by a new agent: its own version, written from the paper before reading this code, gave the same coefficient and standard error on the made-up files (-0.012169, 0.009294). Two errors it planted passed the first tests: a panel-A post day shifted by one in the settings (the test's truth read its days from the same settings) and standard errors not clustered by user. Two checks were added to the tests: the panel days typed from the paper, and the clustered standard error computed independently from each user's change between the two periods. Both errors are now caught. No output of the code changed.

## 5. What it does not do
- It was never run on the authors' data or on the real GitHub data, so it says nothing about whether the printed -0.012 or the 50 percent can be obtained.
- It does not collect the user lists. That needs the GitHub GraphQL API with a signed-in token, and the authors' location searches are not given in the paper.
- It does not rebuild Tables 2 and A.2, Figure B.1 or the Google Trends and Tor analysis of section 5.

## 6. Choices the paper does not state
Each is a switch in `code/settings.py`; the reasons are in the build's frozen note.
- Which listed users enter the sample: those with at least one public event between 27 March and 11 April 2023. This is the choice we are least sure of.
- Affiliation: the company field of the user is not blank.
- The day of an event: its UTC date (Figure B.1 is drawn in UTC).
- Logins joined without regard to letter case; a login listed in two countries is dropped.
- The model of Table 1: user effects, Treat x Post and Post, no day effects (Post is reported). The small-sample factor of the clustered errors follows Stata's fixed-effects estimator.
- The percent: the coefficient over the mean of Release in the estimation sample.
- Panel B: the printed N implies seven days per user, but the header names six days; the six named days are used.
- Events: the paper says "log of" the count but not how zero counts are treated, and Table A.1 prints a negative mean that log(1 + n) cannot give. The default, log(1 + n), is not the authors' transform.
- The event study: days 28 March to 6 April and 11 April, with 31 March left out, read from equation 1 and the note of Figure 1.

## 7. How to get the data
- GitHub events: GH Archive, https://www.gharchive.org, free, one file per UTC hour (about 100 MB each; 384 files for the window). The authors used the copy on Google BigQuery.
- User lists with location and company: the GitHub GraphQL API, free with a GitHub account and token. The authors' lists are not published. This improvement obtained neither; the repository holds no data.

## 8. How to run it
Python 3.11 with numpy and pandas. `python3 code/run_all.py <inputs folder> [<out folder>]`, where the inputs folder holds `users/github_users_merged_<country>.csv` and `gharchive/YYYY-MM-DD-H.json.gz`. Tests: `python3 test/make_fake.py <folder> 1`, then `python3 code/run_all.py <folder> out` and `python3 test/test_build.py <folder> out/test_results.txt`. About 20 seconds in all.

## 9. Files
- `code/`: settings.py (the switches), pipeline.py (the steps), run_all.py (one command).
- `test/`: make_fake.py (made-up files and their truth), test_build.py (checks and planted errors).
- `out/`: the outputs of the run on made-up files (table1.tsv, main.txt, event_study.tsv, sample_counts.tsv, checks.txt, choices.tsv, test_results.txt). They are not results of the study.
