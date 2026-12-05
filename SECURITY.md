# Security Policy

## Supported versions

| Version | Supported |
| --- | --- |
| 0.1.x | Yes |

## Reporting a vulnerability

Use GitHub private vulnerability reporting for this repository.

1. Open the repository on GitHub.
2. Choose **Security** → **Report a vulnerability**.
3. Describe the impact and how to reproduce it. Include the version from `lab --version` when you can.

Please do not open a public issue for a security report. This policy does not publish a personal email address; private vulnerability reporting is the contact path.

We will try to acknowledge a private report within 7 days.

## Grading runs local commands

`lab check` executes the answer on the machine where you run it. Bash answers run under a short time limit with a small `PATH`. That is a convenience for practice, not a sandbox. Do not grade answers you did not write and do not trust. SQL answers are limited to one `SELECT` or `WITH` statement against an in-memory SQLite database, which is a separate, narrower check.
