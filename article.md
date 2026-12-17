# Why I check every ticket Hindsight recalls

I made a data governance agent more accurate and watched its consistency score drop nearly twenty points. The most instructive example was a column full of campaign codes.

In our synthetic review queue, a field called `ref_code` appears across five marketing tables. Our baseline treats the field as personal because an opaque reference could identify someone. The steward knows that every customer who sees the same campaign gets the same code. After the first correction, the agent can use that convention on the next four reviews.

The baseline gets all five wrong. It earns a perfect consistency score.

That result changed the question I wanted to ask about memory. When an agent changes its mind, can I open the earlier decision that changed it, check its scope, and see whether a human actually endorsed it?

![GovernMind compares the same marketing code with and without a prior decision](content/images/campaign.png)

## One request, two defensible answers

I built [GovernMind](https://github.com/zorox06/Hackwithhyd) around a data steward’s review queue. A Next.js interface shows the proposed decision, the relevant policy, a confidence estimate and the earlier tickets that might apply. FastAPI handles the review. SQLite stores the record of what the steward decided. We integrated [Hindsight, an open-source agent memory system](https://github.com/vectorize-io/hindsight), to retain these decisions in a shared bank and retrieve relevant evidence when another request arrives.

Take ticket GOV-301. An analyst in Growth wants raw card transactions to model churn. The request also says that weekly totals would meet the reporting need. Under our fictional company's cardholder policy, only Payments Operations can see raw card numbers. What should the analyst get?

With only the policy, our rules recommend denying the request. There's no evidence of an approved alternative. Switch memory on and GOV-221 appears alongside two other decisions. A steward previously approved weekly aggregates for Growth, subject to a ninety-day review. The new recommendation offers that narrower option. Both answers keep the card numbers restricted.

![The same request gets a denial on the left and an aggregate-only option on the right](content/images/compare.png)

This is why I wanted the comparison on the same screen. A single answer that said “aggregate only” would leave me guessing whether the agent had spotted a relevant exception, invented a plausible alternative or simply repeated the request. With the comparison open, I can inspect the evidence for the one thing that changed.

## Decide what a memory can establish

The useful distinction in [Vectorize’s introduction to agent memory](https://vectorize.io/what-is-agent-memory) is that earlier interactions can affect later behavior. In a review queue, I want to be precise about which part of an interaction deserves that influence. An analyst asking for data establishes a business need. A steward approving a particular view establishes a precedent. Mixing those two records would let a request become evidence for its own approval.

Our retention path starts after the steward acts. We record the proposed and final outcomes, reason, ticket, applicable policy, any conditions, and citations. We check for common personal identifiers before writing. The memory adapter sends Hindsight a short description and metadata. It uses the ticket as the document ID so a retry refers to the same decision.

I kept the ledger because the interface needs an exact answer to a mundane question. What did the steward see when they clicked Approve? A generated summary might omit a condition. The saved decision preserves the citations and conditions even when later reviews resolve a disagreement differently.

![Retention and recall calls in the Python adapter, with the content expression shortened](content/images/adapter.png)

A remote write can fail after the local transaction commits. GovernMind marks the record as pending and makes it available locally. The steward can retry delivery from the memory inspector. That’s also why changing banks requires pairing the new bank with a separate ledger. A delivery flag belongs to one destination.

## Give retrieval a boundary

The part of the [Hindsight documentation](https://hindsight.vectorize.io/) I care about most here is tag filtering. Our Python adapter sends the request description as the query and a scope tag as a separate constraint.

```python
space = workspace.get()
tags = [tag(scope(i))]
if space:
    tags.append(space + ":" + tag(scope(i)))
response = remote.recall(
    bank_id=bank(),
    query=i["summary"],
    tags=tags,
    tags_match="any_strict" if space else "all_strict",
    max_tokens=1600,
)
ids = {m.document_id for m in response.results}
```

For ordinary reviews, the scope includes the domain, case type, column, policy and request description. That lets a card decision move from one payments table to another while keeping unrelated requests out. For an exception we substitute the exact asset for the domain. A litigation hold covering one archive shouldn't extend the retention clock for a neighboring table.

There’s an obvious cost. We include the exact description in the signature. A harmless rewrite of a sentence can lose a useful match. The digest gives us predictable equality and says nothing about the meaning of two different strings. If I broadened this system, I’d first separate the requester’s role, intended use and requested data granularity into validated fields. Then I’d test paraphrases alongside requests that sound similar but ask for broader privileges.

After retrieval we check document IDs against the eligible local records. An unknown ID cannot become a citation just because it ranked highly. We also include eligible writes that haven't synced yet. The code in [the memory adapter](app/memory.py) makes that choice explicit.

```python
return [
    m for m in cached if m["id"] in ids or not m["synced"]
], "Hindsight + local ledger"
```

## What happens when two stewards disagree?

Open GOV-308. Finance needs reconciled monthly totals. One ticket permits read-only access. Another permits only aggregates. Returning both is good retrieval. Picking the first one would make a permissions decision depend on ordering.

![Two conflicting precedents require a steward to choose a resolution](content/images/conflict.png)

The engine filters expired and unsupported outcomes. It then walks the eligible records from newest to oldest. An explicitly acknowledged resolution closes the earlier disagreement for subsequent matching cases.

```python
for k, m in enumerate(valid):
    if m.get("resolved"):
        valid = valid[: k + 1]
        break
rejected = any(m["outcome"] == "Rejected" for m in valid)
conflict = rejected or len({m["outcome"] for m in valid}) > 1
```

The steward chooses read-only access, explains that Finance may view monthly reconciled totals only, and acknowledges the conflicting precedent. The next matching request cites GOV-308. The older tickets remain available for inspection. A rejected proposal also triggers a review because rejecting a recommendation doesn't tell us which alternative the steward would accept.

## What the replay actually measures

I ran the same 60 synthetic cases twice. Both passes started empty. The first used local policy rules alone. In the second, we scored each prediction before feeding the expected steward decision into memory. That ordering prevents the current answer from leaking into its own prediction. Neither pass used the example tickets visible in the interface, a hosted Hindsight instance or a language model.

Agreement rose from 36 to 55 correct answers. On ten benign fields, false positives fell from ten to two. The [full replay report](docs/EVAL_RESULTS.md) lists the remaining misses. The repeated patterns are intentional. They make this a test of whether a correction carries forward within a known scope. They don’t tell us how effectively a hosted retriever handles novel wording.

![Agreement over a rolling window of ten cases](docs/learning.png)

Pairwise consistency fell from 100% to 80.2%. For the five campaign codes, there are ten possible pairs. Four pairs include the first, incorrect answer. The six pairs among the later, corrected answers agree. I’d much rather find that pattern in the logs than celebrate five identical errors.

## What I’d keep in another agent

**Keep the source decision accessible.** A citation should let a reviewer inspect the original scope and conditions in a few seconds.

**Test the near miss.** Follow a successful recall with a different department or an expired exception. The system needs to know when to leave a memory alone.

**Make disagreements visible.** Ask a human to settle competing decisions and preserve the reason they chose one.

**Score the first attempt separately.** A model can look excellent on the fifth repetition and still be poor at unfamiliar cases. My next evaluation would separate first encounters, genuine repeats and misleading similarities. I’d start by rewriting the Growth request three ways and changing the requested permissions in just one of them.

Built by Akshay Sekhar · [Code.in](https://code.in/)
