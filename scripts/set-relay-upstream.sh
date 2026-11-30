#!/usr/bin/env bash
# set-relay-upstream.sh — plan 07 cutover: populate SMTPRELAY_REMOTES without
# the value ever appearing on argv, in shell history, or in a transcript.
#
#   scripts/set-relay-upstream.sh < secrets.env
#
# stdin format (single line, the decke/smtprelay REMOTES DSN):
#   starttls://<SES-SMTP-username>:<SES-SMTP-password>@email-smtp.us-east-1.amazonaws.com:587
# (create a FRESH SES SMTP credential in the AWS console — plan 07 mandates
# the rotated credential, not the vars-file pair)
#
# After: flux reconcile ks cluster-networking-smtp-relay -n flux-system
set -euo pipefail

REPO="$(git rev-parse --show-toplevel)"
SECRET="$REPO/kubernetes/apps/networking/smtp-relay/app/secret.sops.yaml"
SOPS=/home/linuxbrew/.linuxbrew/bin/sops

DSN="$(cat)"
[ -n "$DSN" ] || { echo "empty DSN on stdin" >&2; exit 1; }
case "$DSN" in *'@'*': '*) ;; esac

if command -v sops-key >/dev/null 2>&1; then
  export SOPS_AGE_KEY_FILE="$(sops-key apps 2>/dev/null || echo "$HOME/.config/sops-age/apps.key")"
else
  export SOPS_AGE_KEY_FILE="${SOPS_AGE_KEY_FILE:-$HOME/.config/sops-age/apps.key}"
fi
[ -f "$SOPS_AGE_KEY_FILE" ] || { echo "apps age key not found" >&2; exit 1; }

# value via stdin (--value-stdin), path as the only argument — blind
printf '%s' "$DSN" | $SOPS set --value-stdin "$SECRET" '["stringData"]["SMTPRELAY_REMOTES"]' >/dev/null

FP="$(printf '%s' "$DSN" | sha256sum | cut -c1-12)"
unset DSN
echo "SMTPRELAY_REMOTES set (len ok, fp=$FP) — reconcile the relay ks and verify:"
echo "  flux reconcile ks cluster-networking-smtp-relay -n flux-system --with-source"
echo "  kubectl get pods -n networking -l app.kubernetes.io/instance=smtp-relay"
