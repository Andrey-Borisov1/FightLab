from playwright.async_api import async_playwright

from playwright.async_api import async_playwright

_playwright = None
_browser = None
_context = None


async def _get_context():
    """Запускает браузер только 1 раз и переиспользует его для всех запросов."""
    global _playwright, _browser, _context
    if _context is None:
        _playwright = await async_playwright().start()
        _browser = await _playwright.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        _context = await _browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
    return _context


async def fetcher_page(url: str, selector: str = "body") -> str:
    print(f"Загружаем страницу: {url}...")
    context = await _get_context()
    page = await context.new_page()

    try:
        await page.goto(url=url, wait_until="domcontentloaded", timeout=25000)
        try:
            await page.wait_for_selector(selector, state="attached", timeout=8000)
        except Exception:
            await page.wait_for_timeout(1000)

        return await page.content()
    finally:
        # Закрываем только вкладку, сам браузер продолжает жить для следующей ссылки!
        await page.close()
