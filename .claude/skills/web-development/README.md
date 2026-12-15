# Web Development Skills Pack

A curated toolkit for Claude Code to build polished websites, SaaS products, dashboards, and React/Next.js applications.

## Install the specialist skills

From the repository root, run:

```bash
bash .claude/skills/web-development/install.sh
```

The installer uses the official Skills CLI to fetch the full upstream skill folders into this repository's `.claude/skills/` directory. It does not overwrite the existing REELMIND specialist skills.

After installation, invoke the master workflow with `/web-development`. Claude should load only the specialist skills relevant to the task.

## Included specialists

| Skill | Maintainer | Purpose |
|---|---|---|
| `frontend-design` | Anthropic | Visual direction and high-quality frontend implementation |
| `ui-ux-pro-max` | Next Level Builder | Searchable design systems, styles, palettes, typography, UX and stack guidance |
| `react-best-practices` | Vercel | React/Next.js performance and implementation practices |
| `composition-patterns` | Vercel | Scalable component architecture and composition |
| `web-design-guidelines` | Vercel | UI quality and accessibility review |
| `webapp-testing` | Anthropic | Browser-based web application testing |
| `emil-design-eng` | Emil Kowalski | Interaction design, motion, and interface polish |

## Safety and maintenance

- Sources are explicit upstream GitHub repositories listed in [SOURCES.md](SOURCES.md).
- Skills are downloaded as files; this repository commit does not execute their scripts.
- Review upstream changes and any scripts before running them, especially when a skill asks to execute shell commands or install dependencies.
- Use official repositories and preserve their license/attribution notices.
- Skills are project-local; installing them does not deploy a website or install application dependencies.
