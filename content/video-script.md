# Why GovernMind changed its mind

English narration for a local walkthrough of the synthetic review queue. The video uses synthetic speech. The Hindsight segment shows source code with the content expression abbreviated. No hosted service was called.

## Screen cues and narration

### 00:00 — Sixty decisions. One steward.

Show review queue · Nimbus Health & Pay.

Welcome to Govern Mind, a data governance project by Akshay Sekhar. Imagine reviewing sixty requests, and knowing that somewhere, a colleague already answered the very same question. Which ticket would you trust?

### 00:13 — What does Growth need?

Show review queue · GOV-301.

Here's the first case. Growth wants individual card transactions for a churn model. If you read the last sentence, there's a clue. A weekly total would do the job.

### 00:24 — Protect raw card data.

Show policy · POL-PCI-02.

Under this company's policy, raw card numbers stay with payment operations. An approved aggregate view could be fine. But how do we know whether anybody approved one?

### 00:34 — Same policy. Different answer.

Show policy · Compare memory.

Look at the left side. Without memory, the agent says deny access. That's defensible. It also leaves the analyst stuck. On the right, three prior decisions give the steward a more useful option.

### 00:47 — Read the original reason.

Show evidence · GOV-221.

Open ticket two twenty one. Growth can use weekly aggregates for ninety days. The raw numbers stay restricted. That distinction matters when I click approve. I'm accepting the narrow recommendation.

### 00:59 — A new decision is on record.

Show evidence · 12 → 13 memories.

Watch the counts. There are now fifty nine open items, one completed review, and thirteen memories. This run uses the local ledger and synthetic cases. It never grants access to a real database.

### 01:12 — Keep a record you can check.

Show evidence · Memory inspector.

In the memory inspector, the newest record shows the field, the outcome, and the tickets that informed it. This gives me a way to check the explanation against what the steward actually approved.

### 01:23 — Try another table.

Show recall · GOV-313.

Now I search for ticket three thirteen. The request concerns the transactions table. That's a different table in the same payments domain. Notice the match count. It's four now.

### 01:34 — The last review becomes evidence.

Show recall · GOV-301 → GOV-313.

And there's the ticket we just approved. The column, policy and purpose match. An exception has a tighter scope. A temporary hold on one table shouldn't quietly spread to the next one.

### 01:45 — Which memories qualify?

Show recall · app/memory.py.

Here's where Hindsight fits when connected. We retain each decision with a stable document identifier. On recall, we request strictly matching tags, then check the returned identifiers against local records. These are the actual adapter calls. The hosted service is off for this walkthrough.

### 02:03 — Two precedents disagree.

Show correction · GOV-308.

Now for the awkward case. Finance has two earlier decisions. One allows a read only view, and one limits access to aggregates. The agent asks for clarification. It won't let me wave the conflict through.

### 02:17 — Make the limit explicit.

Show correction · Steward decision.

I choose read only access, restrict the reason to reconciled monthly totals, and acknowledge the conflicting precedent. The save button becomes available. That's the step that makes this a deliberate correction.

### 02:29 — Look at the next finance request.

Show correction · GOV-320.

When I open another matching request, I see the corrected outcome and a reference to ticket three oh eight. The earlier records still exist. The resolution tells the agent which one to follow.

### 02:41 — A code shared by many people.

Show classification · marketing.ref_code.

Classification works the same way. This marketing reference looks like a personal identifier. A prior review explains that it marks a campaign shared across customers. That changes the proposed label.

### 02:53 — 36 to 55 correct out of 60.

Show evaluation · Local replay.

Finally, we replayed sixty synthetic cases twice, starting with empty memory. Agreement with the expected decisions rose from thirty six to fifty five. The cases repeat on purpose, so this measures reuse of corrections, not performance on unseen organizations.

### 03:10 — Consistency fell. Why?

Show evaluation · 100% → 80.2%.

The surprise was consistency. It fell from a hundred percent to just over eighty. A rule that repeats the same mistake gets a perfect consistency score. Correcting it makes the first answer disagree with later ones.

### 03:23 — What changed the answer?

Show audit · GovernMind.

That's why I'd start with the audit trail. Pick a decision. Find the evidence that changed it. Then ask whether that evidence belongs here. That's the test I want a governance agent to pass.
