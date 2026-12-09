# GWAS Catalog MCP

A Model Context Protocol (MCP) server that lets AI agents and agentic IDEs
query the [GWAS Catalog](https://www.ebi.ac.uk/gwas/) in plain language —
searching traits, studies, and variant–trait associations from published
genome-wide association studies.

You don't need to install anything. A hosted server is live at:

```
https://www.ebi.ac.uk/gwas/mcp
```

The server is also listed in the [BioContext registry](https://biocontext.ai/registry/gwas-catalog/mcp).

## Connect

Use an MCP client that supports Streamable HTTP to connect to the hosted server.

### Codex

```bash
codex mcp add gwas-mcp --url https://www.ebi.ac.uk/gwas/mcp
```

Use `codex mcp list` to check the configured servers.

### Claude Code

Use Claude Code's `http` transport for the hosted Streamable HTTP endpoint:

```bash
claude mcp add --transport http gwas-mcp https://www.ebi.ac.uk/gwas/mcp
```

Add `--scope user` to make it available in all your projects.

### ChatGPT desktop app

Open Settings → MCP Servers → Add server, choose Streamable HTTP, and enter:

```
https://www.ebi.ac.uk/gwas/mcp
```

Save the server and restart the app.

Other MCP clients that support remote Streamable HTTP servers can connect using
the same URL. Clients that only support local STDIO servers can use the
`mcp-remote` bridge.

## What you can ask

The server gives your agent three tools:

| Tool | What it finds |
|------|---------------|
| Traits | EFO traits (diseases, phenotypes) by name, gene, or publication |
| Studies | GWAS studies by trait, ancestry, gene, or accession |
| Associations | Variant–trait associations with statistics (p-value, odds ratio, …) |

It also exposes reference data (ancestry labels, cohort IDs, variant
consequences) that agents use to interpret results.

You don't call these directly — just ask your agent questions like:

- "What EFO trait covers type 2 diabetes?"
- "Find GWAS studies of type 2 diabetes in East Asian cohorts."
- "What variants are associated with LDL cholesterol near the *APOE* gene?"
- "Show the strongest associations for study accession GCST000001."

## Run it yourself

Most people should use the server hosted above.

The best way to test and develop the server locally is to run [MCP Inspector](https://github.com/modelcontextprotocol/inspector) in STDIO mode.

The Helm chart serves MCP at `/gwas/mcp` and exposes the `gwas-mcp` NodePort
Service for vTM routing.

The dev MCP endpoint at `https://wwwtest.ebi.ac.uk/gwas/mcp` is reachable from
the EBI network. Requests from the public internet return `404`.

The dev Helm deployment uses the GWAS Catalog REST API on `wwwdev.ebi.ac.uk`.
Helm sets the REST API base URL for each environment with `env.apiBaseUrl`.
Local installs use the public REST API by default and can override it with
`GWASCATALOG_API_BASE_URL`. Tool queries and the live OpenAPI schema use the
same API base URL. Helm deployments reach it through the configured proxy.
If the live schema is unavailable, the MCP server serves its bundled copy.

Kubernetes startup, readiness and liveness probes use `GET /healthz`. The
endpoint initialises a local MCP connection and lists its tools. It returns
`200` on success and `503` on failure. Monitor study lookups separately through
the public MCP endpoint to detect REST API failures.

### Deploy from GitLab

The deploy jobs use the Kubernetes contexts supplied by the GitLab agent
through `KUBECONFIG`. Development runs one MCP replica and each production
release runs two. Deployments start automatically after the preceding
pipeline stages succeed.

| Deploy job | Eligible pipeline | Agent context | Namespace |
| --- | --- | --- | --- |
| `deploy_dev` | Push to `dev` | `gwas/infra:gwas-dev` | `gwas-dev` |
| `deploy_prod_hh` | Protected stable release tag | `gwas/infra:hh-prod` | `gwas-prod` |
| `deploy_prod_hx` | Protected stable release tag | `gwas/infra:hx-prod` | `gwas-prod` |

Before deploying, authorise the GitLab project to use each agent and grant it
access to the shared target namespace. Configure the production deployment
permissions for `production/hh` and `production/hx`.
[GitLab agent CI access](https://docs.gitlab.com/user/clusters/agent/ci_cd_workflow/).

Create an MCP project deploy token named `gitlab-deploy-token` with
`read_registry` so GitLab supplies `CI_DEPLOY_USER` and `CI_DEPLOY_PASSWORD`.
Each deploy checks access to the exact image, then creates or updates the
`gwas-mcp-registry` Secret in its target namespace before running Helm.
For manual Helm deployments, set `image.pullSecret` to the Secret in the
target namespace. For dev, also pass `--set-string image.tag=dev-<commit-sha>`
with the full SHA of a commit whose image has been published.
[GitLab deploy tokens](https://docs.gitlab.com/user/project/deploy_tokens/#gitlab-deploy-token).

## License

Apache-2.0
