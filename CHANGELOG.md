# Changelog

## 0.1.0

First version. vetolic scans a project and its installed dependencies for license clauses that ban AI companies or AI training, and reports them by severity.

- Rules for named AI vendors and products, AI training bans, training mentions, text and data mining opt-outs, RAIL licenses and custom or unknown SPDX identifiers.
- The training ban rule also detects the passive form, such as "Training of machine learning models is prohibited.", and does not match texts that allow training.
