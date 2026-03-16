import asyncio
import json
import csv
import os
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

# 准备用来保存数据的列表
comments_data = []

async def handle_response(response):
    """
    拦截网络请求：淘宝的评论通常通过带有 'rate.detaillist.get' 的接口获取
    """
    if "rate.detaillist.get" in response.url and response.status == 200:
        try:
            # 淘宝接口有时会用 JSONP 格式包裹，需要剥离外层
            text = await response.text()
            
            # --- 调试：打印原始响应内容的前 200 个字符 ---
            print(f"拦截到接口数据，原始文本前200字符: {text[:200]}")
            # ----------------------------------------

            if text.strip().startswith("mtopjsonp") or text.strip().startswith("jsonp"):
                # 切割掉 "mtopjsonp1(" 或 "jsonp...(" 和最后的 ")"
                start_index = text.find("(") + 1
                end_index = text.rfind(")")
                if start_index > 0 and end_index > start_index:
                    text = text[start_index : end_index]
                else:
                    print("警告：检测到 JSONP 但无法正确提取 JSON 部分")
            
            data = json.loads(text)
            
            # --- 智能解析评论数据 ---
            # 淘宝不同接口返回的列表路径可能不同，尝试几种常见路径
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
                    print(f"DEBUG: 在路径 {path} 下找到 {len(rate_list)} 条评论数据")
                    break
            
            if not rate_list:
                # 最后的尝试：直接在 data 第一层找是 list 的值
                for k, v in data.items():
                    if isinstance(v, list) and len(v) > 0:
                        print(f"DEBUG: 在根目录字段 '{k}' 下发现列表数据，尝试解析...")
                        rate_list = v
                        break

            if rate_list:
                # === 调试关键点：打印第一条数据的所有字段名 ===
                first_item = rate_list[0]
                print("\n" + "="*50)
                print(f"【重要】请查看下方打印的字段，确认评论内容在哪个 Key 里：")
                print(json.dumps(first_item, ensure_ascii=False, indent=2))
                print("="*50 + "\n")
                # ==========================================

                for rate in rate_list:
                    # 尝试多种可能的字段名（因为淘宝字段经常变）
                    
                    # 1. 获取内容
                    content = (rate.get("rateContent") or 
                               rate.get("content") or 
                               rate.get("feedback") or 
                               rate.get("message") or 
                               "")
                               
                    # 2. 获取时间
                    date = (rate.get("rateDate") or 
                            rate.get("date") or 
                            rate.get("gmtCreate") or 
                            rate.get("time") or 
                            "")
                            
                    # 3. 获取用户名
                    username = (rate.get("displayUserNick") or 
                                rate.get("userNick") or 
                                rate.get("userName") or 
                                rate.get("nick") or 
                                "匿名")
                                
                    # 4. 获取SKU信息
                    sku = (rate.get("auctionSku") or 
                           rate.get("skuInfo") or 
                           rate.get("properties") or 
                           "")

                    comment = {
                        "username": username,
                        "date": date,
                        "content": content,
                        "sku": sku,
                    }
                    comments_data.append(comment)
                    # 只有当内容不为空时才打印预览
                    if content:
                        print(f"抓取到评论: {content[:20]}...")
            else:
                print("DEBUG: 解析了 JSON 但没找到包含评论的列表 (rateList)。")
                
        except Exception as e:
            print(f"解析接口数据出错: {e}")

async def main():
    # 获取脚本所在目录的绝对路径
    base_dir = os.path.dirname(os.path.abspath(__file__))
    auth_file = os.path.join(base_dir, "auth_state.json")
    
    if not os.path.exists(auth_file):
        print(f"找不到授权文件 {auth_file}，请先运行 login.py 进行扫码登录！")
        return

    async with async_playwright() as p:
        # 以隐藏模式启动(如果仍被识别，可改为 headless=False)
        browser = await p.chromium.launch(headless=False)
        
        # 挂载之前扫码保存的登录凭证
        context = await browser.new_context(storage_state=auth_file)
        page = await context.new_page()
        
        # 注入 stealth 插件隐藏爬虫指纹，防止被淘宝风控
        stealth = Stealth()
        await stealth.apply_stealth_async(page)
        
        # 挂载监听器，紧盯所有网络回应
        page.on("response", handle_response)
        
        # 你需要爬取的预制菜商品详情页链接（替换为真实的淘宝商品URL，下面是一个占位符）
        target_url = "https://item.taobao.com/item.htm?abbucket=19&id=898156454690&mi_id=0000U5HyAHozJYYN1UxOLG4maHdQJP2KcftbBpvUhj4rIQU&ns=1&priceTId=2147803117727124404772497e1985&skuId=5918989198328&spm=a21n57.1.item.1&utparam=%7B%22aplus_abtest%22%3A%2209e216b720834b0bc93c751285e5649d%22%7D&xxc=taobaoSearch" 
        print(f"正在访问商品页: {target_url}")
        
        await page.goto(target_url)
        await page.wait_for_load_state("networkidle")

        print("正在寻找并点击'查看全部'或'累计评价'按钮...")
        # 尝试点击评论入口
        comment_entry_found = False
        possible_texts = ["查看全部评价", "累计评价", "全部评价", "评价"]
        
        for text in possible_texts:
            try:
                # 模糊匹配文本，first 匹配第一个找到的
                element = page.get_by_text(text, exact=False).first
                if await element.is_visible():
                    print(f"找到文本为 '{text}' 的元素，正在点击...")
                    await element.click()
                    comment_entry_found = True
                    # 点击后等待一下，因为可能是异步加载
                    await asyncio.sleep(3)
                    break
            except Exception:
                continue
        
        if not comment_entry_found:
             print("未找到明显的文本按钮，尝试查找包含 '评论' 的链接或 Tab...")
        
        print("开始模拟人类向下滚动以触发评论加载...")
        # 模拟翻页与滚动操作
        for i in range(10): # 尝试下滚 10 次
            await page.mouse.wheel(0, 800)
            await asyncio.sleep(2) # 必须要有延迟，否则会被反爬踢出
            
            # 也可以在这里加入点击“下一页”的逻辑
        
        print(f"抓取结束，共采集到 {len(comments_data)} 条评论。正在保存到 CSV...")
        
        # 写入 CSV 文件
        csv_path = os.path.join(base_dir, "data_comments_v2.csv")
        if comments_data:
            with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=["username", "date", "content", "sku"])
                writer.writeheader()
                writer.writerows(comments_data)
            print("数据已成功保存至 data_comments.csv 中！")
        else:
            print("未能抓取到评论数据，请检查网络拦截接口是否变化或是否成功登录。")
        
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
