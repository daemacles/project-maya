# The `jim` branch: upstream pull requests carried on Maya's `main`

This branch is upstream `main` plus open pull requests that make DeepSeek
V4.1-Flash faster on one kind of machine: a GGUF pack, three NVIDIA GPUs that
each hold their own layers, and two AVX-512 Xeon sockets without VNNI. Each
pull request is one squashed commit under its author's name, so one that
upstream merges is dropped by dropping its commit.

**Base:** `v1.2.45` (`db0d0a23`).

## What is carried

Oldest commit first. Every commit names its pull request in an `Upstream-PR:`
line and the exact version taken in `Upstream-Head:`.

| PR | Version taken | What it does here | Switch |
| --- | --- | --- | --- |
| [#959](https://github.com/mw00/project-maya/pull/959) | `40c863c7` | The CPU computes a short prompt's least-used experts while the GPUs stream the rest | `MAYA_DS4_PREFILL_CPU=1`, off by default |
| #959 on this `main` | ours | Two repairs #959 needs on v1.2.45. Drop with #959 | |
| Fork only | ours | #959's CPU share sends the GPU one sum per token | On with #959; `MAYA_DS4_PREFILL_CPU_SUMS=0` turns it off |
| [#2362](https://github.com/mw00/project-maya/pull/2362) | `94f582cb` | Faster GPU kernels for small steps in every layer; same results bit for bit | Always on |
| [#2232](https://github.com/mw00/project-maya/pull/2232) | `ce817047` | Each CPU socket reads its own copy of an expert's input | On; `DS4_ACT_COPY=0` turns it off |
| [#1880](https://github.com/mw00/project-maya/pull/1880) | `24a3361f` | AVX-512 rounding of the CPU experts' inputs; same results bit for bit | `DS4_Q8K_FAST=1`, off by default |
| [#947](https://github.com/mw00/project-maya/pull/947) | `faa01682` | Keeps more Engram table rows in RAM, up to 16 GiB, so repeated text is read from disk less | On; `DS4_ENGRAM_CACHE_MB=256` gives the old size |
| #947 on this `main` | ours | Its test under the project's present name. Drop with #947 | |
| Fork only | ours | This folder, and the line numbers in `tools/intel_src_pass.py` | |

If upstream merges #959, the fork-only commit after it still applies: it
changes how #959's share is computed, not which experts it takes.

## What it measured

DeepSeek V4.1-Flash 1214 Maya-M on the machine above, 29 December 2026, means
of three starts each in one session. The old patch is `MAYA_DS4_FLOW_CPU=1`,
kept on the branch `ds4-flow-cpu-v1244`.

| | This branch | The old patch |
| --- | --- | --- |
| Five short additions, 319 to 3,239 tokens | 15.71 s | 15.32 s |
| First read of 24,009 tokens | 15.89 s | 17.97 s |
| Writing | 55.2 tok/s | 53.5 tok/s |

Perplexity was 3.953 on the fixed text; #959 alone gave 3.961.

## Moving to a newer upstream `main`

1. Fetch, and see which carried pull requests upstream has merged:

   ```sh
   git fetch upstream
   for n in $(git log --format='%(trailers:key=Upstream-PR,valueonly)' \
       upstream/main..jim | grep -oE '^[0-9]+' | sort -un); do
     gh pr view "$n" --repo mw00/project-maya \
       --json number,state,headRefOid \
       --jq '"\(.number) \(.state) \(.headRefOid[0:8])"'
   done
   ```

2. Run `git rebase -i upstream/main jim`. Drop the commits of each merged pull
   request, and drop the last fork-only commit's change to
   `tools/intel_src_pass.py` if it conflicts: step 3 makes it again.
3. Run `python3 fork/move_anchors.py upstream/main`, then
   `python3 tools/qwen4/parity_inventory.py --write`, and commit both results.
4. For an open pull request whose head has moved, replace its commit: check
   out the commit before it, `git merge --squash` the new head, and rebase the
   rest on top.
5. Build, then measure perplexity on a GGUF pack before anything else. A
   rebase of #959 has broken this pack silently before: it built, ran and wrote
   nonsense, at a perplexity of 2,494 instead of 3.96.
6. Update the base and the table above.

## Looked at and left out

Survey of 29 December 2026, 323 open pull requests. None of these is a fault in
the pull request: most do not reach this pack or this machine, and the table
says why the others were left.

| Pull requests | Why |
| --- | --- |
| #2231, #1962, #2204, #967 | Other ways to give the CPU a share of a prompt; they would replace #959 |
| #2262, #1879, #2012, #712, #2117, #1761 | Need VNNI, or expert formats this pack does not have |
| #2320, #1944, #2144, #2045, #2230, #1949, #1831, #1763, #1460 | Need tensor parallelism, several requests at once, or an EXL3 pack |
| #2365 | Saves about 15 ms, and only on additions of 2 to 7 tokens |
| #1510, #1029, #2248 | Their authors measured little or no gain on a comparable setup |
| #2180, #902, #1258 | Change the answers |
| #1764 | Two of its three parts are for MXFP4 experts, which this pack does not have; the third was not tried alone |
| #2259 | Off by default, and helps only when separate requests repeat the same text; not measured here |
| #1141 | Saves about 7 ms a turn at 220,000 tokens by its author's figures, on an old base |
| #1024 | Huge pages for pinned RAM, on an old base that conflicts with this `main`; not measured here |
| #1932 | Works only with the whole Engram table locked in RAM, about 161 GB here, more than is free beside the experts |
| #1738 | A draft; matters only if experts spill to the wrong CPU socket's RAM, which was not checked here |
