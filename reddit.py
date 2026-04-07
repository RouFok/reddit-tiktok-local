import os
import random
from typing import Dict, List

import praw


SUBREDDITS = ["AITA", "AskReddit", "relationships"]


def _build_reddit_client() -> praw.Reddit:
    client_id = os.getenv("REDDIT_CLIENT_ID")
    client_secret = os.getenv("REDDIT_CLIENT_SECRET")
    user_agent = os.getenv("REDDIT_USER_AGENT")

    if not client_id or not client_secret or not user_agent:
        raise RuntimeError(
            "Missing Reddit credentials. Set REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, and REDDIT_USER_AGENT."
        )

    return praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent=user_agent,
        check_for_async=False,
    )


def _is_valid_submission(submission: praw.models.Submission) -> bool:
    if submission.stickied:
        return False
    if submission.over_18:
        return False
    if not submission.is_self:
        return False
    if submission.score <= 1000:
        return False
    text = (submission.selftext or "").strip()
    if len(text) <= 300:
        return False
    return True


def fetch_viral_post() -> Dict[str, str]:
    reddit = _build_reddit_client()
    candidates: List[praw.models.Submission] = []

    for subreddit_name in SUBREDDITS:
        subreddit = reddit.subreddit(subreddit_name)
        for submission in subreddit.hot(limit=75):
            if _is_valid_submission(submission):
                candidates.append(submission)

    if not candidates:
        raise RuntimeError(
            "No eligible Reddit post found (needs score > 1000 and body length > 300)."
        )

    chosen = random.choice(candidates)
    return {
        "id": chosen.id,
        "subreddit": chosen.subreddit.display_name,
        "title": (chosen.title or "").strip(),
        "text": (chosen.selftext or "").strip(),
        "score": str(chosen.score),
        "url": f"https://www.reddit.com{chosen.permalink}",
    }
