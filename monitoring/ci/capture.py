#!/usr/bin/env python3
"""Capture Prometheus and Grafana screenshots for the PR14 monitoring lab.

The CI runner plays the role of the lab VM: all services listen on loopback.
Usage: python capture.py <phase>
"""
import json
import os
import sys
from urllib.parse import quote

from playwright.async_api import async_playwright

GRAFANA = "http://127.0.0.1:3000"
PROMETHEUS = "http://127.0.0.1:9090"
USER = "admin"
PASSWORD = os.environ["GRAFANA_PASS"]
OUT = "artifacts"
PHASE = sys.argv[1] if len(sys.argv) > 1 else "baseline"

RANGES = {
    "baseline": "15m",
    "during": "15m",
    "after": "12m",
    "incident": "15m",
    "restored": "30m",
    "after-restart": "30m",
}

QUERIES = {
    "vm-cpu": '100 * (1 - avg(rate(node_cpu_seconds_total{job="node",mode="idle"}[1m])))',
    "vm-ram": (
        '100 * (1 - node_memory_MemAvailable_bytes{job="node"}'
        ' / node_memory_MemTotal_bytes{job="node"})'
    ),
    "container-cpu": (
        '100 * sum by (name) (rate(container_cpu_usage_seconds_total{job="cadvisor",name!=""}[1m]))'
    ),
    "container-ram": (
        'sum by (name) (container_memory_working_set_bytes{job="cadvisor",name!=""})'
        ' / 1024 / 1024'
    ),
}


async def grafana_login(page):
    # Grafana exposes POST /login for both JSON and form clients; the JSON form is
    # the documented one and shares the browser cookie jar with this context.
    response = await page.request.post(
        f"{GRAFANA}/login",
        data=json.dumps({"user": USER, "password": PASSWORD}),
        headers={"Content-Type": "application/json"},
    )
    if response.status == 200:
        return

    # Fallback: drive the login form, whose field names are stable across releases.
    await page.goto(f"{GRAFANA}/login", wait_until="domcontentloaded")
    await page.wait_for_timeout(2500)
    if "/login" not in page.url:
        return
    user = page.locator('input[name="user"]')
    if await user.count() == 0:
        user = page.locator('input[type="text"]').first
    await user.fill(USER)
    password = page.locator('input[name="password"]')
    if await password.count() == 0:
        password = page.locator('input[type="password"]').first
    await password.fill(PASSWORD)
    await page.locator('button[type="submit"]').first.click()
    await page.wait_for_timeout(6000)
    if "/login" in page.url:
        raise SystemExit(f"Grafana login failed, url={page.url}")


async def grafana_shots(page):
    await grafana_login(page)
    span = RANGES.get(PHASE, "15m")
    url = f"{GRAFANA}/d/devops-vm/?from=now-{span}&to=now&refresh=15s&kiosk"
    await page.goto(url, wait_until="domcontentloaded")
    await page.wait_for_timeout(9000)
    if "/login" in page.url:
        raise SystemExit(f"Grafana redirected to login, url={page.url}")
    await page.screenshot(path=f"{OUT}/grafana-{PHASE}.png", full_page=True)


async def prometheus_shots(page):
    await page.goto(f"{PROMETHEUS}/targets", wait_until="domcontentloaded")
    await page.wait_for_timeout(4000)
    await page.screenshot(path=f"{OUT}/prom-targets-{PHASE}.png", full_page=True)

    await page.goto(f"{PROMETHEUS}/query?g0.expr=up&g0.tab=1", wait_until="domcontentloaded")
    await page.wait_for_timeout(4500)
    await page.screenshot(path=f"{OUT}/prom-query-up-{PHASE}.png", full_page=True)

    if PHASE in ("restored", "after-restart"):
        await page.goto(
            f"{PROMETHEUS}/graph?g0.expr=up&g0.tab=0&g0.range_input=1h",
            wait_until="domcontentloaded",
        )
        await page.wait_for_timeout(6000)
        await page.screenshot(path=f"{OUT}/prom-graph-up-{PHASE}.png", full_page=True)

    if PHASE in ("baseline", "during", "after"):
        for name, expr in QUERIES.items():
            url = f"{PROMETHEUS}/query?g0.expr={quote(expr, safe='')}&g0.tab=1"
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_timeout(4000)
            await page.screenshot(path=f"{OUT}/prom-{name}-{PHASE}.png", full_page=True)


async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        context = await browser.new_context(
            viewport={"width": 1500, "height": 1000},
            device_scale_factor=1.5,
        )
        page = await context.new_page()
        await grafana_shots(page)
        await prometheus_shots(page)
        await browser.close()
    print(f"captured phase {PHASE}")


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
