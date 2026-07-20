# Governance

Relay follows an open, transparent governance model designed to balance community input with decisive leadership.

---

## Decision-Making Process

### Tier 1 - Everyday Decisions

Day-to-day implementation details (code style, minor refactors, bug fixes) are made by the contributor and reviewed by a maintainer during the pull request process.

**Process:** Pull request with one maintainer approval.

### Tier 2 - Feature Decisions

New features, API changes, and breaking modifications require discussion in a GitHub Issue before implementation begins.

**Process:**
1. Open a GitHub Issue describing the proposed change
2. Community discussion period: minimum 7 days
3. Core team vote (simple majority)
4. Implementation begins after approval

### Tier 3 - Architectural Decisions

Database changes, new service dependencies, authentication model changes, and major version bumps require an Architecture Decision Record (ADR).

**Process:**
1. Author an ADR using the template in `docs/adrs/`
2. Core team review period: minimum 14 days
3. Core team vote (two-thirds majority)
4. ADR is merged as accepted or rejected with rationale

### Tier 4 - Project Direction

Roadmap priorities, governance changes, and license modifications require community input.

**Process:**
1. Public RFC posted to GitHub Discussions
2. Community feedback period: minimum 21 days
3. Core team vote (unanimous)
4. Final announcement with implementation timeline

---

## Roles

### Contributors

Anyone who submits code, documentation, or bug reports. Contributors are expected to follow the code of conduct and contributing guidelines.

**Permissions:**
- Open issues and pull requests
- Comment on issues and discussions
- Fork the repository

### Reviewers

Experienced contributors granted write access to assist with pull request reviews and triage.

**Permissions:**
- All contributor permissions
- Review and approve pull requests
- Label and triage issues
- Merge community pull requests (with one maintainer approval)

### Maintainers

Core team members with full repository access and final decision authority.

**Permissions:**
- All reviewer permissions
- Merge any pull request without additional approval
- Manage releases and versioning
- Configure repository settings
- Grant or revoke reviewer access

### Project Lead

The founder or designated leader responsible for overall project direction and final arbitration.

**Permissions:**
- All maintainer permissions
- Final vote in tied decisions
- Manage governance changes
- Represent the project externally

---

## Release Process

### Versioning

Relay follows [Semantic Versioning](https://semver.org/):

| Change Type | Version Bump | Example |
|---|---|---|
| Backward-compatible features | Minor (X.**Y**.0) | 3.0.0 to 3.1.0 |
| Bug fixes (non-breaking) | Patch (X.Y.**Z**) | 3.1.0 to 3.1.1 |
| Breaking changes | Major (**X**.0.0) | 3.1.0 to 4.0.0 |

### Release Cycle

1. **Feature Freeze:** 7 days before release, no new features accepted
2. **Release Candidate:** Tagged as `vX.Y.Z-rc.1`, deployed to staging
3. **Testing Period:** 5 days minimum for RC testing and feedback
4. **Final Release:** Tagged as `vX.Y.Z`, published to npm and Docker Hub
5. **Post-Release:** Migration guide published, changelog updated

### Hotfix Process

Critical bugs in production follow an expedited path:

1. Open an issue labeled `critical`
2. Create a branch from the affected release tag
3. Submit a minimal fix PR
4. One maintainer approval required
5. Cherry-pick to main and backport if needed
6. Release patch version within 48 hours

---

## Roadmap

The project roadmap is maintained in the `ROADMAP.md` file at the repository root.

### Planning Cadence

| Activity | Frequency | Participants |
|---|---|---|
| Roadmap review | Quarterly | Core team |
| Community planning session | Bi-annually | All contributors |
| Bug triage | Weekly | Maintainers + reviewers |
| Security review | Monthly | Core team + external auditor |

### Prioritization Criteria

Features and fixes are prioritized based on:

1. **Community demand** - Number of issue upvotes and discussion mentions
2. **Security impact** - Severity and exploitability of vulnerabilities
3. **Maintenance burden** - Technical debt reduction and dependency updates
4. **Strategic alignment** - Fit with the project's long-term vision

### Public Roadmap Access

The roadmap is available to all community members via GitHub Projects. Anyone may suggest roadmap items by opening an issue with the `roadmap-proposal` label.

---

## Code of Conduct

All participants must adhere to the [Contributor Covenant](https://www.contributor-covenant.org/version/2/1/code_of_conduct/). Violations are reported to the core team via private email and handled confidentially.

---

## Contact

- **General questions:** GitHub Discussions
- **Security concerns:** security@relay.dev (private)
- **Governance questions:** governance@relay.dev
