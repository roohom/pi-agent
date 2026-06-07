# PiAgent Lite

Python 3.7-compatible local ops agent for old 1GB Raspberry Pi systems.

Endpoints:

```text
GET  /health
GET  /status
POST /chat {"message":"帮我看看内存和 CPU"}
```

Install on the Pi from this directory:

```sh
sudo bash install.sh
```

Then edit:

```sh
sudo nano /opt/piagent-lite/.env
```
