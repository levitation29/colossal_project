# Colossal Cave in the fewest turns

- **Website:** https://levitation29.github.io/colossal_project/
- **Paper (PDF):** [Colossal Cave in the fewest turns](https://levitation29.github.io/colossal_project/files/colossal_fewest_turns.pdf),
  by Kevin Normoyle and Trevor Deosaran (also in this repository as `files/colossal_fewest_turns.pdf`)

This repository holds the published website of a project to finish *Colossal Cave Adventure* (Crowther and Woods,
350-point version) with a full 350 points in as few game turns as possible, played live and hands-off.

- **Record:** 350 points in **225 turns** (run 81, 9 December 2026), tied by runs 84, 111 and 114. It's the fewest turns known to us,
  not a proven optimum.
- **Route:** FKT25, 223 turns without dwarf trouble, and at least 224 in live play, because the pirate's robbery
  adds a pickup.
- **How:** the route was found by search over errands on a simulator of the game; restart rules were tuned in
  simulation and checked against the live games; every live game was played by an autoplayer, with no human typing.

## What's on the site

- The story of the record runs, with transcripts and how-it's-done write-ups.
- How the game works where it matters: dwarves, the pirate, the closing clock, the mazes, the magic words.
- The simulator, the route search and the exact search, with the lower bounds.
- Restart policies, learning from play, and how an AI model did most of the work under direction.
- Open problems, a FAQ, a glossary and downloads.

## Authors

- **Kevin Normoyle** directed the project.
- **Trevor Deosaran** wrote and runs the TnT Stories Messenger bot, on which every live game was played. You can
  play it yourself: https://www.facebook.com/trinistories/ (press Message).
- **Claude Opus 5.5** (Anthropic) wrote and ran the tools and played the games, under Kevin's direction.

The game is by Will Crowther (1975-76) and Don Woods (1977). The simulator is built on Brandon Rhodes's
python-adventure port (Apache License 2.0).

## About this repository

- It contains only the **built** site: HTML pages, figures and downloadable files. It's generated from the
  project's sources and replaced as a whole on every release, so a change made directly here would be lost. To
  suggest a correction, email us (below).
- Each page shows its version and build date. `facts.json` holds the key numbers the pages and the paper are built from.
- The paper's newest version is always `files/colossal_fewest_turns.pdf`; its version and date are on its first page.

## Licences

- Text and data: Creative Commons Attribution 4.0 (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/).
- Code: MIT (see `LICENSE`).
- Quotations and figures from other works remain under their owners' terms and are cited where used.

## Contact

Results, corrections and questions: **levitation29yahoo@gmail.com**
