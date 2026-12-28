# Contributing to FindIt AI

Thanks for your interest in improving FindIt AI.

## Development setup

1. Fork the repository and clone your fork.
2. Follow the [local setup instructions](README.md#run-locally).
3. Create a focused branch for your change:

   ```bash
   git checkout -b feature/short-description
   ```

## Before opening a pull request

Run the checks relevant to your changes:

**Backend**
```bash
cd backend
python -m pytest tests/ -v
```

**Frontend**
```bash
cd frontend
npm ci
npm run build
```

The GitHub Actions CI workflow runs both checks for pushes to `main` and pull requests targeting `main`.

## Pull request guidelines

- Explain the problem and the proposed solution.
- Link related issues when applicable.
- Include screenshots or a short recording for user-interface changes.
- Add or update tests when behavior changes.
- Keep secrets, API keys, personal data, and local environment files out of commits.
- Keep changes focused and update documentation when setup or behavior changes.

## Reporting bugs

Include the steps to reproduce, expected behavior, actual behavior, and relevant error messages. Remove secrets and personal information from logs before sharing them.
