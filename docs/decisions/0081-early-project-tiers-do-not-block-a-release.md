# 0081: Early-project tiers don't block a release

- **Status:** Accepted
- **Date:** 2026-12-23
- **Related:** task #548; supersedes in part [0076](0076-projects-can-release-at-each-milestone.md); records [0041](0041-milestone-sign-off-can-be-turned-off.md), [0042](0042-early-project-tiers.md) and [0077](0077-the-settings-snippet-carries-release-permissions.md)

## Context

Record 0076 made releasing at each milestone a setup choice (`[release] at_milestone`), but said there is none while `[tiers] early_project` is on. A project with both settings on asked for releases and got none.

## Decision

A release follows `[release] at_milestone` alone. With sign-off off (`[milestones] sign_off = "none"`), a release that waits for the owner (a version file in a second Tier C PR, a workflow that a release would trigger, or a refused command) doesn't hold up the next phase. The owner decided both on 2026-12-23.

## Why

The two settings are unrelated. Early-project tiers decide who merges changes to the check configuration; a release records what a milestone delivered. Releases are off by default, so turning them on is already the owner's clear choice, and a second setting shouldn't silently cancel it. The milestone report lists every change merged under early-project tiers, so the release hides nothing.

## The cost

A project can publish a version built with checks that agents were able to change. Tags are never moved, so a wrong release is followed by a patch release. Undo by making `gc-factory steps release` read `early_project` again.
