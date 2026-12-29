# Workbrief 🍕

One click. Two pizzas. Somewhere, a retry went rogue.

Workbrief helps you and your coding agent figure out what happened, pick a fix, and test it. One question at a time.

## Why

Because I needed a streamlined way to turn a rough idea into working software with my coding agent and stay in the loop on the decisions that matter.

## Paste this into Claude Code or Codex

```text
Use Workbrief in my current project. If it's already installed, start it.
Otherwise, clone https://github.com/suraajsamanta/workbrief into ~/workbrief
or reuse that checkout. Follow docs/guide.md to install it for this client.
Read workbrief/SKILL.md from the checkout and start in my original project.
```

The full skill needs repo access and Python 3.10+ on macOS or Linux.

## Follow the pizza

Say **“visualize”** to trace the order. Pick a suggestion or write your own.

![Workbrief traces a duplicate order from checkout to the kitchen and asks where to investigate first.](docs/images/pizza.png)

Once you approve the plan, say **“where are we?”** to check progress. Save room for the regression test.

![A milestone check-in shows the order ID fix, the timeout test in progress, and a suggestion to try ordering seconds.](docs/images/progress.png)

[Setup and shortcuts](docs/guide.md) · [Offline example](examples/invoice.html)
