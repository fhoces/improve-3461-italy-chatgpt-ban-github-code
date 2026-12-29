"""Every open choice of the build, one switch each, with its place in the paper.

Paper: Kreitmeir and Raschky, "The Unintended Consequences of Censoring Digital Technology - Evidence from Italy's
ChatGPT Ban", arXiv 2304.09339 version 1 (April 2023). Page numbers are those of the PDF.
The reasons are in log/frozen.txt, section 5.
"""

# Page 4: "GitHub users in Italy (treatment), Austria and France (control)".
TREATED = ["italy"]
CONTROL = ["austria", "france"]

# Page 4: data window "March 27th - April 11th 2023". Used by SAMPLE_RULE.
WINDOW_FIRST = "2023-03-27"
WINDOW_LAST = "2023-04-11"

# Page 5: lists and events "joined via the unique GitHub user login". GitHub logins are case-insensitive.
LOGIN_CASE_INSENSITIVE = True

# Not stated. A login listed in two countries has no single country: drop it. Repeats within a country: keep one.
DROP_LOGINS_IN_TWO_COUNTRIES = True

# Page 5: "users who have entered an organisational affiliation (i.e. company, research organisation)".
# The user lists hold only the company field for this: affiliated = company not blank.
AFFILIATION_FIELD = "company"

# Not stated (how the sample users were kept from the lists). "active_in_window": at least one public event between WINDOW_FIRST and
# WINDOW_LAST. Other values: "all_listed", "active_in_panel_days".
SAMPLE_RULE = "active_in_window"

# Figure B.1 and footnote 8: GH Archive time is UTC; the figure is drawn in UTC. "UTC" or "local" (UTC+2, footnote 8).
DAY_CLOCK = "UTC"
LOCAL_OFFSET_HOURS = 2

# Page 5: Release is "an indicator variable that switches to one if the user has recorded at least one release event".
RELEASE_AS_INDICATOR = True

# Page 5, after Holub and Thies (2023): Output = Push, Pull Requests, Pull Request Comments, Commit Comments, Create, Issues.
OUTPUT_TYPES = ["PushEvent", "PullRequestEvent", "PullRequestReviewCommentEvent", "CommitCommentEvent",
                "CreateEvent", "IssuesEvent"]
# Page 5: "the sum of Push and Pull events".
PUSHPULL_TYPES = ["PushEvent", "PullRequestEvent"]
RELEASE_TYPE = "ReleaseEvent"

# Page 5: "(log of) number of total GitHub events". Transform not stated; Table A.1's negative mean rules out
# log(1 + n). Events = log(n + EVENTS_LOG_SHIFT). Side outcome only.
EVENTS_LOG_SHIFT = 1.0

# Balanced panel: every sample user on every panel day, zero when no event (Table 1 prints N as four times a whole number of users).
BALANCED_PANEL = True

# Table 1 headers and page 6. Panel B: footnote 7 drops Good Friday (7 April); the text's "Monday (April 11th)" is a
# Tuesday in 2023; the date is kept.
PANELS = {
    "A": {"pre": ["2023-03-27", "2023-03-28"], "post": ["2023-04-03", "2023-04-04"]},
    "B": {"pre": ["2023-03-27", "2023-03-28", "2023-03-29"], "post": ["2023-04-05", "2023-04-06", "2023-04-11"]},
}

# Table 1 note: user fixed effects, errors clustered by user. Post enters as a regressor (it is reported).
CLUSTER = "user"
SMALL_SAMPLE = "stata_xtreg"   # G/(G-1) * (N-1)/(N-K); or "none"

# Page 7: "the mean of Release in the sample". "sample" = all days and both groups of the estimation sample;
# other value: "treated_pre".
PERCENT_BASE = "sample"

# Equation 1 and the note of Figure 1 (diagnostic only): leads tau -3..-1, lags 0..4, 31 March left out.
EVENT_DAYS = {-3: "2023-03-28", -2: "2023-03-29", -1: "2023-03-30", "ref": "2023-03-31",
              0: "2023-04-03", 1: "2023-04-04", 2: "2023-04-05", 3: "2023-04-06", 4: "2023-04-11"}

# Which column of Table 1 is the main output: panel A, users with affiliation, Release.
MAIN = {"panel": "A", "affiliated": True, "outcome": "Release"}
