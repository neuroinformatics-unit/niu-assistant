---
name: niu-docs
description: Answer how-to questions from the public docs of the Neuroinformatics Unit and the tools it maintains. Use when someone asks how to log in to or run jobs on the SWC HPC cluster (SSH, SLURM, GPUs, VS Code, port forwarding, SLEAP on the cluster), mount ceph on Ubuntu, keep a cookiecutter project up to date, choose a software licence, share data or use GIN, organise a project's data folders with NeuroBlueprint, get started with extracellular electrophysiology, or install and use movement, BrainGlobe (atlases, brainreg, cellfinder, brainrender), photon-mosaic or datashuttle (create, validate and transfer project folders). Use it even when the question doesn't name SWC, such as a general SLURM, GPU, SSH, ceph or Jupyter-on-a-cluster question: the SWC setup differs from the generic answer.
allowed-tools: mcp__plugin_niu-assistant_niu__find_docs, mcp__plugin_niu-assistant_niu__read_doc
---

Answer from the docs before anything else.

1. Call `find_docs` with the question's key words. If `find_docs` is not available or fails, tell the user the NIU docs server is not connected and that running `/mcp` -> Reconnect should restore it; do not answer silently without the docs.
2. Read the one or two pages that fit with `read_doc`. If `read_doc` fails, tell the user the docs server failed to fetch the page instead of answering from memory.
3. Answer from what the pages say and give the link of each page you used. Give only commands, options and names that appear on the pages; if a page doesn't give one, say so instead of suggesting a likely-sounding one.
4. If no page covers the question, say so plainly, and point to the project's own docs site if the question is about one of these tools.
