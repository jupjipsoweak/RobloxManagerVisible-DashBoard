# Project Context for AI Contributors

## Project goal

Maintain a small Windows dashboard that detects real, currently running Roblox Player processes and lets the user hide or show each process's window by PID without terminating Roblox.

## Read and maintain project records

Before making changes, read `README.md` and `docs/WORKLOG.md`. Use the worklog to understand the current goals, completed work, and pending decisions. At the end of every task, append a dated entry to `docs/WORKLOG.md` describing:

- The user goal and outcome.
- Files or behavior changed.
- Validation performed and its result.
- Any unresolved decision or follow-up task.

Keep the current project goals and important constraints in this file. Update the README when user-facing behavior or setup changes. Do not record credentials, tokens, or other secrets in project files.

## Product constraints

- Target Windows and Python 3; keep the server dependency-free unless the project requirements change.
- The server must remain bound to `127.0.0.1`; it is a local dashboard, not an internet-facing service.
- Manage only real `RobloxPlayerBeta.exe` processes and their windows. Do not add fake players, mock data, or demo modes unless explicitly requested.
- Hiding a player window must not terminate its process.
- Preserve the single-file `RobloxDashboard.bat` start/stop workflow, visible debug output, and persistent URL in the terminal title.
- Prefer focused changes and validate behavior affected by each change.

## Current next goal

The public GitHub repository `jupjipsoweak/RobloxManagerVisible-DashBoard` has been created at the user's request. The current workspace has not been initialized as a Git repository, and `git`/`gh` are not available on PATH. Continue publishing/synchronizing the project sources with the repository and record any progress or blocker in `docs/WORKLOG.md`.
