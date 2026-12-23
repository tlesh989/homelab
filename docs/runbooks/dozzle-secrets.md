# Dozzle Secrets Runbook

Dozzle's hub (kaz) has a login, and its agents accept only a hub holding the same private certificate.
All of it comes from Doppler:

| Secret | Used for |
|---|---|
| `DOZZLE_PASSWORD` | The password to sign in with (user `tommy`); not deployed |
| `DOZZLE_PASSWORD_HASH` | Bcrypt hash of it, written to `users.yml` on kaz |
| `DOZZLE_CERT_PEM`, `DOZZLE_KEY_PEM` | Certificate pair shared by the hub and every agent |

## Change the password

```bash
doppler secrets set DOZZLE_PASSWORD   # prompts for the value
doppler run -- sh -c 'printf %s "$DOZZLE_PASSWORD" | docker run -i --rm amir20/dozzle:v11.6.3 generate tommy' \
  | awk '$1 == "password:" { printf "%s", $2 }' | doppler secrets set DOZZLE_PASSWORD_HASH --silent
doppler run -- ansible-playbook main.yml --tags dozzle --limit kaz.tlesh.xyz
```

## Replace the certificate

It expires in December 2031. Make a new pair, save it to Doppler, delete the local files, then deploy the
hub and agents together. Remote logs are missing until all of them have the new pair:

```bash
docker create --name dozzle-certs amir20/dozzle:v11.6.3 generate-certs --cert-out /c.pem --key-out /k.pem
docker start -a dozzle-certs
docker cp dozzle-certs:/c.pem - | tar -xO | doppler secrets set DOZZLE_CERT_PEM --silent
docker cp dozzle-certs:/k.pem - | tar -xO | doppler secrets set DOZZLE_KEY_PEM --silent
docker rm dozzle-certs
doppler run -- ansible-playbook main.yml --tags dozzle --limit kaz.tlesh.xyz,dozzle_agents
```
