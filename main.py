import asyncio
import random
import yaml
from datetime import date
from pathlib import Path
from core.scraper import scrape_site
from core.validator import Validator

async def run():
    # 載入設定
    with open("config/config.yaml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    
    validator = Validator()
    results = []
    
    # 爬取流程
    for site in config["scrape"]["target_sites"]:
        wait_time = random.uniform(1, 3)
        print(f"正在抓取 {site['name']}，等待 {wait_time:.2f} 秒...")
        await asyncio.sleep(wait_time)
        
        try:
            articles = await scrape_site(site["name"], site.get("type", "html"), site["url"])
            for art in articles:
                val = validator.validate_article(art)
                results.append({
                    "source": art.source,
                    "title": art.title,
                    "url": art.url,
                    "date": art.published_at,
                    "status": val.overall_status
                })
        except Exception as e:
            print(f"❌ 抓取 {site['name']} 失敗: {e}")
    
    # 產出報表
    today = date.today().isoformat()
    report_dir = Path("report")
    report_dir.mkdir(exist_ok=True)
    
    # 統計數據
    total = len(results)
    passed = sum(1 for r in results if r['status'] == "PASS")
    failed = total - passed
    
    # HTML 產出 (高質感 Dashboard 樣式)
    html_content = f"""
    <html>
    <head>
        <meta charset="utf-8">
        <title>科技資訊品質監控報告 - {today}</title>
        <style>
            body {{ font-family: 'Helvetica Neue', Arial, sans-serif; background-color: #f4f6f9; color: #333; margin: 40px; }}
            .container {{ max-width: 1000px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
            h1 {{ color: #2c3e50; border-bottom: 2px solid #ecf0f1; padding-bottom: 15px; }}
            .summary {{ display: flex; gap: 20px; margin-bottom: 30px; }}
            .card {{ flex: 1; padding: 15px; border-radius: 6px; text-align: center; color: white; font-weight: bold; }}
            .card.total {{ background-color: #34495e; }}
            .card.pass {{ background-color: #2ecc71; }}
            .card.fail {{ background-color: #e74c3c; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
            th, td {{ padding: 12px 15px; text-align: left; border-bottom: 1px solid #ddd; }}
            th {{ background-color: #f8f9fa; color: #2c3e50; }}
            tr:hover {{ background-color: #f1f2f6; }}
            .status-badge {{ padding: 5px 10px; border-radius: 20px; font-size: 12px; font-weight: bold; color: white; }}
            .badge-pass {{ background-color: #2ecc71; }}
            .badge-fail {{ background-color: #e74c3c; }}
            a {{ color: #3498db; text-decoration: none; }}
            a:hover {{ text-decoration: underline; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>📊 每日科技資訊品質監控報告 ({today})</h1>
            <div class="summary">
                <div class="card total">總檢測數: {total}</div>
                <div class="card pass">成功 (PASS): {passed}</div>
                <div class="card fail">異常 (FAIL): {failed}</div>
            </div>
            <table>
                <tr>
                    <th>來源網站</th>
                    <th>資訊標題</th>
                    <th>發布日期</th>
                    <th>QA 狀態</th>
                </tr>
    """
    for r in results:
        badge_class = "badge-pass" if r['status'] == "PASS" else "badge-fail"
        html_content += f"""
                <tr>
                    <td><strong>{r['source']}</strong></td>
                    <td><a href="{r['url']}" target="_blank">{r['title']}</a></td>
                    <td>{r['date']}</td>
                    <td><span class="status-badge {badge_class}">{r['status']}</span></td>
                </tr>
        """
    html_content += """
            </table>
        </div>
    </body>
    </html>
    """
    
    with open(report_dir / f"report_{today}.html", "w", encoding="utf-8") as f:
        f.write(html_content)
        
    # MD 產出
    with open(report_dir / f"report_{today}.md", "w", encoding="utf-8") as f:
        f.write(f"# 科技資訊監控報告 ({today})\n\n")
        f.write(f"### 📊 統計概要：總檢測 {total} 件 | 成功 {passed} 件 | 失敗 {failed} 件\n\n")
        for r in results:
            f.write(f"- **{r['source']}**: [{r['title']}]({r['url']}) | 狀態: `{r['status']}`\n")

if __name__ == "__main__":
    asyncio.run(run())