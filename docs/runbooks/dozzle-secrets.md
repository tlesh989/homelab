# Dozzle Secrets Runbook

Dozzle's hub (kaz) has a login, and its agents accept only a hub holding the same private certificate.
All of it comes from Doppler. Sign in at <https://dozzle.tlesh.xyz>, not kaz's port, which is plain HTTP.

| Secret | Used for |
|---|---|
| `SSH_USER` | The username to sign in with, the same one the hosts use |
| `DOZZLE_PASSWORD` | The password to sign in with; not deployed |
| `DOZZLE_PASSWORD_HASH` | Bcrypt hash of it, written to `users.yml` on kaz |
| `DOZZLE_CERT_PEM`, `DOZZLE_KEY_PEM` | Certificate pair shared by the hub and every agent |
| `PUSHOVER_API_TOKEN`, `PUSHOVER_USER_KEY` | Container alerts; shared with other services, needed on the hub and every agent |

Both commands below save their two values in one step and stop before saving if anything fails, so
Doppler never holds half a pair.

## Change the password

```bash
bash -c '
set -euo pipefail
IFS= read -rsp "New password: " pw; echo
hash=$(printf %s "$pw" | docker run -i --rm amir20/dozzle:v11.6.3 generate user | awk "/password:/ { print \$2 }")
[[ -n $pw && $hash == \$2* ]] || { echo "Nothing saved: bad value" >&2; exit 1; }
doppler secrets set --silent "DOZZLE_PASSWORD=$pw" "DOZZLE_PASSWORD_HASH=$hash"
' && doppler run -- ansible-playbook main.yml --tags dozzle --limit kaz.tlesh.xyz
```

## Replace the certificate

It expires in December 2031. Deploy the hub and agents together. Remote logs are missing until all of
them have the new pair:

```bash
bash -c '
set -euo pipefail
id=$(docker create amir20/dozzle:v11.6.3 generate-certs --cert-out /c.pem --key-out /k.pem)
trap "docker rm $id >/dev/null || true" EXIT
docker start -a "$id" >/dev/null
cert=$(docker cp "$id:/c.pem" - | tar -xO)
key=$(docker cp "$id:/k.pem" - | tar -xO)
[[ $cert == -----BEGIN* && $key == -----BEGIN* ]] || { echo "Nothing saved: bad value" >&2; exit 1; }
doppler secrets set --silent "DOZZLE_CERT_PEM=$cert" "DOZZLE_KEY_PEM=$key"
' && doppler run -- ansible-playbook main.yml --tags dozzle --limit kaz.tlesh.xyz,dozzle_agents
```

## After rebuilding an agent host

Its alert rules are gone and the hub may not resend them. On kaz, run `docker restart dozzle`.
