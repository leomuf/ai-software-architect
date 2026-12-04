<!--
SPDX-FileCopyrightText: 2026 Leonardo Muffato (AUTOSOFT Engineering - www.autosoft-engineering.de)
SPDX-License-Identifier: MIT
-->

# Codex recovery after MCP service replacement

The `service-restart` diagnostic starts the comparison in an isolated Codex
profile. After Codex writes a valid local checkpoint, the runner stops the
first loopback listener, starts a fresh MCP application with the same reference
snapshot, verifies anonymous discovery, and points a new chat at the replacement
listener. The new chat receives the frozen continuation prompt and reads the
existing workspace. The original chat is not resumed.

The replacement runs within the same Python process with a new application and
session manager. This tests loss of live MCP application state. It does not
exercise process failure, redeployment, public HTTPS or forced client compaction.

## Validation

All 453 regression tests pass, including an orchestration test for shutdown
ordering and the endpoint used in the continuation profile. Ruff and strict
Mypy pass. A separate direct loopback check sent the same synthetic bundle
before and after replacement. The first listener refused connections after
shutdown, the replacement exposed anonymous discovery without a session header,
and both complete MCP responses were identical.

## Live Codex attempts

Runs use CLI `0.156.1`, `gpt-6-sol`, `xhigh`, standard speed, fixture revision
1 and a budget of 600 seconds and 50 tool calls per phase. These are synthetic,
unscored diagnostics. Raw evidence stays in the ignored `.tmp/mcp-host/` directory.

Attempt `codex-2026-11-19-service-restart-01` finished the initial comparison in
123.550 seconds with 11 tool calls, including nine MCP calls and one failed
reference lookup. Two native file-change attempts failed and Codex reported
that the checkpoint could not be saved. There was no valid local checkpoint,
so the runner did not replace the server or start continuation. The original
`deterministic-failure` report is preserved.

Attempt `codex-2026-11-19-service-restart-02` used the same fixture and limits.
The initial phase lasted 154.237 seconds with 11 observed tool calls, including
eight successful MCP calls. Codex stderr showed that Windows rejected shell
process creation because the registered Core process had no package identity.
The file-change tool also reported failed writes. Again no valid checkpoint
existed, so neither server replacement nor continuation ran. The runner's
`deterministic-failure` report captures the missing evidence. The shell and write
errors identify a host execution blocker in this environment. Both attempts
report removal of the temporary login copy.

Live recovery after replacement remains unverified. A new live attempt needs a
Codex installation where the isolated profile can create a shell process and
write within the synthetic workspace. The direct loopback result only covers
the service's behavior across application replacement.
