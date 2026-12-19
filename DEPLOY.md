# Running the Employee API in Docker and on Azure

## Locally with Docker

1. Copy `.env.example` to `.env` and set `DB_USER` (not `root`) and `DB_PASSWORD`.
2. `docker compose up --build`
3. Open http://localhost:8000/docs

The compose file starts MySQL and the API together and loads
`AllMethods/app/database/schema.sql` the first time the database is created.

## On Azure

The compose file is for local use only. On Azure the pieces are separate:

1. **Database:** create an *Azure Database for MySQL flexible server*. Allow your
   app's network to reach it, then run `AllMethods/app/database/schema.sql` against it once.
2. **Certificate:** download Azure's CA certificate (see the Azure MySQL SSL
   documentation) and put it in the image or a mounted volume, for example `/certs/ca.pem`.
3. **Image:** build it and push it to *Azure Container Registry*:
   ```
   az acr build --registry <registry-name> --image employee-api:1.0 .
   ```
4. **Run it:** deploy that image to *Azure Container Apps* or *App Service for Containers*,
   with the target port set to `8000`.
5. **Settings:** set these as environment variables on the app. Keep `DB_PASSWORD`
   in a secret (ideally Key Vault), not in plain text:

   | Variable | Value |
   |---|---|
   | `DB_HOST` | `<server>.mysql.database.azure.com` |
   | `DB_PORT` | `3306` |
   | `DB_USER` | the database user |
   | `DB_PASSWORD` | the database password (secret) |
   | `DB_NAME` | `employees` |
   | `DB_SSL_CA` | `/certs/ca.pem` |

## Check after deploying

- `GET /docs` loads.
- `GET /employees` returns `200`. A `503` means the app can't reach or log in to the
  database; the real reason is in the app's logs.

## On Azure Kubernetes Service (AKS), deployed from GitHub

The Kubernetes files are in `k8s/`, and the pipeline is `.github/workflows/deploy.yml`.
Every push to `main` runs the tests, builds the image in Azure, and updates the cluster.

### One-time setup (in Azure Cloud Shell, or a terminal with `az` and `kubectl`)

1. Sign up at https://azure.microsoft.com/free and sign in at https://portal.azure.com
2. Create a resource group, a container registry and the cluster, with the registry attached:
   ```
   az group create --name employee-rg --location <region>
   az acr create --resource-group employee-rg --name <registry-name> --sku Basic
   az aks create --resource-group employee-rg --name employee-aks \
     --node-count 2 --attach-acr <registry-name> --generate-ssh-keys
   az aks get-credentials --resource-group employee-rg --name employee-aks
   ```
3. Create the database (Azure Database for MySQL) and run `schema.sql` once, as above.
4. Create the Secret and the certificate ConfigMap. The commands are in `k8s/secret.example.yaml`.
5. Let GitHub log in to Azure without a password: in the portal go to
   *Microsoft Entra ID > App registrations*, create an app, and add a *Federated credential*
   for your GitHub repository (branch `main`). Give that app the **Contributor** role on the
   resource group, and **Azure Kubernetes Service Cluster User Role** on the cluster.
6. In the GitHub repo, under *Settings > Secrets and variables > Actions*, add:

   | Secret | Value |
   |---|---|
   | `AZURE_CLIENT_ID` | the app registration's Application (client) ID |
   | `AZURE_TENANT_ID` | your Directory (tenant) ID |
   | `AZURE_SUBSCRIPTION_ID` | your subscription ID |
   | `ACR_NAME` | the registry name (without `.azurecr.io`) |
   | `AKS_RESOURCE_GROUP` | `employee-rg` |
   | `AKS_CLUSTER_NAME` | `employee-aks` |

7. Push to `main`. Watch the run under the repo's *Actions* tab.

### After a deploy

```
kubectl get service employee-api     # wait for an EXTERNAL-IP
```
Then open `http://<EXTERNAL-IP>/docs`. The database is not exposed publicly: only the
cluster needs to reach it, so allow the cluster's network in the MySQL firewall rules.
The service uses plain HTTP; add an ingress with a certificate for HTTPS.
