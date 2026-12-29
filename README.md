# Improvement of "The Unintended Consequences of Censoring Digital Technology: Evidence from Italy's ChatGPT Ban" (Kreitmeir and Raschky)

arXiv 2304.09339, version 1 of 18 April 2023, https://arxiv.org/abs/2304.09339v1

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the
paper by the census project, that goes from lists of GitHub users with their locations and the hourly GH Archive event files to a
user-day panel and the difference-in-differences of Table 1 (Italian users against users in the control countries, before and after the
ban), with tests on made-up files. Everything is in `improved/`. It holds none of the authors' materials and no data on real users.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2304.09339v1. The authors' repository of collection scripts, named in the paper, no longer
  answers at its address; the authors published no code or data of the analysis.
- **GitHub activity**: the public GH Archive hourly files, https://www.gharchive.org (about 108 MB each).
- **User lists**: assembled by the authors from the GitHub interface; not published.

## Running

Python 3.11 with numpy and pandas. From `improved/`:

    python3 test/make_fake.py <folder> 1                   # made-up user lists and hourly files
    python3 code/run_all.py <folder> out                   # panel and Table 1
    python3 test/test_build.py <folder> out/test_results.txt   # checks and planted errors
