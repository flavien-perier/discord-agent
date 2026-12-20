![license](https://badgen.net/github/license/flavien-perier/discord-agent)
[![docker pulls](https://badgen.net/docker/pulls/flavienperier/discord-agent)](https://hub.docker.com/r/flavienperier/discord-agent)
[![ci status](https://badgen.net/github/checks/flavien-perier/discord-agent)](https://github.com/flavien-perier/discord-agent)

# Discord Agent

Discord bot that sends webhook notifications when something new is published on:

- the [bonjour-la-fuite](https://bonjourlafuite.eu.org/) data breach registry
- the [CERT-FR](https://cert.cyber.gouv.fr/) feed (alerts, advisories, news...)

## Env variables

- BONJOUR_LA_FUITE_WEBHOOK_URL: Discord channel webhook URL for bonjour-la-fuite leaks
- CERT_FR_WEBHOOK_URL: Discord channel webhook URL for CERT-FR publications
- POLL_INTERVAL: Polling interval in seconds (default: 3600)

At least one webhook URL is required. A source whose webhook URL is missing, or left at the example value `https://discord.com/api/webhooks/...`, is disabled.

## Docker-compose example

```yaml
discord-agent:
  image: flavienperier/discord-agent
  container_name: discord-agent
  restart: always
  environment:
    BONJOUR_LA_FUITE_WEBHOOK_URL: https://discord.com/api/webhooks/...
    CERT_FR_WEBHOOK_URL: https://discord.com/api/webhooks/...
```
