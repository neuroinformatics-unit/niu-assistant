# niu-assistant

[![Install in Claude Code](https://img.shields.io/badge/Install_in-Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white)](#install)
[![Use with other MCP clients](https://img.shields.io/badge/Use_with-other_MCP_clients-4178F3?style=for-the-badge)](#other-mcp-clients)

**A portal to documentation for systems neuroscience data analysis, inside
Claude Code.** It brings curated pages into your Claude session when a
question needs them: how to use the cluster well, how to organise your data,
and how to use the tools of the Neuroinformatics Unit (NIU). For now it
focuses on what people at the SWC need.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/how-it-works-dark.png">
  <img src="docs/images/how-it-works-light.png" alt="You ask a question in Claude Code; niu-assistant finds the matching page in curated docs; Claude answers from that page and gives its link." width="820">
</picture>

## For users

### What it helps with

- **Without it**, the answers are spread over several documentation sites,
  and Claude answers from general knowledge: a generic answer that may not
  fit the SWC setup (the cluster's partitions, the bastion, the ceph paths).
- **With it**, Claude finds the curated page first, answers from it and
  gives you the link. If no page covers the question, it says so instead of
  guessing.

Questions it can answer, for example:

- How do I log in to the SWC cluster and ask for a GPU in a job?
- How do I run Jupyter or VS Code on a cluster node?
- How do I mount ceph on my Ubuntu machine?
- How should I name my subject and session folders? (NeuroBlueprint)
- How do I move my data from the rig to central storage? (datashuttle)
- How do I load my DeepLabCut or SLEAP tracks into Python? (movement)
- How do I register a brain to an atlas and detect cells in it? (BrainGlobe)
- Which licence should I put on my code?

### What it covers

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/coverage-dark.png">
  <img src="docs/images/coverage-light.png" alt="Organise: NeuroBlueprint, datashuttle, project templates. Compute: the SWC cluster (SSH, SLURM, GPUs), Jupyter and VS Code on a node, ceph storage, SLEAP on the cluster. Analyse: movement, BrainGlobe, photon-mosaic, electrophysiology. Share: licences, data sharing, GIN." width="820">
</picture>

The pages come from the public docs of the NIU how-to guides,
[movement](https://github.com/neuroinformatics-unit/movement),
[BrainGlobe](https://brainglobe.info),
[photon-mosaic](https://github.com/photon-mosaic/photon-mosaic),
[datashuttle](https://github.com/neuroinformatics-unit/datashuttle) and
[NeuroBlueprint](https://github.com/neuroinformatics-unit/NeuroBlueprint).

### Install

You need [Claude Code](https://claude.com/claude-code) and
[uv](https://docs.astral.sh/uv/): the plugin starts its server with `uvx`,
so it must be on your path. Then run:

```bash
claude plugin marketplace add neuroinformatics-unit/niu-assistant
claude plugin install niu-assistant@niu
```

and ask your question in Claude Code as usual. To use it from another AI
app that supports MCP, see [Other MCP clients](#other-mcp-clients).

## For developers

### How it works

Nothing is copied. [`niu_assistant/index.toml`](niu_assistant/index.toml)
lists each page with a one-line summary and pins its source repository to a
release tag or commit; pages are read from GitHub at that pin when a
question needs them. Moving a pin is a deliberate commit, followed by a
benchmark run. The plugin is a skill plus two tools: `find_docs` (pages
matching a question, with links) and `read_doc` (one page in full).

### Other MCP clients

The same two tools run as an MCP server over stdio. Add it to your client's
MCP configuration:

```json
{
  "mcpServers": {
    "niu": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/neuroinformatics-unit/niu-assistant", "niu-assistant"]
    }
  }
}
```

The answers are only as good as the model using them; the benchmark below
measures this for Claude models.

### Benchmark

[`evals/questions.json`](evals/questions.json) holds ten questions, each with
the page that answers it and the facts a good answer must contain.
`uv run --extra dev pytest` checks, without a model, that each question's
page is in the top three search results.

```bash
uv run niu-assistant-eval --model claude-sonnet-5-5 --effort medium
```

asks each question twice through Claude Code, on your own login, with this
checkout as the plugin. An answer passes only if it read the question's page
and contains its facts, so an answer from the model's own memory does not
count. Scores go to `evals/results/scores.csv`, one row per question per run,
with the model ID that answered and the Claude Code version; commit it, so
the next run has something to compare against. The answers stay on your
machine in `evals/results/<model>-<effort>/<time>/results.json`, for reading
a failure. The printed summary flags any question that passed in the
previous run of the same model and effort and now fails on every repeat,
those that pass on some repeats only, and a change of model ID. Pass a full
model ID rather than an alias such as `sonnet`: an alias moves to each new
release, and the benchmark would change model without anyone deciding it.

### Adding a page

Add a `[[source.page]]` entry under its source in `index.toml`, with a
summary written after reading the page at the pinned version. For a new
source, add a `[[source]]` with its repository, its docs folder and a pin.
If the page answers a question worth tracking, add that question to
`evals/questions.json`. A new source or topic also goes into the four
descriptions that say what the assistant covers, or questions about it will
not reach the tools: the skill's `description` in `skills/niu-docs/SKILL.md`,
`INSTRUCTIONS` in `niu_assistant/server.py`, the `description` in
`.claude-plugin/plugin.json`, and "What it covers" in this README with its
picture, `docs/images/coverage-light.png` and `coverage-dark.png`.
