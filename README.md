# secure-api : chaîne DevSecOps Kubernetes + Azure

Petite API Python (FastAPI) livrée par une chaîne **DevSecOps** complète : tests, analyse de sécurité,
image durcie, déploiement automatique sur **Kubernetes**, et infrastructure **Azure** (AKS, ACR,
Key Vault) décrite en **Terraform**.

![CI](https://github.com/medamineziani/devsecops-k8s-azure/actions/workflows/ci.yml/badge.svg)

## Ce que fait le pipeline (`.github/workflows/ci.yml`)

| Étape | Outil | Bloque si |
|---|---|---|
| Tests unitaires | pytest (7 tests) | un test échoue |
| Analyse statique du code (SAST) | bandit | problème de sévérité moyenne ou plus |
| Secrets, dépendances vulnérables, mauvaises configurations Dockerfile / Kubernetes / Terraform | Trivy (`fs`) | vulnérabilité HIGH/CRITICAL corrigeable |
| Infrastructure as Code | `terraform fmt`, `terraform validate` | code non formaté ou invalide |
| Image conteneur | build multi-étapes + Trivy (`image`) | vulnérabilité HIGH/CRITICAL corrigeable |
| Déploiement | cluster Kubernetes éphémère (kind) | le déploiement ne devient pas prêt en 180 s |
| Tests de fumée | `/health`, `/ready`, accès refusé sans jeton | une réponse inattendue |
| Contrôle de sécurité du cluster | un pod root doit être refusé | le pod root est accepté |
| Publication | GitHub Container Registry (branche `main`) | — |

Dependabot propose chaque semaine les mises à jour (pip, image Docker, actions GitHub, provider Terraform).

## Mesures de sécurité

**Application** : la documentation interactive est désactivée ; le secret n'est jamais renvoyé ; le
jeton est comparé en temps constant (`hmac.compare_digest`) ; `/ready` reste en échec tant que le
secret n'est pas injecté.

**Image** : construction multi-étapes, utilisateur non root (UID 10001), pas de cache pip, `HEALTHCHECK`.

**Kubernetes** (`k8s/`) :
- namespace en **Pod Security Admission `restricted`** ;
- conteneur non root, système de fichiers en lecture seule, aucune capacité Linux, pas d'élévation de
  privilèges, profil seccomp `RuntimeDefault`, pas de jeton de service account monté ;
- requêtes et limites CPU/mémoire, sondes liveness/readiness, 2 réplicas, PodDisruptionBudget ;
- **NetworkPolicies** : tout est refusé par défaut, seuls le HTTP vers l'API et le DNS sortant sont permis ;
- le secret vient d'un `Secret` Kubernetes (en CI, généré à chaque exécution ; sur AKS, depuis Key Vault).

**Azure** (`infra/`) :
- **AKS** : authentification Microsoft Entra ID et Azure RBAC uniquement (compte local désactivé),
  API server limitée aux plages IP autorisées, Azure CNI avec network policies, workload identity,
  pilote CSI Secrets Store (rotation des secrets), logs vers Log Analytics ;
- **ACR** sans compte admin : AKS tire les images avec son identité managée (rôle `AcrPull` seul) ;
- **Key Vault** en mode RBAC, protection contre la purge, accès réseau refusé par défaut ;
  l'identité du pilote CSI n'a que le rôle `Key Vault Secrets User`.

## Coûts (FinOps)

- Toutes les ressources portent les mêmes tags (`project`, `environment`, `owner`, `cost_center`)
  pour filtrer et refacturer les coûts dans Azure Cost Management.
- Pool de nœuds en VM burstable `Standard_B2s`, autoscaler borné de 1 à 3 nœuds : le coût maximal est plafonné.
- Requêtes/limites sur chaque conteneur : pas de surconsommation, placement plus dense.
- Rétention des logs limitée à 30 jours ; registre en SKU `Basic`.

## Lancer en local

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
API_TOKEN=change-me uvicorn app.main:app --port 8000
```

## Déployer sur Azure

> Ce dépôt n'a pas encore été déployé sur un abonnement Azure : le code Terraform est validé
> (`terraform validate`) et l'application est déployée à chaque push sur un cluster Kubernetes de test (kind).

```bash
cd infra
terraform init
terraform plan -var subscription_id=<id> -var 'authorized_ip_ranges=["<votre-ip>/32"]'
terraform apply   # idem
az aks get-credentials -g rg-secureapi-dev -n aks-secureapi-dev
kubectl apply -f ../k8s/
```
