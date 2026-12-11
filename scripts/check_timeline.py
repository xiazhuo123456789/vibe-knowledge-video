import asyncio, os, sys
from playwright.async_api import async_playwright

GAP_MIN = 0.15          # 同区域最小空档（秒）
CHROME  = os.environ.get("CHROME_PATH")   # 不填则用 playwright 自带浏览器

async def main(html):
    async with async_playwright() as p:
        launch = {"args": ["--no-sandbox"]}
        if CHROME:
            launch["executable_path"] = CHROME
        b = await p.chromium.launch(**launch)
        pg = await b.new_page()
        await pg.goto("file://"+html)
        tl = await pg.evaluate("window.TIMELINE")
        dur = await pg.evaluate("window.DURATION")
        await b.close()
    regions = {}
    for e in tl: regions.setdefault(e["region"], []).append(e)
    bad = 0
    print(f"时长 {dur}s，动效 {len(tl)} 条，区域 {len(regions)} 个\n")
    for r, items in regions.items():
        items.sort(key=lambda x: x["t0"])
        print(f"[{r}]")
        prev = None
        for e in items:
            gap = None if prev is None else round(e["t0"] - prev["t1"], 2)
            flag = ""
            if gap is not None and gap < GAP_MIN:
                flag = f"  ❌ 与上一条重叠/间隔不足（{gap}s）"; bad += 1
            print(f"  {e['id']:<14} {e['t0']:>5.2f} → {e['t1']:>5.2f}  ({(e['t1']-e['t0']):.2f}s)  间隔 {gap}{flag}")
            prev = e
        print()
    print("结论：" + ("✅ 同区域无重叠，退场都留了空档" if bad == 0 else f"❌ {bad} 处重叠"))
    return bad
sys.exit(1 if asyncio.run(main(sys.argv[1])) else 0)
