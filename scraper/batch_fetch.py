import asyncio
import json
import csv
import os
import pandas as pd
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

# 准备用来保存数据的列表
comments_data = []
current_item_name = ""

async def handle_response(response):
    """
    拦截网络请求：淘宝的评论通常通过带有 'rate.detaillist.get' 的接口获取
    """
    global current_item_name
    if "rate.detaillist.get" in response.url and response.status == 200:
        try:
            # 淘宝接口有时会用 JSONP 格式包裹，需要剥离外层
            text = await response.text()
            
            if text.strip().startswith("mtopjsonp") or text.strip().startswith("jsonp"):
                start_index = text.find("(") + 1
                end_index = text.rfind(")")
                if start_index > 0 and end_index > start_index:
                    text = text[start_index : end_index]
            
            data = json.loads(text)
            
            rate_list = []
            possible_paths = [
                ["data", "rateList"],
                ["rateList"],
                ["data", "comments"],
                ["comments"],
                ["rateDetail", "rateList"]
            ]
            
            for path in possible_paths:
                temp_data = data
                for key in path:
                    if isinstance(temp_data, dict):
                        temp_data = temp_data.get(key, {})
                    else:
                        break
                if isinstance(temp_data, list) and len(temp_data) > 0:
                    rate_list = temp_data
                    break
            
            if not rate_list:
                for k, v in data.items():
                    if isinstance(v, list) and len(v) > 0:
                        rate_list = v
                        break

            if rate_list:
                for rate in rate_list:
                    content = (rate.get("rateContent") or 
                               rate.get("content") or 
                               rate.get("feedback") or 
                               rate.get("message") or 
                               "")
                               
                    date = (rate.get("rateDate") or 
                            rate.get("date") or 
                            rate.get("gmtCreate") or 
                            rate.get("time") or 
                            "")
                            
                    username = (rate.get("displayUserNick") or 
                                rate.get("userNick") or 
                                rate.get("userName") or 
                                rate.get("nick") or 
                                "匿名")
                                
                    sku = (rate.get("auctionSku") or 
                           rate.get("skuInfo") or 
                           rate.get("properties") or 
                           "")

                    comment = {
                        "item_name": current_item_name,
                        "username": username,
                        "date": date,
                        "content": content,
                        "sku": sku,
                    }
                    comments_data.append(comment)
                    if content:
                        print(f"[{current_item_name}] 抓取到评论: {content[:20]}...")
            
        except Exception as e:
            print(f"解析接口数据出错: {e}")

async def main():
    global current_item_name
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    auth_file = os.path.join(base_dir, "auth_state.json")
    
    if not os.path.exists(auth_file):
        print(f"找不到授权文件 {auth_file}，请先运行 login.py 进行扫码登录！")
        return

    # 读取Excel文件
    excel_path = os.path.join(os.path.dirname(base_dir), "预制菜链接.xlsx")
    if not os.path.exists(excel_path):
        print(f"找不到Excel文件 {excel_path}")
        return
        
    try:
        df = pd.read_excel(excel_path)
        items = list(zip(df['名称'].fillna('未知商品'), df['链接'].dropna()))
    except Exception as e:
        print(f"读取Excel失败: {e}")
        return

    print(f"成功读取Excel，共包含 {len(items)} 个链接待抓取。")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(storage_state=auth_file)
        page = await context.new_page()
        
        stealth = Stealth()
        await stealth.apply_stealth_async(page)
        
        page.on("response", handle_response)
        
        for name, url in items:
            current_item_name = name
            print(f"\n======================================")
            print(f"开始抓取商品: {name}")
            print(f"======================================")
            
            try:
                try:
                    # 使用 domcontentloaded 代替 networkidle，防止视频流导致永远加载不完
                    await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                except Exception as nav_e:
                    print(f"页面加载提示(可能被视频阻塞，继续执行): {nav_e}")
                
                # 稍微等待后立即向下滑动一点，跳出首图视频继续往下走
                await asyncio.sleep(2)
                await page.mouse.wheel(0, 800)
                await asyncio.sleep(1)

                comment_entry_found = False
                possible_texts = ["查看全部评价", "累计评价", "全部评价", "评价"]
                
                for text in possible_texts:
                    try:
                        element = page.get_by_text(text, exact=False).first
                        if await element.is_visible(timeout=2000):
                            await element.click()
                            comment_entry_found = True
                            await asyncio.sleep(2)
                            break
                    except Exception:
                        continue
                
                # 模拟翻页与滚动操作
                for i in range(5): # 尝试下滚 5 次即可
                    await page.mouse.wheel(0, 800)
                    await asyncio.sleep(1.5)
            except Exception as e:
                print(f"抓取 {name} 时发生错误: {e}")
                continue
                
            # 保存间隔
            await asyncio.sleep(2)
        
        print(f"\n全部抓取结束，共采集到 {len(comments_data)} 条评论。正在保存到 CSV...")
        
        csv_path = os.path.join(base_dir, "batch_comments_data_v2.csv")
        if comments_data:
            with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=["item_name", "username", "date", "content", "sku"])
                writer.writeheader()
                writer.writerows(comments_data)
            print(f"数据已成功保存至 {csv_path} 中！")
        else:
            print("未能抓取到评论数据。")
        
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
