# Workbrief 🍕

One click. Two pizzas. Somewhere, a retry went rogue.

Workbrief helps you and your coding agent figure out what happened, pick a fix, and test it. One question at a time.

## Why

Because I needed a streamlined way to turn a rough idea into working software with my coding agent and stay in the loop on the decisions that matter.

## How does it work?

Tell Workbrief what you want to build, understand, or fix. Your agent looks through the project, then asks one question at a time.

- **Set the pace.** Pick a question count for each stage or say “infinite” to keep digging.
- **Make the call.** Pick an option, ask why the agent recommends it, or write your own answer.
- **See the big picture.** Say “visualize” to see diagrams, decisions, and the plan as it takes shape.
- **Give the go-ahead.** Agree on how to test the result and approve the plan before coding starts.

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
