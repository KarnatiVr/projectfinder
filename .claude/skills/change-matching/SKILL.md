---
name: change-matching
description: Change how projects are matched to people, what the feed shows, or the fit score and its reasons.
---

- Scoring is `backend/app/domain/matching.py`. The weights must add up to 100, and a test checks it.
- Every reason carries a sentence that explains its points. If points are missing, the sentence says why.
- A reason with `is_met=False` is a gap. No gaps means "strong", exactly one means "one change away". A missing interest
  is never a gap, and is shown in grey.
- What goes in which part of the feed is `ProjectService.feed`. A project appears once, in its best place.
- Owners read other words for the same reasons: `frontend/src/components/FitReasons.tsx`.
- Don't add anything about who a person is, such as gender, religion or college. Only what they can do and when.

Change the test in `tests/test_domain.py` first, then the rule. Then look at `/feed` with `python -m app.seed` data.
