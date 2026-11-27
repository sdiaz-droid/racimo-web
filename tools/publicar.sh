#!/bin/sh
# Publica racimo.tech: arma dist/ (todos los países e idiomas) y lo sube al proyecto
# de Cloudflare Pages «racimo-sitio». Pide CLOUDFLARE_API_TOKEN y CLOUDFLARE_ACCOUNT_ID
# en el entorno (nunca van en el repo).
set -e
cd "$(dirname "$0")/.."
: "${CLOUDFLARE_API_TOKEN:?falta CLOUDFLARE_API_TOKEN}"
: "${CLOUDFLARE_ACCOUNT_ID:?falta CLOUDFLARE_ACCOUNT_ID}"
python3 tools/i18n/extraer.py
python3 tools/i18n/construir.py
npx -y wrangler@4 pages deploy dist --project-name=racimo-sitio --branch=main --commit-dirty=true
