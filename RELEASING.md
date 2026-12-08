# Releasing deskfleet-mcp

PyPI publishing uses **Trusted Publishing**; no API token is stored in GitHub.

## One-time PyPI setup

1. Sign in to https://pypi.org with the Deskfleet owner account.
2. Add a pending trusted publisher for project `deskfleet-mcp`:
   - Owner: `deskfleet`
   - Repository: `deskfleet-mcp`
   - Workflow: `publish.yml`
   - Environment: `pypi`
3. In GitHub, create an environment named `pypi` in the repository settings.
4. Optionally require a reviewer for that environment.

## Release

```bash
git tag v0.1.0
git push origin v0.1.0
```

Then create a GitHub Release from that tag. The `Publish to PyPI` workflow builds
the sdist and wheel and publishes them.

Before tagging:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
python -m build
```

Do not publish from a dirty checkout or with an uncommitted version bump.
