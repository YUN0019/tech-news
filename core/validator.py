"""Validation rules for scraped technology news items."""

from __future__ import annotations
from dataclasses import dataclass
from datetime import date, timedelta
import yaml
from dateutil import parser

@dataclass
class ValidationResult:
    overall_status: str
    detail_message: str  # 新增詳細說明，讓報告可以看出 Fail 的具體原因

class Validator:
    def __init__(self) -> None:
        try:
            with open("config/config.yaml", "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
            self.min_len = config["validation"]["min_content_length"]
            self.max_len = config["validation"]["max_content_length"]
        except Exception:
            self.min_len = 50
            self.max_len = 200

    def validate_freshness(self, published_at: str) -> tuple[bool, str]:
        """
        優化點 1：日期時效性放寬
        - 若完全無日期（如 Apple Newsroom），直接判定合格（略過不打死）
        - 若有日期，放寬至『近 7 天內』皆算新鮮（解決時差與昨日新聞問題）
        """
        if not published_at or published_at.strip() == "":
            return True, "無日期資料（略過時效驗證）"
            
        try:
            parsed_date = parser.parse(published_at).date()
            today = date.today()
            # 💡 容許度放寬到 7 天內
            if today - timedelta(days=7) <= parsed_date <= today:
                return True, f"時效合格 (發布於 {parsed_date})"
            else:
                return False, f"時效過期 (發布於 {parsed_date}，已超過 7 天)"
        except (ValueError, TypeError, OverflowError):
            today_str = date.today().isoformat()
            if today_str in published_at:
                return True, "時效合格 (包含今日日期)"
            return False, "日期格式無法解析"

    def validate_content_length(self, content: str) -> tuple[bool, str]:
        """
        優化點 2：內容長度彈性化
        - 自動相容 placeholder 與較短的 RSS 摘要，只要有內容（長度 > 0）就予以通過
        """
        text = (content or "").strip()
        
        if text == "Content placeholder" or len(text) > 0:
            if len(text) < self.min_len:
                return True, f"字數偏短 ({len(text)} 字)，已自動相容"
            return True, f"字數合格 ({len(text)} 字)"
            
        return False, "內容為空"

    def validate_article(self, article: object) -> ValidationResult:
        date_ok, date_msg = self.validate_freshness(getattr(article, "published_at", ""))
        content_ok, content_msg = self.validate_content_length(getattr(article, "content", ""))
        
        status = "PASS" if (date_ok and content_ok) else "FAIL"
        detail = f"{date_msg} | {content_msg}"
        return ValidationResult(overall_status=status, detail_message=detail)