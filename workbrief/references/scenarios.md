# Choose the route by the outcome

Read the matching section. These are investigation prompts for the agent, not a questionnaire. Start where evidence is missing. When the goal changes, reuse the findings and confirm the new route at review.

## 0 → 1

Start with what someone needs to accomplish, even if the user leads with a technology. Ask for must-haves before proposing a scope. Look for today's workaround, real inputs, constraints and a representative success case. If must-haves exceed time or budget, explain the conflict and ask which constraint can change. Design a complete first journey. Plan its acceptance check, then build it.

## System comprehension

Usually finish after Understand. Pin down the question and desired level of detail. For a data journey, follow a representative, sanitized value from entry through transformations, storage, side effects and response. Point to actual files and symbols. Distinguish behavior you observed from behavior inferred from source. Use a short flow diagram and put evidence and exceptions in notes. Let the user zoom in or conclude with a reusable explanation. No implementation by default.

## Feature development

Include modifying or removing functionality. Capture the difference between today's behavior and the desired result with an example. Trace callers, data contracts, UI states and permissions. Consider compatibility, migrations and rollout where relevant. Verify the change and an adjacent behavior that must remain intact.

## Debugging

Ask what evidence the user already has, if any. Accept “none.” Establish expected and observed behavior, environment and a safe reproduction. Trace the failing path. Rank hypotheses and use discriminating checks to eliminate them. Report remaining uncertainty. If diagnosis is the goal, stop there. Otherwise compare fixes and verify with the original reproduction plus a regression check.

## Optimization

Agree on the metric, baseline workload and what must not regress. Locate the bottleneck before recommending a change. Compare likely gain, cost and risk. Repeat measurements under comparable conditions, noting variance, and report before and after alongside correctness checks.

## Exploration

Usually finish after Design. Name the decision and the evidence that would change it. Investigate feasibility, alternatives and reasons to stop. Recommend proceeding, pivoting or stopping, with uncertainty explicit. If an experiment requires building something, agree on scope, budget, stopping condition and disposal in Plan before execution.
