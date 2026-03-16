import asyncio
import os
from playwright.async_api import async_playwright

async def main():
    # 获取脚本所在目录
    base_dir = os.path.dirname(os.path.abspath(__file__))
    auth_path = os.path.join(base_dir, "auth_state.json")

    async with async_playwright() as p:
        # 打开可见的浏览器 (headless=False)
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        print("正在打开淘宝登录页...")
        await page.goto("https://login.taobao.com/")
        
        print("请在浏览器中使用【手机淘宝】扫码登录...")
        print("====== 登录成功后，请在这里按【回车键】继续 ======")
        
        # 等待用户输入回车，确保登录完成
        await asyncio.to_thread(input)
        
        print("收到确认，正在保存 Cookie 和身份凭证...")

        # 保存上下文状态到文件
        await context.storage_state(path=auth_path)
        print(f"授权文件 [{auth_path}] 已保存！以后的爬虫无需再次扫码即可运行。")
        
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
