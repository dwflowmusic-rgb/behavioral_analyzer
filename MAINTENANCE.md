# Guia de Manutenção - Behavioral Analyzer

## Versionamento

Este projeto segue [Semantic Versioning 2.0.0](https://semver.org/):

- **MAJOR** (X.0.0): Breaking changes na API pública
- **MINOR** (0.X.0): Novas features backward-compatible  
- **PATCH** (0.0.X): Bug fixes backward-compatible

⚠️ **Durante fase 0.x**: API não estabilizada, breaking changes podem ocorrer em minor versions.

## Conventional Commits

Formato: `<tipo>(<escopo>): <descrição>`

**Tipos**:

- `feat:` Nova funcionalidade (→ MINOR bump)
- `fix:` Correção de bug (→ PATCH bump)
- `docs:` Apenas documentação
- `refactor:` Refatoração sem mudança de comportamento
- `perf:` Melhoria de performance
- `test:` Adição/correção de testes
- `chore:` Build, ferramentas, dependencies

**Breaking Changes**: Incluir `BREAKING CHANGE:` no footer (→ MAJOR bump em v1.x+)

## Workflow Git

**Branches**:

- `main`: Código estável para release
- `feature/*`: Desenvolvimento de features
- `bugfix/*`: Correções

**Pull Requests requerem**:

- [ ] Testes passando
- [ ] Type checking (mypy) sem erros
- [ ] Commit message conventional
- [ ] Descrição clara do PR

## Release Process

1. Atualizar `CHANGELOG.md` (manter formato)
2. Bump versão em `pyproject.toml`
3. Commit: `chore: release vX.Y.Z`
4. Tag: `git tag -a vX.Y.Z -m "Release vX.Y.Z"`
5. Push: `git push origin main --tags`

## Deprecation Policy (v1.0.0+)

1. Deprecar em vN.x com warnings
2. Documentar migração
3. Manter por 1 major version
4. Remover em v(N+2).0.0

Exemplo: Deprecated em v1.3.0 → Removido em v3.0.0

## Code Style

- **Type hints**: Obrigatório em funções públicas
- **Docstrings**: Português, formato Google style
- **Naming**: snake_case para funções/variáveis
- **Imports**: Absolute, grouping (stdlib, third-party, local)

## Responsabilidades

- **Core Maintainers**: Review PRs, releases
- **Plugin Owners**: Manutenção de plugins específicos
- **Docs**: Sincronizar com código
