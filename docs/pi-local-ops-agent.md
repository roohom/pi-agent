# Pi Local Ops Agent

PiAgent is now focused on a lightweight Raspberry Pi local operations agent.

Target:

```text
1GB Raspberry Pi
systemd + Python venv
remote OpenAI-compatible model API
read-only local tools first
```

Avoid for this target:

```text
Docker Compose
PostgreSQL
reverse proxy
local LLM
multi-agent platform work
```

Agent:

```text
pi-local-ops
```

Read-only tools:

```text
get_system_health_summary()：汇总本机 CPU、内存、磁盘、温度和健康告警
get_cpu_load()：读取本机 CPU load
get_memory_usage()：读取本机内存和 swap 使用
get_disk_usage(path="/")：读取本机磁盘使用
get_system_uptime()：读取本机 uptime
get_cpu_temperature()：读取树莓派 CPU 温度
get_network_summary()：读取主机名、地址和网卡流量
get_process_summary()：读取本机进程内存排行
get_mihomo_proxy_status()：读取本机 Mihomo 旁路由代理状态
list_mihomo_proxies()：列出本机 Mihomo 可选代理节点
test_mihomo_proxy_delay()：测试本机 Mihomo 代理节点延迟
switch_mihomo_proxy()：切换本机 Mihomo PROXY 分组节点
generate_pi_systemd_deployment_draft()：生成 1GB 树莓派 systemd/venv 部署草案
```

Boundary:

```text
no shell execution
no package installation
no service restart
no Docker
no deployment
no real secrets in Git
```

Deployment package:

```text
deploy/pi-systemd/
  install.sh
  piagent.service
  .env.example
  README.md
```
