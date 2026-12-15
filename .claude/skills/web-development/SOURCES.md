# Upstream sources and attribution

This pack is an installer and routing layer. It fetches complete specialist skill folders from their upstream repositories rather than storing partial copies that could omit required references, datasets, or helper scripts.

| Skill | Upstream repository | Skill identifier | License / attribution |
|---|---|---|---|
| Frontend Design | https://github.com/anthropics/skills | `frontend-design` | Apache-2.0; retain the upstream license file |
| UI UX Pro Max | https://github.com/nextlevelbuilder/ui-ux-pro-max-skill | `ui-ux-pro-max` | MIT |
| React Best Practices | https://github.com/vercel-labs/agent-skills | `react-best-practices` | MIT as declared in the skill metadata |
| Composition Patterns | https://github.com/vercel-labs/agent-skills | `composition-patterns` | MIT as declared in the skill metadata |
| Web Design Guidelines | https://github.com/vercel-labs/agent-skills | `web-design-guidelines` | Review upstream repository terms before redistribution |
| Web App Testing | https://github.com/anthropics/skills | `webapp-testing` | Apache-2.0; retain the upstream license file |
| Emil Design Engineering | https://github.com/emilkowalski/skills | `emil-design-eng` | MIT |

## Notes
- Install counts and popularity are not guarantees of quality or safety.
- The installer points to upstream default branches, so the fetched content may change over time. For reproducible releases, pin each source to a reviewed commit SHA.
- This repository stores the installation recipe and master workflow. The complete third-party skill files are fetched when the installer is run.
