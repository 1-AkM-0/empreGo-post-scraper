import asyncio
import os
from playwright.async_api import async_playwright


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()
        _ = await page.goto("https://linkedin.com/login")
        await page.fill("#username", os.getenv("EMAIL"))
        await page.fill("#password", os.getenv("PASSWORD"))
        await page.click('[type="submit"]')
        await page.wait_for_url("**/feed/**")
        _ = await context.storage_state(path="session.json")
        await browser.close()
        print("Sessão salva.")


asyncio.run(main())
