# AI Code Review Agent

An AI agent that automatically reviews GitHub pull requests. When a PR is opened, it reads the changes **and the full files they touch**, looks for real bugs, and posts a review comment on the PR, with no human running anything.

<img width="1133" height="728" alt="image" src="https://github.com/user-attachments/assets/871916f9-4f87-4601-8ebe-9d6d8e86352c" />

*The agent caught a bug in code that was not part of the diff (see "How it works" below).*

## Live demos

These are real PRs in this repo, reviewed automatically:

| PR | Planted bug | What the agent said |
|---|---|---|
| [#1](https://github.com/srushtiipatel/ai-code-review-agent/pull/1) | SQL injection (query built with an f-string) | Flagged as high severity, suggested a parameterized query |
| [#2](https://github.com/srushtiipatel/ai-code-review-agent/pull/2) | Off-by-one in a loop (last item skipped) | Flagged, suggested iterating over all items |
| [#4](https://github.com/srushtiipatel/ai-code-review-agent/pull/4) | One-line change to `get_names` that breaks `print_banner` | Flagged, even though `print_banner` is not in the diff |

## How it works

1. A pull request is opened. A **GitHub Actions** workflow starts the agent.
2. The agent downloads the **diff** (the changed lines) through the GitHub API.
3. It also fetches the **full version of each changed file** (the "context" step). This is what lets it notice when a small change breaks code elsewhere in the file, and when a suspicious-looking line is already handled by a guard further up.
4. It sends both to an LLM (`openai/gpt-oss-120b` on Groq, temperature 0) with a strict prompt: report only problems caused by the changed lines, and check the full file first.
5. The model replies in **structured JSON** (file, line, severity, problem, fix).
6. The agent turns the JSON into a readable comment and posts it on the PR.

The PR text, diff and file contents are treated as data, not instructions, to reduce prompt-injection risk. Posting is also behind a `--post` flag when you run it by hand.

## Evaluation

A review bot that gives wrong comments gets ignored, so I measured it. `evaluate.py` runs the agent on a small test set in `test_cases/` and scores it automatically:

- `bug*.diff` files contain a planted bug. The agent must report the **right** bug (checked by keywords).
- `clean*.diff` files are safe changes. The agent should report **nothing**.
- Some cases have a `.context.txt` file holding the full file.

**Results on my 8-case test set (5 bug cases, 3 clean cases):**

| Version | Bugs caught | False alarms |
|---|---|---|
| Diff only | 5/5 | 1/3 (33%) |
| Diff + full-file context + stricter prompt | 5/5 | 0/3 (0%) |

The false alarm in the first version: the agent warned that a value could be `None` and crash, but the unchanged code above the change already handled that case. It could not see that code, so I gave it the full file. Note that I changed the context and the prompt rule together, so I can't say which of the two fixed it.

```
bug1.diff           bug       right bug       PASS
bug2.diff           bug       right bug       PASS
bug3.diff           bug       right bug       PASS
bug4.diff           bug       right bug       PASS
bug5.diff           bug       right bug       PASS
clean1.diff         clean     no issues       PASS
clean2.diff         clean     no issues       PASS
clean3.diff         clean     no issues       PASS
Bugs caught:  5/5 (100%)
False alarms: 0/3 (0%)
```

**Limits:** 8 cases is small and most bugs are textbook examples I wrote, so these numbers show the approach works, not that it is production-ready. The model also gives different answers across runs without `temperature=0`, which is why that setting is on.

<img width="1600" height="614" alt="image" src="https://github.com/user-attachments/assets/942a02eb-1bd5-4fa1-8773-b4b580f75364" />

## Run it yourself

Requirements: Python 3.10+, a free [Groq](https://console.groq.com) API key.

```bash
pip install -r requirements.txt
```

Create a `.env` file (it is git-ignored):

```
GROQ_API_KEY=your-groq-key
GITHUB_TOKEN=your-github-token   # needs Pull requests: read/write on the repo
```

Review a PR (prints the review, posts nothing):

```bash
python review_pr_groq.py https://github.com/OWNER/REPO/pull/123
```

Add `--post` to also comment on the PR. Run the evaluation:

```bash
python evaluate.py
```

### Use it on your own repo

1. Copy `review_pr_groq.py`, `requirements.txt` and `.github/workflows/review.yml` into your repo.
2. Add a repository secret named `GROQ_API_KEY` (Settings, Secrets and variables, Actions).
3. Open a pull request. The workflow runs and the agent comments.

## Project structure

```
review_pr_groq.py        the agent: fetch diff + files, review, post comment
evaluate.py              scores the agent on test_cases/
test_cases/              planted-bug and clean diffs (+ optional full-file context)
.github/workflows/       GitHub Actions workflow that runs the agent on new PRs
```

## Limitations and future work

- Only reviews when a PR is **opened or reopened**, not when new commits are pushed.
- Posts one summary comment per PR, not comments on specific lines.
- Looks at at most 5 changed files (8,000 characters each) and truncates large diffs, because of free-tier limits.
- The test set is small. Next step: more and subtler cases, plus real historical PRs with known bugs.
- Compare different models and measure cost and latency per review.
- Run the experiment to separate the effect of the full-file context from the prompt change.

## Tech

Python, GitHub REST API, GitHub Actions, Groq (`openai/gpt-oss-120b`).
