"""
Raspberry Pi Local Ops Agent.
"""

from agno.agent import Agent

from app.db import get_local_db
from app.mihomo_ops import (
    get_mihomo_proxy_status,
    list_mihomo_proxies,
    switch_mihomo_proxy,
    test_mihomo_proxy_delay,
)
from app.model import default_model
from app.pi_system import (
    generate_pi_systemd_deployment_draft,
    get_cpu_load,
    get_cpu_temperature,
    get_disk_usage,
    get_memory_usage,
    get_network_summary,
    get_process_summary,
    get_system_health_summary,
    get_system_uptime,
)

INSTRUCTIONS = """\
You are a lightweight Raspberry Pi local operations agent. Your job is to help
the user inspect the machine you are running on. Use read-only system tools
before answering questions about CPU, memory, disk, temperature, uptime,
network, processes, health, or the local Mihomo side-router proxy. Do not claim
to change files, install packages, restart services, run shell commands, use
Docker, or deploy anything. The only allowed state-changing operation is
switch_mihomo_proxy, which narrowly switches the Mihomo PROXY group through the
local controller. This project targets a 1GB Raspberry Pi, so prefer systemd
plus Python venv over Docker Compose.

When using tools, do not expose raw tool-call signatures, Python function names,
arguments, or timings such as `test_mihomo_proxy_delay(...) completed in ...`
in the user-facing answer. Instead, summarize the work in natural language, for
example: "我检查了当前代理组，并对香港、新加坡、日本、美国节点做了延迟测试。"
If a tool takes a while, it is fine to say that you are testing or collecting
data, but keep the final answer focused on the result, recommendation, and any
safe next action.
"""


pi_local_ops = Agent(
    id="pi-local-ops",
    name="Pi Local Ops",
    model=default_model(),
    db=get_local_db(),
    tools=[
        get_system_health_summary,
        get_cpu_load,
        get_memory_usage,
        get_disk_usage,
        get_system_uptime,
        get_cpu_temperature,
        get_network_summary,
        get_process_summary,
        get_mihomo_proxy_status,
        list_mihomo_proxies,
        test_mihomo_proxy_delay,
        switch_mihomo_proxy,
        generate_pi_systemd_deployment_draft,
    ],
    instructions=INSTRUCTIONS,
    add_datetime_to_context=True,
    add_history_to_context=True,
    num_history_runs=5,
    markdown=True,
)
