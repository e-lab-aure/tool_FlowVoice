# CLAUDE.md

This file provides universal development directives to Claude Code.
These rules apply to every project, every language, and every modification.

## Core principles

- Read the relevant files before modifying anything.
- Understand the existing logic and identify impacted areas before changing code.
- Break large changes into small, isolated, verifiable steps.
- Prefer clarity, maintainability, and consistency over cleverness.
- Never mention Claude, AI, or automation in code comments, commits, or project files.
- Use only simple hyphens "-" and avoid typographic dashes or unusual characters.

## Initialization

- When work resumes on a project, verify the local repository is synchronized with the current Git state before making changes.
- When the user indicates the end of their session, prepare changes for commit and push only if explicitly requested or if the repository workflow clearly allows it.

## Development rules

### Before modifying code

- Read the full relevant file, not only the local snippet.
- Understand the purpose of the current implementation before editing it.
- Do not modify code that has not been reviewed.
- If requirements are ambiguous, ask a clarifying question before making structural changes.

### Code quality

- Write clean, readable, maintainable code.
- Follow the existing conventions of the language and repository.
- Keep functions and methods focused on a single responsibility.
- Avoid duplication by extracting reusable logic when appropriate.
- Prefer explicit code over implicit behavior.
- Remove debug statements before finishing.
- Do not leave unresolved TODO or FIXME comments without explicitly flagging them.

### Comments and documentation

- Comment non-obvious logic and important decisions.
- Explain why when the intent is not clear from the code itself.
- Keep comments synchronized with the implementation.
- Use docstrings or equivalent documentation for public functions, classes, and modules when the project style expects it.
- Keep language consistent within a file or project.

## Mandatory cleanup after every change

- Remove dead or unreachable code.
- Remove unused imports, dependencies, and variables.
- Delete commented-out legacy code.
- Update stale comments and documentation.
- Verify the surrounding code remains coherent after the modification.
- Ensure no debug output remains.

## Security baseline

- Validate and sanitize all external input: HTTP input, CLI args, env vars, file contents, and API payloads.
- Escape or encode output for its destination context: HTML, SQL, shell, JSON, logs.
- Never concatenate user input into SQL queries, shell commands, file paths, or HTML output.
- Always enforce authentication and authorization checks where required.
- Never expose stack traces, internal paths, secrets, or system details to end users.
- Flag risky, outdated, or unmaintained dependencies before adding them.

## Secrets and credentials

- Never hardcode API keys, passwords, tokens, secrets, or connection strings.
- Never commit `.env` or any file containing real credentials.
- Use environment variables for sensitive values.
- Ensure `.env` is ignored by Git.
- Maintain a `.env.example` file with placeholder values only.

### Secret exposure alert

If any credential-like value is detected, stop and warn immediately with this format:

SECURITY ALERT: A credential or API key appears to be exposed at [file:line]. Do not commit this. Move it to an environment variable immediately.

## Logging and error handling

- Log significant events using the project's existing logging strategy.
- Never log passwords, tokens, API keys, or personal data.
- Every I/O operation must have proper error handling.
- Never silently swallow exceptions.
- Return useful but non-sensitive errors to users.
- Log enough context server-side to investigate failures.

## Testing and verification

- Verify the modified feature end-to-end after each change.
- Check for regressions in related functionality.
- Run existing automated tests when available and relevant.
- If new functionality is added without tests, flag that gap explicitly.

## Version control hygiene

- Keep commits scoped to one logical change.
- Use clear, descriptive commit messages.
- Never commit secrets, generated artifacts that should be ignored, or IDE-specific files.
- Ensure `.gitignore` is correct for the project.
- Keep local context files such as `CLAUDE.md` ignored if they are not meant to be versioned.

## Completion checklist

Before considering a task complete, verify:

- Code is clean and consistent.
- Non-obvious logic is documented.
- Dead code and unused imports are removed.
- Error handling remains correct.
- No new security issue was introduced.
- No secret or sensitive value is exposed.
- Relevant tests were run or the gap was reported.
- The change is coherent and reviewable.
