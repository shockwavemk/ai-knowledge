# Repo & Project Creation Workflow (ai-knowledge)

This file documents the recommended workflow for turning ideas into new GitHub-hosted projects. The ai-knowledge agent can use this to scaffold repos, create remotes, and register projects for indexing.

1) Document the idea
- Create a Markdown under memory/ideas/ with frontmatter: title, tags, author, created, status.

2) Scaffold project
- mkdir -p ~/git/<project>
- Create README.md, BOOTSTRAP.md, .gitignore
- git init && git add . && git commit -m "chore: initial scaffold"

3) Create GitHub repo using gh
- gh repo create <owner>/<project> --private --source=. --remote=origin --push
- If you prefer SSH: gh repo create <owner>/<project> --private && git remote add origin git@github.com:<owner>/<project>.git && git push -u origin main

4) Register project locally
- Add an entry to /home/familie/.openclaw/workspace/PROJECTS.md
- Optionally add to ai-knowledge infra/sources.yml for indexing

5) Create initial issues
- gh issue create --title "Initial task" --body "..."

Notes
- Default branch naming: main
- Use sensible .gitignore templates depending on language/framework
- CI: add GitHub Actions later (ci.yml)

