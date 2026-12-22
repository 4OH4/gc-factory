"""`gc-factory <command> ...`: one launcher, so one permission rule covers every script.

gc-factory tier      classify, tests, merge, queue   (the merge gate)
gc-factory board     show                            (task status, worked out from GitHub)
gc-factory task      show, list, triage              (read tasks)
gc-factory pr        comments                        (the owner's comments on a PR)
gc-factory status    --since TIME                    (what changed; --wait: the lead's waiter)
gc-factory log       show, note, write, where        (the Phase Log)
gc-factory phase                                     (the current phase, such as 4 or 4B)
gc-factory lead      start, finish, sync             (session start and tidy-up)
gc-factory watch     plan, run, status, done         (long-running jobs, watched by a script)
gc-factory narrative fold                            (fold the narrative entries; milestone)
gc-factory hook      clean-tree | session-title      (the plugin's script hooks)
gc-factory usage     [--threshold PERCENT|default]   (usage limits and parallelism)
gc-factory steps     [TOPIC] [--reset|--check TIME]  (the lead's steps for one case)
gc-factory pace                                      (runs at once, batch and phase size)
gc-factory workflow  path | release | step           (the batch workflow's worktree commands)
gc-factory bootstrap                                 (labels, milestones)
gc-factory protect   [--dry-run]                     (branch protection, delete merged branches)
gc-factory config    show, get, check                (the merged project config)
gc-factory checks    [setup | PR]                    (lint and test, or the merge check)
gc-factory deliver   PR [--dry-run] [--mark-ready]   (merge check, Delivery review, merge)
gc-factory doctor                                    (check the project's setup)
gc-factory init      --owner LOGIN ...               (install the templates; factory-init)
gc-factory settings                                  (the permission settings; the owner approves)
gc-factory automode  [--json]                        (the owner's auto-mode exception; read-only)
gc-factory launcher  [--install] [--dir FOLDER]      (let your own terminal run gc-factory)
gc-factory upgrade                                   (update the method to the plugin's)
gc-factory version
"""

from __future__ import annotations

import json
import sys

from . import __version__


def config_main(argv: list[str]) -> None:
    import argparse

    from . import config as config_mod

    parser = argparse.ArgumentParser(prog="gc-factory config")
    sub = parser.add_subparsers(dest="command", required=True)
    p_show = sub.add_parser("show", help="print the merged config as JSON")
    p_show.add_argument(
        "--gate", action="store_true", help="as the merge gate reads it"
    )
    p_get = sub.add_parser("get", help="print one value, e.g. project.owner")
    p_get.add_argument("key")
    p_get.add_argument("--gate", action="store_true", help="as the merge gate reads it")
    sub.add_parser("check", help="validate .factory/config.toml")
    args = parser.parse_args(argv)
    gate = getattr(args, "gate", False)
    try:
        config = config_mod.load_for_gate() if gate else config_mod.load()
    except config_mod.ConfigError as err:
        sys.exit(config_mod.gate_error(err) if gate else str(err))
    for warning in config.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if args.command == "show":
        print(f"# from {config.source}", file=sys.stderr)
        print(json.dumps(config.data, indent=2))
    elif args.command == "get":
        # [tiers.infra] is held as "tiers_infra", so every section is one level deep.
        name = args.key
        if name == "tiers.infra" or name.startswith("tiers.infra."):
            name = "tiers_infra" + name[len("tiers.infra") :]
        section, _, key = name.partition(".")
        try:
            value = config.data[section][key] if key else config.data[section]
        except KeyError:
            sys.exit(f"no such key: {args.key}")
        print(value if isinstance(value, str) else json.dumps(value))
    else:
        print(f"config OK ({config.source})")


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help", "help"):
        # The command lines are indented here: `ruff format` strips a docstring's shared indent.
        first, *rest = __doc__.strip().splitlines()
        print("\n".join([first, *(f"  {line}" if line else line for line in rest)]))
        return
    command, rest = args[0], args[1:]
    if command == "version":
        print(__version__)
        return
    if command == "config":
        config_main(rest)
        return
    from . import config as config_mod

    try:
        if command == "tier":
            from . import tier

            tier.main(rest)
        elif command == "board":
            from . import board

            board.main(rest)
        elif command == "task":
            from . import tasks

            tasks.main(rest)
        elif command == "pr":
            from . import tasks

            tasks.pr_main(rest)
        elif command == "status":
            from . import status

            status.main(rest)
        elif command == "log":
            from . import phaselog

            phaselog.main(rest)
        elif command == "phase":
            from . import phaselog

            phaselog.phase_main(rest)
        elif command == "narrative":
            from . import narrative

            narrative.main(rest)
        elif command == "lead":
            from . import lead

            lead.main(rest)
        elif command == "watch":
            from . import watch

            watch.main(rest)
        elif command == "hook":
            from . import hook

            if rest not in (["clean-tree"], ["session-title"]):
                sys.exit("usage: gc-factory hook clean-tree | session-title")
            hook.main(rest)
        elif command == "usage":
            from . import usage

            usage.main(rest)
        elif command == "steps":
            from . import steps

            steps.main(rest)
        elif command == "pace":
            from . import pace

            pace.main(rest)
        elif command == "workflow":
            from . import workflow

            workflow.main(rest)
        elif command == "bootstrap":
            from . import bootstrap

            bootstrap.main(rest)
        elif command == "doctor":
            from . import doctor

            doctor.main(rest)
        elif command == "protect":
            from . import protect

            protect.main(rest)
        elif command == "checks":
            from . import checks

            checks.main(rest)
        elif command == "deliver":
            from . import deliver

            deliver.main(rest)
        elif command == "automode":
            from . import automode

            automode.main(rest)
        elif command == "launcher":
            from . import launcher

            launcher.main(rest)
        elif command in ("init", "settings", "upgrade"):
            from . import setup

            setup.main(command, rest)
        else:
            sys.exit(f"unknown command {command!r}; run `gc-factory help`")
    except config_mod.ConfigError as err:
        sys.exit(str(err))
