# Lacrei DevOps Challenge

[![CI](https://github.com/NaBuchholz/lacrei-devops-challenge/actions/workflows/ci.yml/badge.svg)](https://github.com/NaBuchholz/lacrei-devops-challenge/actions/workflows/ci.yml)

API Django mínima com `GET /health`, Python 3.13, Django 5, Ruff, testes
automatizados e imagem Docker executada como usuário não-root.

## Como executar

### Localmente

```bash
python3.13 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env  # substitua o placeholder por um valor aleatório
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
export DJANGO_DEBUG=true
python manage.py runserver
```

Teste em <http://127.0.0.1:8000/health>. O arquivo `.env` nunca deve ser
versionado; `.env.example` contém somente placeholders.

```bash
DJANGO_SECRET_KEY="local-test-key" python manage.py test
ruff check . && ruff format --check .
```

### Docker

```bash
docker build -t lacrei-health-api:local .
export DJANGO_SECRET_KEY="$(python3.13 -c 'import secrets; print(secrets.token_urlsafe(50))')"
docker run --name lacrei-health-api --rm \
  --env DJANGO_SECRET_KEY --env DJANGO_DEBUG=true \
  -p 8000:8000 lacrei-health-api:local
curl http://127.0.0.1:8000/health
docker logs lacrei-health-api
```

O Dockerfile usa uma imagem Alpine fixada, Gunicorn, `HEALTHCHECK`, logs em
`stdout`/`stderr` e o usuário `app`. Em produção, o TLS deve terminar no
load balancer/ingress e `DJANGO_SECURE_SSL_REDIRECT=true` deve ser configurado.

## CI/CD

```text
Pull request / push
        |
        +--> Ruff lint + format check
        +--> Django check --deploy + testes
                    |
                    +--> Docker Buildx (somente build, sem push)
```

O workflow [ci.yml](.github/workflows/ci.yml) tem permissões mínimas
(`contents: read`), cancelamento de execuções antigas e cache do Buildx. O
build não publica imagens nem precisa de credenciais. Um workflow de release
separado poderia autenticar no registry com GitHub Environments e secrets
protegidos, publicar a imagem imutável pelo SHA e promover a mesma imagem.

## Deploy e rollback

1. Criar um serviço privado (por exemplo, ECS Fargate) atrás de ALB público
   apenas na camada TLS; redirecionar HTTP para HTTPS e armazenar o certificado
   no ACM.
2. Armazenar `DJANGO_SECRET_KEY` no AWS Secrets Manager, nunca em YAML, imagem,
   logs ou GitHub. A task role teria somente `secretsmanager:GetSecretValue`
   para o segredo específico; CI teria apenas acesso ao registry.
3. Definir `DJANGO_ALLOWED_HOSTS`, `DJANGO_DEBUG=false`,
   `DJANGO_SECURE_SSL_REDIRECT=true` e uma lista explícita de
   `DJANGO_CORS_ALLOWED_ORIGINS` (somente origens HTTPS necessárias).
4. Fazer deploy gradual/blue-green, executar o health check e só então mover
   o tráfego. Logs seriam coletados pelo driver do ECS/CloudWatch.

Rollback seguro: selecionar a última imagem aprovada pelo SHA, criar uma nova
 revisão da task definition com essa imagem, validar `/health` e reverter o
 tráfego pelo ALB. Manter a imagem anterior e o registro de auditoria até a
 validação; não apagar dados nem alterar secrets durante o rollback.

## Checklist de segurança

- [x] `.env`, banco local, caches e `.git` excluídos do contexto Docker.
- [x] Secret obrigatório em runtime e usuário de container não-root.
- [x] `DEBUG=false` por padrão e hosts configuráveis por ambiente.
- [x] CORS opt-in, sem wildcard: somente origens explicitamente aprovadas.
- [x] HTTPS/TLS, HSTS e cookies seguros descritos para produção.
- [x] Menor privilégio documentado para task role e CI.
- [x] Workflow com `permissions: contents: read` e sem publicação automática.
- [x] Logs da aplicação no container e logs do pipeline no GitHub Actions.

## Decisões, erros e melhorias futuras

- Alpine + Gunicorn reduzem a imagem e evitam o servidor de desenvolvimento em
  produção. O usuário não-root exigiu um diretório `/home/app` gravável.
- A checagem de secret ausente roda em subprocesso porque Django carrega settings
  antes dos testes; isso garante falha explícita e segura no startup.
- O primeiro fluxo usava o builder Docker legado; o CI foi ajustado para Buildx.
- Próximos passos: Terraform para ECS/ALB/ACM/Secrets Manager, scan de imagem
  (Trivy), SBOM/assinatura (Cosign), dependabot, métricas e alertas CloudWatch.

## Uso de IA e Refatoração

IA foi usada como apoio para revisar a estrutura do Dockerfile, workflow e
checklist de segurança. Todo resultado foi revisado manualmente: removi a ideia
de colocar secrets na imagem, mantive CORS fechado por padrão, adicionei
permissões mínimas, usuário não-root, health check e rollback por imagem. Não
foram enviados tokens, secrets ou dados pessoais reais a ferramentas de IA.
