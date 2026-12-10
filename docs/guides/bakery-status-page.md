# Bakery Status Page

A page bakery staff can open from their phone or laptop to see whether the internet, Wi-Fi and the
bakery's devices are working, without asking Tommy to check UniFi. Epic: homelab-o5cc.

- **Address:** `http://192.168.101.125/` on the bakery network (redirects to `/status/default`).
  From home, use barlo's Tailscale address. Staff Wi-Fi reaches it through the
  "Allow Media/POS to barlo status page" firewall rules (MCC_media, MCC_POS; homelab-o5cc.3).
- **Runs on barlo:** its own Uptime Kuma (not home Kuma), with a Caddy container on port 80 that
  passes through only the status page. Kuma's login and dashboard are not reachable on port 80.
- **Keep the staff Wi-Fi firewall rule to TCP 80 only.** Kuma itself still listens on :3001
  (and SmokePing on :8080) on all of barlo's addresses, for AutoKuma and Tailscale access. The
  port-80-only rule is what keeps Kuma's login off staff Wi-Fi; wired MCC devices can reach it.

## How it works

| Check | Source |
|-------|--------|
| Internet connection | Kuma pings 1.1.1.1 |
| Bakery router | Kuma pings 192.168.101.1 |
| Wi-Fi access points and switch | UniFi device state |
| Card readers, Chromecasts (the "TVs" check), Sonos, printers | UniFi client list, by MAC |

barlo can't ping devices on the other bakery networks (they are firewalled from MCC), and no device
has a fixed IP, so devices are checked through UniFi. `bakery-status` (systemd timer, every minute)
asks the UniFi Integration API and writes `/opt/bakery-status/www/status.json`: one value per group,
`ok` or what is wrong (e.g. `4 of 5 connected, missing: Sonos 2e:72`). Card readers and Chromecasts
(`bakery_status_split`) get one value per device instead, `ok` or `not connected`, and one Kuma monitor
each, so one missing reader doesn't turn the whole row red. Kuma's JSON checks compare each value to
`ok`. Every Chromecast reads `ok` when all five are gone (the TVs are switched off); only some missing
is a fault. All checks also fail with `stale: status checker stopped` if the file is over 5 minutes
old. Monitors are AutoKuma labels in `group_vars/barlo.yml`; the script is `roles/bakery_status`.

Kuma's public page shows only red or green, not the reason (it blanks check messages for
visitors). Which device is missing is in `http://192.168.101.125/status.json`, or in the check's
message in Kuma's dashboard.

The script calls the bakery UDM directly (`https://192.168.101.1`) with a local Network API key
(Doppler `BAKERY_UNIFI_API_KEY`; Network app → Settings → Control Plane → Integrations), so it keeps
working while the internet is down. The UDM's certificate is self-signed, so the role pins it
(`roles/bakery_status/files/udm.pem`, valid until 2028-04-16). If the UDM replaces it (expiry, reset),
the checks read `UniFi check failed`; refresh the file with
`echo | openssl s_client -connect 192.168.101.1:443 | openssl x509 > roles/bakery_status/files/udm.pem`
from a machine on the bakery network or tailnet, then deploy barlo.

## Change the devices

Edit `bakery_status_groups` in `group_vars/barlo.yml` (MAC → device label), then deploy
barlo. Find MACs with `env -u UNIFI_API_KEY unifly -p dream-machine-special-edition clients list --all`.
Adding a new *group* also needs a matching AutoKuma label set (copy an existing `json-query` block),
or list it in `bakery_status_split` for one monitor per device. New per-device monitors must also be
added to the status page (below).

## Build the status page (one time, by hand)

AutoKuma can't place monitors on a status page (it needs Kuma's internal monitor IDs), so the page
layout lives in Kuma's database, not the repo. To rebuild it, sign in to barlo's Kuma at
`http://<barlo Tailscale IP>:3001` (Doppler `AUTOKUMA_USERNAME`/`AUTOKUMA_PASSWORD`):

1. **Status Pages → New Status Page**: name: the business name, slug `default`.
2. Add three groups and their monitors:
   - **Internet**: Internet connection
   - **Wi-Fi and network**: Bakery router; Wi-Fi access points and switch
   - **Card readers**: each `Card reader …` monitor
   - **Chromecasts**: each `Chromecast …` monitor
   - **Devices**: Sonos speakers; Printers
3. Description, e.g.: "Green means working. If something is red for more than 10 minutes, text Tommy."
4. **Save**. Check `http://<barlo>/` redirects to the page.
