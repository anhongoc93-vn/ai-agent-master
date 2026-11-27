# AI-Agent-Master

> Entry point. Every `@`-imported file below is **always loaded** into context.
> On-demand material is intentionally NOT imported (per `.claude/rules/skill-authoring.md`) —
> Claude reads it only when relevant, keeping context lean:
> - Flow / explainer / demo docs: `*-flow.md`, `*-explained.md`, `*-demo.md`, generated `ARCHITECTURE.md`
> - Child files loaded by a parent skill: `commands/frontend/*`, `commands/unit-tests-rules/*`,
>   `commands/google-drive-backup/*`, and the standalone `commands/logging.md` variant.

## Policies (read first — overrides everything else)

@.claude/skills/policies/write-guard.md
@.claude/skills/plans/plan.md

## Skills (auto-trigger playbooks)

@.claude/skills/device-fingerprint/device-fingerprint.md
@.claude/skills/monitoring/monitoring.md
@.claude/skills/payment/payment-gateway.md
@.claude/skills/prod-incident/prod-incident.md
@.claude/skills/rabbitmq/rabbitmq.md
@.claude/skills/obsidian/obsidian.md
@.claude/skills/ha/SKILL.md
@.claude/skills/jenkins/SKILL.md
@.claude/skills/diagram-design/SKILL.md

## Agents (spawnable personas)

@.claude/agents/project-manager.md
@.claude/agents/ui-ux-designer.md

## Commands (/slash workflows)

@.claude/commands/build.md
@.claude/commands/spec.md
@.claude/commands/ssh-vps.md
@.claude/commands/harden.md
@.claude/commands/device-fingerprint.md
@.claude/commands/observability.md
@.claude/commands/logging-observability.md
@.claude/commands/seo.md
@.claude/commands/seo-pro.md
@.claude/commands/seo-spec.md
@.claude/commands/db-index.md
@.claude/commands/repo-scan.md
@.claude/commands/security-review-pro.md
@.claude/commands/cicd.md
@.claude/commands/cicd-ai.md
@.claude/commands/cicd-packages-blueprint.md
@.claude/commands/pentest-suite.md
@.claude/commands/achitecture-plan.md
@.claude/commands/system-design.md
@.claude/commands/ai-eval-pipeline.md
@.claude/commands/unit-tests.md
@.claude/commands/frontend.md
@.claude/commands/responsive.md
@.claude/commands/CDC-backup.md
@.claude/commands/google-drive-backup.md
@.claude/commands/oss-blueprint.md

## Rules (always-on constraints)

@.claude/rules/token.md
@.claude/rules/multi-agent.md
@.claude/rules/naming-conventions.md
@.claude/rules/project-structure.md
@.claude/rules/skill-authoring.md

## References (reusable knowledge)

@.claude/references/auth-flow.md
@.claude/references/RBAC.md
@.claude/references/domain-ssl-checklist.md
@.claude/references/multi-app-infra.md
@.claude/references/deploy-workflow.md
@.claude/references/docker.md
@.claude/references/sepay-integration-playbook.md
@.claude/references/sonarqube.md
@.claude/references/k8s-dashboard-domain-setup.md
@.claude/references/vps-k3s-migration-playbook.md
@.claude/references/backup/push-backup-gdrive.md
@.claude/references/backup/pull-backup-gdrive.md
