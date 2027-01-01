# Simple Django backend for Dokploy

Django + Gunicorn + PostgreSQL, deployed with Docker Compose.

| URL | What it does |
| --- | --- |
| `/api/` | Lists the API endpoints |
| `/api/health/` | Checks that the app and database respond |
| `/api/notes/` | Lists the latest 50 notes as JSON. Accepts `?q=` to search and `?limit=` (1–50) |
| `/api/notes/<id>/` | Returns one note |
| `/admin/` | Django admin, where you add notes |

## Deploy to a bare VPS

GitHub Actions tests the code, builds the image and pushes it to GitHub's registry
(`ghcr.io`). The server only downloads and runs it, so a 1 GB server with swap is enough.

### 1. Create the server on GCP

Pick one route. Both create the same things: a VM, a static IP, and firewall rules.
Replace `YOUR_IP` with your own public IP (search "what is my IP" to find it).

Use a zone in `us-west1`, `us-central1` or `us-east1` to stay within the e2-micro free tier.

#### Option A: Console (browser)

1. **Reserve a static IP:** go to **VPC network → IP addresses → Reserve external static address**.
   Name it `dokploy-ip`, keep the same region as your zone, and click **Reserve**.
2. **Create the VM:** go to **Compute Engine → VM instances → Create instance**.
   - Name: `dokploy`
   - Region and zone: one of the free-tier zones above
   - Machine type: **e2-micro**
   - Boot disk: **Change → Ubuntu 24.04 LTS, 20 GB** (the default 10 GB is too small)
   - Firewall: tick **Allow HTTP traffic** and **Allow HTTPS traffic**
   - Networking → Network interface → External IPv4 address: pick `dokploy-ip`
   - Networking → Network tags: add `dokploy`
   - Click **Create**.
3. **Open port 3000 to you only:** go to **VPC network → Firewall → Create firewall rule**.
   - Name: `dokploy-ui`, Targets: **Specified target tags**, tag `dokploy`
   - Source IPv4 ranges: `YOUR_IP/32`
   - Protocols and ports: **tcp:3000**
   - Click **Create**.
4. **Connect:** on the VM list, click **SSH**. Then continue with the swap steps below.

#### Option B: gcloud CLI

Run these on your own machine after `gcloud auth login` and `gcloud config set project YOUR_PROJECT`:

```bash
gcloud compute addresses create dokploy-ip --region=us-central1

gcloud compute instances create dokploy \
  --zone=us-central1-a \
  --machine-type=e2-micro \
  --image-family=ubuntu-2404-lts-amd64 \
  --image-project=ubuntu-os-cloud \
  --boot-disk-size=20GB \
  --address=dokploy-ip \
  --tags=http-server,https-server,dokploy

gcloud compute firewall-rules create dokploy-ui \
  --allow=tcp:3000 \
  --target-tags=dokploy \
  --source-ranges=YOUR_IP/32

gcloud compute firewall-rules create dokploy-web \
  --allow=tcp:80,tcp:443 \
  --target-tags=dokploy \
  --source-ranges=0.0.0.0/0

gcloud compute ssh dokploy --zone=us-central1-a
```

The `dokploy-web` rule opens ports 80 and 443 to everyone, which Let's Encrypt and your
domain need. The `http-server` tags alone don't open them: the matching rules only exist if
something (such as the Console checkboxes) has created them in your project. If your sites
time out, check the rules with `gcloud compute firewall-rules list`.

#### Then, on the server

Add 2 GB of swap before installing anything:

```bash
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

### 2. Install Dokploy

This also installs Docker:

```bash
curl -sSL https://dokploy.com/install.sh | sudo sh
```

Open `http://YOUR_SERVER_IP:3000` right away and create the admin account.

#### Add DNS records (Cloudflare)

This guide uses `filipio.com` (Cloudflare). Replace it with your own domain everywhere below.

In Cloudflare, open the `filipio.com` zone, then **DNS → Records → Add record**, and add:

| Type | Name | IPv4 address | Proxy status |
| --- | --- | --- | --- |
| A | `api` | your static IP (`dokploy-ip`) | **DNS only** (grey cloud) |
| A | `dokploy` | your static IP (`dokploy-ip`) | **DNS only** (grey cloud) |

Keep the proxy off (grey cloud). With it on, Cloudflare sits in front of the server and
Let's Encrypt's certificate check can fail. Check that `api` and `dokploy` aren't already
used by another record.

Wait a few minutes, then check both names resolve to your IP:

```bash
nslookup dokploy.filipio.com
nslookup api.filipio.com
```

#### Give the dashboard its domain

This puts the dashboard on HTTPS, so the API key below is never sent over plain HTTP.

1. Open the dashboard at `http://YOUR_SERVER_IP:3000` and log in. If it doesn't load, use
   the SSH tunnel below.
2. In the left menu, go to **Settings → Web Server**.
3. In the **Server Domain** card, fill in:
   - **Domain:** `dokploy.filipio.com` (no `https://`)
   - **Let's Encrypt Email:** your email address
   - **HTTPS:** on
   - **Certificate provider:** Let's Encrypt
4. Save, wait a minute or two, then open `https://dokploy.filipio.com`.

Once that works, you can close port 3000: `gcloud compute firewall-rules delete dokploy-ui`.

**SSH tunnel** (if port 3000 doesn't load). Run this in PowerShell with your VM's name and
zone, keep the window open, and open `http://localhost:3000`:

```powershell
gcloud compute ssh dokploy --zone=us-central1-a --ssh-flag="-L" --ssh-flag="3000:localhost:3000"
```

### 3. Push to GitHub

Push this folder to a GitHub repository on `main` or `master`. The workflow builds the
image. It warns that nothing was deployed until step 5 is done.

### 4. Create the service in Dokploy

1. If the image is private, add `ghcr.io` under **Registry**, using your GitHub username
   and a personal access token with `read:packages`.
2. Create a project, then a **Docker Compose** service. Connect the repository and set the
   compose path to `./docker-compose.yml`. Leave **Auto Deploy off**, or Dokploy deploys
   before the new image is built.
3. In the **Environment** tab, add the following (image name in lowercase):

   ```env
   WEB_IMAGE=ghcr.io/your-user/your-repo:latest
   SECRET_KEY=a-long-random-string
   POSTGRES_PASSWORD=a-strong-password
   ALLOWED_HOSTS=api.filipio.com
   CSRF_TRUSTED_ORIGINS=https://api.filipio.com
   ```

4. In **Domains**, add `api.filipio.com` for service `web`, container port `8000`,
   with HTTPS on and a Let's Encrypt certificate.
5. Click **Deploy**, then open a terminal for the `web` container and run
   `python manage.py createsuperuser`.

Set `POSTGRES_PASSWORD` before the first deploy. Changing it later does not change the
password already stored in the database volume.

### 5. Deploy on every push

Create an API key in your Dokploy profile, then add these GitHub Actions secrets:

| Secret | Value |
| --- | --- |
| `DOKPLOY_URL` | `https://dokploy.filipio.com` (no trailing slash) |
| `DOKPLOY_API_KEY` | The API key |
| `DOKPLOY_COMPOSE_ID` | The Compose service's ID, shown at the end of its page URL |

## Run locally with Docker

```bash
cp .env.example .env
docker compose -f docker-compose.yml -f docker-compose.local.yml up --build
```

Then open <http://localhost:8000/api/health/>.

## Run locally without Docker

Uses SQLite. In PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DEBUG = "1"
python manage.py migrate
python manage.py runserver
```

Run the tests with `python manage.py test`.
