# niu-assistant

[![Install in Claude Code](https://img.shields.io/badge/Install_in-Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white)](#install)
[![Use with other MCP clients](https://img.shields.io/badge/Use_with-other_MCP_clients-4178F3?style=for-the-badge)](#other-mcp-clients)

**A plugin that directs Claude to public Neuroinformatics Unit (NIU) documentation.** It allows Claude to retrieve the relevant information from the documentation when needed. Examples of information retrieved include good practices regarding how to use the cluster, how to organise your data, and recommended NIU packages for different types of analysis. 

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/how-it-works-dark.png">
  <img src="docs/images/how-it-works-light.png" alt="You ask a question in Claude Code; niu-assistant finds the matching page in curated docs; Claude answers from that page and gives its link." width="820">
</picture>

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

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/coverage-dark.png">
  <img src="docs/images/coverage-light.png" alt="Organise: NeuroBlueprint, datashuttle, project templates. Compute: the SWC cluster (SSH, SLURM, GPUs), Jupyter and VS Code on a node, ceph storage, SLEAP on the cluster. Analyse: movement, BrainGlobe, photon-mosaic, electrophysiology. Share: licences, data sharing, GIN." width="820">
</picture>

Currently, the documentation provided to Claude comes from the public docs of the NIU how-to guides,
[movement](https://github.com/neuroinformatics-unit/movement),
[BrainGlobe](https://brainglobe.info),
[photon-mosaic](https://github.com/photon-mosaic/photon-mosaic),
[datashuttle](https://github.com/neuroinformatics-unit/datashuttle) and
[NeuroBlueprint](https://github.com/neuroinformatics-unit/NeuroBlueprint).

### Install

1. **Claude Code**, in a terminal or as the VS Code extension. See the
   [setup guide](https://code.claude.com/docs/en/setup); in short:

   ```bash
   curl -fsSL https://claude.ai/install.sh | bash   # macOS, Linux
   ```

   ```powershell
   irm https://claude.ai/install.ps1 | iex   # Windows PowerShell
   ```

2. **[uv](https://docs.astral.sh/uv/)**: the plugin starts its server with
   `uvx`, so it must be on your path.

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh   # macOS, Linux
   ```

   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"   # Windows
   ```

   If `claude` or `uvx` is not found afterwards, open a new terminal or
   restart VS Code.

3. **The plugin.** In a terminal:

   ```bash
   claude plugin marketplace add neuroinformatics-unit/niu-assistant
   claude plugin install niu-assistant@niu
   ```

   On Windows with only the VS Code extension, `claude` is not on your path.
   Run the copy the extension ships instead, in PowerShell:

   ```powershell
   $claude = (Resolve-Path "$env:USERPROFILE\.vscode\extensions\anthropic.claude-code-*\resources\native-binary\claude.exe" | Select-Object -Last 1).Path
   & $claude plugin marketplace add neuroinformatics-unit/niu-assistant
   & $claude plugin install niu-assistant@niu
   ```

   You can also do it from inside a session: `/plugin marketplace add
   neuroinformatics-unit/niu-assistant` then `/plugin install
   niu-assistant@niu` in the terminal, or `/plugins` in VS Code, which opens
   a panel to add the marketplace and install the plugin.

### Use it

- **In a terminal:** start `claude` and ask your question. In a session that
  was already open, run `/reload-plugins` first.
- **In VS Code:** open the Claude Code panel and ask in its chat. The
  extension shares plugins with the terminal, so there is nothing else to
  set up.


## For developers

### How it works

The provided plugin is a convenience wrapper that adds a skill and prompting around two tools: `find_docs` (retrieves which sources match a question, with links) and `read_doc` (reads one page in full). 

These tools refer to a list of documentation sources held in [`niu_assistant/index.toml`](niu_assistant/index.toml). This file lists each documentation resource with a one-line summary and pins its source repository to a release tag or commit. Documentation pages are read from GitHub at the specified pin when a question needs them. Updating the pin of a documentation reference should be a deliberate commit, followed by an evaluation run. 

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

### Adding a documentation source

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
