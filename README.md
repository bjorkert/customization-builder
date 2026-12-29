# Customization builder

Adds Loop and Learn customizations to a LoopWorkspace fork. The workflow
commits patch files to the branch you build from. The source is never patched,
and a build applies the patches with `git apply`, in GitHub Actions or in Xcode
Cloud.

## Use

1. Fork this repository.
2. Add a secret `GH_PAT` to your fork (or to an organization you have access to):
   a token with contents write access to your LoopWorkspace fork.
3. Enable Actions in your fork and run **Customize LoopWorkspace** from the Actions tab.
   - `target_repo`: empty means `<your builder fork owner>/LoopWorkspace`. Otherwise give another fork as `owner/name`.
   - `target_branch`: an existing branch to modify. Defaults to `main`. Empty means the fork's default branch.
   - One box per customization. Tick the ones you want and the installed set is replaced with them. Names that are not in the list go in `extra`, comma-separated.
   - `keep`: tick to update the customizations already on the branch, for example after the fork or the patch catalog changed. Do not combine it with other boxes.
   - All boxes empty: status only, nothing is written.
4. Read the job summary. It lists what is available for the branch, what was applied, what was not and why, and the warnings and notes for the applied customizations.
5. Build from that branch:
   - GitHub Actions: `build_loop_auto.yml` runs `git apply ./patches/* --allow-empty` in its "Customize Loop" step.
   - Xcode Cloud: `ci_scripts/ci_post_clone.sh` is on the branch and applies the same patches.

A failed selection pushes nothing.

The form is generated from `catalog.json` by `scripts/make_workflow.py`. Run it after changing the catalog; `--check` fails if the workflow is out of date.

## What the workflow changes on the branch

Each successful run adds one commit on top of the branch head, as a fast-forward push. It changes only:

- `patches/lnl-NN-<name>.patch`: copies of the upstream patch files, numbered in the order they are applied. The builder owns every `lnl-*` file and removes them on each run.
- `ci_scripts/ci_post_clone.sh`: applies `patches/*` for Xcode Cloud.
- `lnl-customizations.json`: the selection, the chosen variant per customization, and the commits of the builder and the patch repository used.

Other files in `patches/` are yours and are never changed. The trial applies them first. The final check applies everything in `patches/` in name order, as a build does, so a selection is only committed if that order works.

## What the workflow reads from where

- The builder code: `loopandlearn/customization-builder` at `main`, checked out at run time.
- The patches: `loopandlearn/customization` at `main`, checked out at run time. Updating a patch upstream needs no change in your fork.
- Your LoopWorkspace fork: `target_repo` at `target_branch`, with submodules.

## How a selection is resolved

- `catalog.json` lists customizations in the order the build applies them, each with candidate patch files. A candidate can be limited to a branch (`main`, `dev`, `next-dev`) and can cover several customizations (combined variants).
- Each selected customization is trial-applied on the real source tree after the patches already chosen. The first candidate that applies is used.
- A combined variant is only used when every customization it covers is selected.
- Branches other than `main`, `dev` and `next-dev` get only the candidates without a branch limit, and the check decides whether they apply.

## Known limits

- `xdrip_cgm` is not supported. It needs a submodule cloned after the patch is applied, which the patch folder does not do. Builds that need it must use the GitHub workflow, not this one.
- Some customizations conflict with each other, for example `low_carb_limit` and `high_carb_limit`. The summary names the pair.
- Patch files are copied verbatim from upstream. The builder checks that they apply in order, not what they change.
- Not verified yet: whether Xcode Cloud runs `ci_post_clone.sh` after submodules are checked out. The script needs them for patches that touch `LoopKit` or `Loop`.
- Not verified yet: a run of the workflow on GitHub. The commit step was tested against a local bare remote.

## Development

`scripts/resolve.py` needs only Python 3 and git. Run it against a checkout of your fork (with submodules) and a checkout of the patch repository:

```sh
python3 scripts/resolve.py --catalog catalog.json --patch-source ../customization --workspace ../LoopWorkspace --branch main --select profiles,basal_lock --state ../LoopWorkspace/lnl-customizations.json
```
