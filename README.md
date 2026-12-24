# niu-assistant

[![Install in Claude Code](https://img.shields.io/badge/Install_in-Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white)](#install)
[![Use with other MCP clients](https://img.shields.io/badge/Use_with-other_MCP_clients-4178F3?style=for-the-badge)](#external-use-of-the-mcp-server)

**A plugin that directs Claude to public Neuroinformatics Unit (NIU) documentation.** It allows Claude to retrieve the relevant information from the documentation when needed. Examples of information retrieved include good practices regarding how to use the cluster, how to organise your data, and recommended NIU packages for different types of analysis.

```mermaid
flowchart LR
    Q["You ask a question<br>in Claude Code"] --> F["find_docs<br>finds the matching pages"]
    F --> R["read_doc<br>reads the pages that fit"]
    R --> A["Claude answers from that page<br>and gives its link"]
```

## For users

### How can this plugin be useful?

- **Without it**, Claude answers from general knowledge, so the answer may not fit the specific SWC setup (e.g. the cluster's partitions, the bastion, the ceph paths).
- **With it**, we can direct Claude to find the information in the documentation first, then answer from it and give you the reference. If the documentation does not cover the question, it says so instead of guessing.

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

| Area | Documentation |
|---|---|
| Organise | NeuroBlueprint, datashuttle, project templates |
| Compute | the SWC cluster (SSH, SLURM, GPUs), Jupyter and VS Code on a node, ceph storage, SLEAP on the cluster |
| Analyse | movement, BrainGlobe, photon-mosaic, electrophysiology |
| Share | licences, data sharing, GIN |

Currently, the documentation provided to Claude comes from the public docs of the NIU how-to guides,
[movement](https://github.com/neuroinformatics-unit/movement),
[BrainGlobe](https://brainglobe.info),
[photon-mosaic](https://github.com/photon-mosaic/photon-mosaic),
[datashuttle](https://github.com/neuroinformatics-unit/datashuttle) and
[NeuroBlueprint](https://github.com/neuroinformatics-unit/NeuroBlueprint).

### Prerequisites

1. **Claude Code**, in a terminal or as the VS Code extension. See the
   [setup guide](https://code.claude.com/docs/en/setup); in short:

   ```bash
   curl -fsSL https://claude.ai/install.sh | bash   # macOS, Linux
   ```

   ```powershell
   irm https://claude.ai/install.ps1 | iex   # Windows PowerShell
   ```

2. **[uv](https://docs.astral.sh/uv/)**: the plugin starts its server with
   `uv run`, so it must be on your path.

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh   # macOS, Linux
   ```

   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"   # Windows
   ```

   If `claude` or `uv` is not found afterwards, open a new terminal or
   restart VS Code.

### Install

In the terminal, after executing `claude`, you can install the plugin by
typing:

1. `/plugin marketplace add neuroinformatics-unit/niu-assistant`, and then
2. `/plugin install niu-assistant@niu`.

In the Claude Code extension for VS Code, you can also type `/plugins` in
the chat, which opens a panel to add the marketplace and install the plugin.

You can do the same from a shell, without starting a session:

```bash
claude plugin marketplace add neuroinformatics-unit/niu-assistant
claude plugin install niu-assistant@niu
```

> [!IMPORTANT]
> Turn on auto-update, so you get new documentation and features as they come out.
> Claude Code only auto-updates its official marketplaces, so you need to switch it on
> for this one: run `/plugin`, open the **Marketplaces** tab, select `niu` and choose
> **Enable auto-update**.

### Updating the plugin

In a session that was already open when you installed or updated the
plugin, run `/reload-plugins` first.

### If the tools don't appear

The server needs no install, so it should start at once, unless `uv` has to
download a Python 3.11 or newer interpreter first. If Claude answers
without the docs anyway, run `/mcp` and choose **Reconnect** for `niu`: a
client that gave up on an earlier, slower version waits before trying
again. Setting `MCP_TIMEOUT` to a higher number of milliseconds before
starting Claude Code gives a slow machine more room.

### Usage

Once installed, the plugin is ready to use in both the Claude Code terminal
interface and the chat in the VS Code extension. The extension shares
plugins with the terminal, so there is nothing else to set up.

The skill should be picked up by Claude when someone asks how to log in to
or run jobs on the SWC HPC cluster, mount ceph on Ubuntu, keep a
cookiecutter project up to date, choose a software licence, share data or
use GIN, organise a project's data folders with NeuroBlueprint, get started
with extracellular electrophysiology, or install and use movement,
BrainGlobe, photon-mosaic or datashuttle.

You can also force Claude to use the plugin by typing `/niu-docs` before
your question.

## For developers

### How it works

The provided plugin is a convenience wrapper that adds a skill and prompting around two tools: `find_docs` (retrieves which pages match a question, with links) and `read_doc` (reads one page in full). A page is one markdown file of the documentation.

The server speaks the MCP stdio protocol (JSON-RPC over standard input and output) with the standard library, so it has no dependency to install. `.mcp.json` runs it straight from the plugin folder, which keeps the start well inside the time a client waits for it.

These tools refer to a list of documentation sources held in [`niu_assistant/index.toml`](niu_assistant/index.toml). This file lists each documentation resource with a one-line summary and pins its source repository to a release tag or commit. Documentation pages are read from GitHub at the specified pin when a question needs them. Updating the pin of a documentation reference should be a deliberate commit, followed by an evaluation run.

### External use of the MCP server

The plugin wraps an MCP server that exposes the two tools, `find_docs` and
`read_doc`, so they can be reused in other plugins or MCP clients and
tested on their own.

An agent could approximate them with generic web and search tools, but we
define them explicitly to keep the answers within the curated
documentation, guide tool use more reliably, and make an agent's behaviour
easier to trace and evaluate.

To use them from another MCP client, add this to its MCP configuration
(for another Claude plugin, the `.mcp.json` file at its repository root):

```json
{
  "mcpServers": {
    "niu-docs": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/neuroinformatics-unit/niu-assistant", "niu-assistant"]
    }
  }
}
```

`niu-docs` is only a local name and can be any key; the client starts the
`niu-assistant` command with `uvx` and calls the two tools through it.
`uvx` builds the package the first time, so a client of its own should
allow for that; a checkout can be started without any build, the way
`.mcp.json` does it:

```json
{
  "mcpServers": {
    "niu-docs": {
      "command": "uv",
      "args": ["run", "--no-project", "--directory", "/path/to/niu-assistant", "python", "-m", "niu_assistant.server"]
    }
  }
}
```

### Test

The pytest test suite covers the deterministic parts of the plugin, without
calling a model:

```bash
uv run --extra dev pytest
```

It checks that every source in `index.toml` is pinned, and uses the ten
questions in [`evals/questions.json`](evals/questions.json), each with the
page that should answer it and the facts a correct answer must contain, to
check that each question names an indexed page and that this page is in the
top three search results.

### Evaluation

The answers are only as good as the model using them; the evaluation
measures this for Claude models. It uses the same questions in
[`evals/questions.json`](evals/questions.json). A question passes only if
the answer read the expected page and contains the required facts, so an
answer from the model's own memory does not count. For now the evaluation
runs locally only, not in CI.

```bash
uv run niu-assistant-eval --model claude-sonnet-5-5 --effort medium
```

This asks each question twice through Claude Code, on your own login, with
this checkout as the plugin. Pass a full model ID rather than an alias such
as `sonnet`: an alias moves to each new release, and the evaluation would
change model without anyone deciding it.

The run produces two outputs:

- `evals/results/scores.csv`, one row per question per run, with the model
  ID that answered and the Claude Code version. Commit it, so the next run
  has something to compare against.
- `evals/results/<model>-<effort>/<time>/results.json`, the answers, which
  stay on your machine for reading a failure.

The printed summary compares with the previous run of the same model and
effort, and flags:

- questions that passed on every repeat before and now fail on every repeat;
- questions that pass on some repeats only;
- a change of model ID.

### Adding a documentation source

1. **If this is a new source, add the source block to `index.toml`.** Add a
   `[[source]]` with its repository, docs folder and pin (tag or commit).
2. **Then add the page.** Add a `[[source.page]]` entry under its source,
   with a one-line summary written after reading the page at the pinned
   version.
3. **Consider adding a question for evaluation** in `evals/questions.json`.
4. **Update the four places that say what the assistant covers**, if the
   source or page adds a new topic:
   - `skills/niu-docs/SKILL.md` (`description`)
   - `niu_assistant/server.py` (`INSTRUCTIONS`)
   - `.claude-plugin/plugin.json` (`description`)
   - "What it covers" in this README

   These descriptions tell the model when to call `find_docs` or
   `read_doc`. If they don't mention the new topic, questions about it will
   not reach the tools.
